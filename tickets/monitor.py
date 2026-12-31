"""Keep one five-minute recorder active per ticket. Stop with Ctrl-C."""
import argparse
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime
import fcntl
import json
import os
from pathlib import Path
import re
import signal
import threading
from typing import Optional

INTERVAL = 300
UNKNOWN = "unavailable"


def obj(value):
    return value if isinstance(value, dict) else {}


def count(value):
    if type(value) is int and 0 <= value < 2**63:
        return value
    return None


def pressure(inputs, window):
    """Local planning policy, independent of lifetime usage and Codex's own UI."""
    if inputs is None or window is None or not 0 < inputs <= window:
        return UNKNOWN
    if inputs * 100 >= 85 * window:
        action = "consider compaction"
    elif inputs * 100 >= 70 * window:
        action = "checkpoint"
    else:
        action = "monitor"
    return f"{inputs / window:.1%} ({action})"


@dataclass
class Usage:
    window: Optional[int]
    inputs: int
    total: Optional[int]
    cached: Optional[int]
    output: Optional[int]
    reasoning: Optional[int]
    cache_write: Optional[int]
    origin: str

    @classmethod
    def parse(cls, data, rollout):
        data = obj(data)
        last = obj(data.get("last_token_usage" if rollout else "last"))
        total = obj(data.get("total_token_usage" if rollout else "total"))
        inputs = count(last.get("input_tokens" if rollout else "inputTokens"))
        if inputs is None:
            return None
        return cls(
            count(data.get("model_context_window" if rollout else "modelContextWindow")),
            inputs, count(total.get("total_tokens" if rollout else "totalTokens")),
            count(last.get("cached_input_tokens" if rollout else "cachedInputTokens")),
            count(last.get("output_tokens" if rollout else "outputTokens")),
            count(last.get("reasoning_output_tokens" if rollout else "reasoningOutputTokens")),
            count(last.get("cache_write_input_tokens" if rollout else "cacheWriteInputTokens")),
            "rollout" if rollout else "notification",
        )

    def summary(self):
        total = self.total if self.total is not None else UNKNOWN
        return (f"Window {self.window or UNKNOWN} tokens · last request input {self.inputs} tokens"
                f" · cumulative usage {total} tokens")


# Only aggregate known item tags. Never log strings from bodies, paths or tool names.
ITEMS = {
    "userMessage": "user", "agentMessage": "assistant", "hookPrompt": "hooks",
    "function_call": "calls", "custom_tool_call": "calls", "web_search_call": "calls",
    "commandExecution": "calls", "mcpToolCall": "calls", "dynamicToolCall": "calls",
    "collabAgentToolCall": "calls", "webSearch": "calls",
    "function_call_output": "outputs", "custom_tool_call_output": "outputs",
    "functionCallOutput": "outputs",
}


@dataclass
class Observation:
    status: str = "No matching token counters"
    latest: Optional[Usage] = None
    assistant_tokens: Optional[int] = None
    model: str = "model unavailable"
    sources: Counter = field(default_factory=Counter)

    def set_model(self, label, model):
        self.model = "model unavailable"
        if isinstance(model, str) and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,63}", model):
            self.model = f"{label} model {model}"

    def compacted(self):
        self.latest = None
        self.status = "Compaction observed, awaiting new counters"
        self.sources.clear()
        self.assistant_tokens = None

    def item(self, item):
        kind = item.get("type")
        if kind == "contextCompaction":
            self.compacted()
            return
        if not isinstance(kind, str):
            return
        category = ITEMS.get(kind)
        if kind == "message" and item.get("role") in ("system", "developer", "user", "assistant"):
            category = item["role"]
        if category:
            self.sources[category] += 1
        content = item.get("content")
        if category == "user" and isinstance(content, list):
            for part in content:
                tag = obj(part).get("type")
                if tag == "skill":
                    self.sources["skills"] += 1
                elif tag in ("input_image", "image", "localImage", "audio", "localAudio"):
                    self.sources["attachments"] += 1

    def notification(self, event, thread):
        params = obj(event.get("params"))
        method = event.get("method")
        if method == "thread/started":
            meta = obj(params.get("thread"))
            if meta.get("id") == thread:
                self.set_model("configured", meta.get("model"))
        elif params.get("threadId") == thread:
            if method == "thread/tokenUsage/updated":
                self.latest = Usage.parse(params.get("tokenUsage"), False) or self.latest
            elif method == "thread/compacted":
                self.compacted()
            elif method == "item/completed":
                item = obj(params.get("item"))
                self.item(item)
                if item.get("type") == "agentMessage":
                    self.assistant_tokens = count(params.get("contentTokenCount"))

    def rollout(self, event):
        kind = event.get("type")
        payload = obj(event.get("payload"))
        if kind == "turn_context":
            self.set_model("turn", payload.get("model"))
        elif kind == "response_item":
            self.item(payload)
        elif kind == "compacted":
            self.compacted()
        elif kind == "event_msg":
            if payload.get("type") == "token_count":
                self.latest = Usage.parse(payload.get("info"), True) or self.latest
            elif payload.get("type") == "context_compacted":
                self.compacted()

    def summary(self):
        return self.latest.summary() if self.latest else self.status

    def report(self, label):
        parts = [label, self.model, self.summary()]
        ratio = UNKNOWN
        if self.latest:
            u = self.latest
            parts.insert(1, u.origin)
            ratio = pressure(u.inputs, u.window)
            details = [f"{key} {value}" for key, value in (
                ("cached input", u.cached), ("cache write input", u.cache_write),
                ("output", u.output), ("reasoning output", u.reasoning)
            ) if value is not None]
            if details:
                parts.append("last tokens: " + ", ".join(details))
        parts.extend([f"prompt/window {ratio}", "occupied context unavailable",
                      "exact remaining unavailable"])
        if self.assistant_tokens is not None:
            parts.append(f"latest assistant content {self.assistant_tokens} tokens")
        if self.sources:
            parts.append("observed items: " + ", ".join(
                f"{key} {value}" for key, value in sorted(self.sources.items())))
        else:
            parts.append("sources unavailable")
        return " · ".join(parts)


