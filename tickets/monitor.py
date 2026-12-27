"""Keep one five-minute recorder active per ticket. Stop with Ctrl-C."""
import argparse
import fcntl
import json
import os
import re
import signal
import threading
from datetime import datetime
from pathlib import Path

INTERVAL = 300


def usage(source, thread):
    """Select only this thread's latest token counters, never copy transcript text."""
    if not source or not thread or not source.is_file():
        return "No matching usage feed"
    latest = None
    with source.open(encoding="utf-8") as stream:
        for line in stream:
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(event, dict):
                continue
            data = event.get("params", {})
            if (event.get("method") == "thread/tokenUsage/updated"
                    and data.get("threadId") == thread):
                counts = data["tokenUsage"]
                latest = (counts.get("modelContextWindow"), counts["last"]["inputTokens"],
                          counts["total"]["totalTokens"])
            elif event.get("type") == "event_msg" and source.name.endswith(f"-{thread}.jsonl"):
                payload = event.get("payload", {})
                info = payload.get("info")
                if payload.get("type") == "token_count" and info:
                    latest = (info.get("model_context_window"),
                              info["last_token_usage"]["input_tokens"],
                              info["total_token_usage"]["total_tokens"])
    if not latest:
        return "No matching token counters"
    window, inputs, total = latest
    return (f"Window {window or 'unknown'} tokens · last request input {inputs} tokens · "
            f"cumulative usage {total} tokens")


def watch(log, wait, source=None, thread=None):
    def snapshot(event):
        now = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %z")
        try:
            counters = usage(source, thread)
        except (OSError, TypeError, KeyError, AttributeError, UnicodeError):
            counters = "Usage feed unreadable"
        paths = [Path("AGENTS.md"), log.parent / "AGENTS.md", log.parent / "ticket.md", log]
        sizes = ", ".join(f"{p} {p.stat().st_size}" for p in paths if p.is_file())
        with log.open("a", encoding="utf-8") as stream:
            if event == "Started":
                stream.write("\n### Monitor snapshots\n\n")
            stream.write(f"- {now} — {event} · {counters} · file bytes only: {sizes}\n")
        print(now, event, counters, flush=True)

    snapshot("Started")
    while not wait(INTERVAL):
        snapshot("Periodic")
    snapshot("Stopped")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ticket")
    parser.add_argument("--feed", type=Path, help="Local Codex usage notifications in JSONL")
    parser.add_argument("--thread", default=os.getenv("CODEX_THREAD_ID"))
    args = parser.parse_args()
    log = Path("tickets") / args.ticket / "agent-log.md"
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", args.ticket) or not log.is_file():
        parser.error("Choose an existing ticket ID")
    if args.thread and not re.fullmatch(r"[a-zA-Z0-9_-]+", args.thread):
        parser.error("Invalid thread ID")
    if args.thread and not args.feed:
        sessions = Path(os.getenv("CODEX_HOME", Path.home() / ".codex")) / "sessions"
        args.feed = next(sessions.glob(f"*/*/*/rollout-*-{args.thread}.jsonl"), None)
    stop = threading.Event()
    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, lambda *_: stop.set())
    Path("tmp").mkdir(exist_ok=True)
    with (Path("tmp") / f"{args.ticket}.monitor.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            parser.error("Monitor already active for this ticket")
        watch(log, stop.wait, args.feed, args.thread)


if __name__ == "__main__":
    main()