def observe(source, thread):
    """Read in append order. Keep only counters, a model identifier and item counts."""
    if not thread:
        return Observation("No matching usage feed")
    if source is None:
        sessions = Path(os.getenv("CODEX_HOME", Path.home() / ".codex")) / "sessions"
        paths = list(sessions.glob(f"*/*/*/rollout-*-{thread}.jsonl"))
        if len(paths) != 1:
            return Observation("Ambiguous rollouts" if paths else "No matching usage feed")
        source = paths[0]
    result = Observation()
    rollout = bool(re.fullmatch(
        r"rollout-(?:\d{4}-\d\d-\d\dT\d\d-\d\d-\d\d|[^-]+)-" + re.escape(thread) + r"\.jsonl",
        source.name))
    try:
        if not source.is_file():
            return Observation("No matching usage feed")
        with source.open("rb") as stream:
            for line in stream:
                try:
                    event = obj(json.loads(line.decode("utf-8")))
                except (ValueError, RecursionError):
                    continue
                if "method" in event:
                    result.notification(event, thread)
                elif rollout:
                    payload = obj(event.get("payload"))
                    if event.get("type") == "session_meta" and payload.get("id") != thread:
                        return Observation("No matching rollout identity")
                    if all(part.get(key, thread) == thread for part in (event, payload)
                           for key in ("thread_id", "threadId")):
                        result.rollout(event)
    except OSError:
        return Observation("Usage feed unreadable")
    return result


def usage(source, thread):
    """Retain the original single-thread summary for callers."""
    return observe(source, thread).summary()


def watch(log, wait, source=None, thread=None, *, label="current", recorder_thread=None,
          recorder_feed=None, once=False):
    def snapshot(event):
        now = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %z")
        reports = [observe(source, thread).report(label)]
        if recorder_thread:
            reports.append(observe(recorder_feed or source, recorder_thread).report("recorder"))
        else:
            reports.append("recorder · separate measurements unavailable")
        paths = [Path("AGENTS.md"), log.parent / "AGENTS.md", log.parent / "ticket.md", log]
        sizes = ", ".join(f"{p} {p.stat().st_size}" for p in paths if p.is_file())
        if not once:
            with log.open("a", encoding="utf-8") as stream:
                if event == "Started":
                    stream.write("\n### Monitor snapshots\n\n")
                stream.write(f"- {now} — {event} · file bytes only: {sizes}\n")
                for report in reports:
                    stream.write(f"  - {report}\n")
        print(f"{now} — {event}", *reports, sep="\n", flush=True)

    if once:
        snapshot("Preview")
        return
    snapshot("Started")
    while not wait(INTERVAL):
        snapshot("Periodic")
    snapshot("Stopped")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ticket")
    parser.add_argument("--feed", type=Path, help="Lead rollout or shared notification JSONL")
    parser.add_argument("--thread", help="Lead ID (default: current CODEX_THREAD_ID)")
    parser.add_argument("--recorder-thread", help="Distinct recorder ID")
    parser.add_argument("--recorder-feed", type=Path, help="Separate recorder JSONL")
    parser.add_argument("--once", action="store_true", help="Preview once without writing the log")
    args = parser.parse_args()
    log = Path("tickets") / args.ticket / "agent-log.md"
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", args.ticket) or not log.is_file():
        parser.error("Choose an existing ticket ID")
    thread = args.thread if args.thread is not None else os.getenv("CODEX_THREAD_ID")
    for identifier in (thread, args.recorder_thread):
        if identifier is not None and not re.fullmatch(r"[a-zA-Z0-9_-]+", identifier):
            parser.error("Invalid thread ID")
    if args.recorder_feed and not args.recorder_thread:
        parser.error("--recorder-feed requires --recorder-thread")
    if args.recorder_thread and (not thread or thread == args.recorder_thread):
        parser.error("Choose distinct lead and recorder threads")
    stop = threading.Event()
    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, lambda *_: stop.set())
    Path("tmp").mkdir(exist_ok=True)
    with (Path("tmp") / f"{args.ticket}.monitor.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            parser.error("Monitor already active for this ticket")
        watch(log, stop.wait, args.feed, thread, label="lead" if args.thread else "current",
              recorder_thread=args.recorder_thread, recorder_feed=args.recorder_feed,
              once=args.once)


if __name__ == "__main__":
    main()
