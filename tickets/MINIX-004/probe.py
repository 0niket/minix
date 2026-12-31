"""Exercise the installed Codex app server with a loopback-only synthetic provider."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import monitor


class Provider(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        self.rfile.read(int(self.headers.get("Content-Length", 0)))
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        message = {"id": "msg_fake", "type": "message", "role": "assistant",
                   "content": [{"type": "output_text", "text": "SYNTHETIC"}],
                   "status": "completed"}
        usage = {"input_tokens": 123, "input_tokens_details": {"cached_tokens": 20},
                 "output_tokens": 10, "output_tokens_details": {"reasoning_tokens": 2},
                 "total_tokens": 133}
        events = [
            {"type": "response.created", "response": {"id": "resp_fake"}},
            {"type": "response.output_item.added", "output_index": 0,
             "item": dict(message, content=[])},
            {"type": "response.output_text.delta", "delta": "SYNTHETIC", "output_index": 0,
             "content_index": 0, "item_id": "msg_fake"},
            {"type": "response.output_item.done", "output_index": 0, "item": message},
            {"type": "response.completed", "response": {"id": "resp_fake", "status": "completed",
                                                       "output": [message], "usage": usage}},
        ]
        for event in events:
            self.wfile.write(f"event: {event['type']}\ndata: {json.dumps(event)}\n\n".encode())


def exercise(proc, feed):
    def send(method, params, seq=None):
        request = dict(method=method, params=params)
        if seq is not None:
            request["id"] = seq
        proc.stdin.write(json.dumps(request) + "\n")
        proc.stdin.flush()

    def wait_for(key, value):
        for line in proc.stdout:
            event = json.loads(line)
            if "error" in event:
                raise RuntimeError("Codex rejected a synthetic request")
            if event.get("method") in ("thread/started", "thread/tokenUsage/updated", "item/completed"):
                feed.write(line)
            if event.get(key) == value:
                return event
        raise RuntimeError("No matching event before Codex exit or timeout")

    send("initialize", {"clientInfo": {"name": "monitor_probe", "version": "1"}}, 1)
    wait_for("id", 1)
    send("initialized", {})
    send("thread/start", {}, 2)
    thread = wait_for("id", 2)["result"]["thread"]["id"]
    send("turn/start", {"threadId": thread, "input": [{"type": "text", "text": "fixture"}]}, 3)
    done = wait_for("method", "turn/completed")
    if done["params"]["turn"]["status"] != "completed":
        raise RuntimeError("Synthetic turn failed")
    return thread


def main():
    with tempfile.TemporaryDirectory() as tmp, HTTPServer(("127.0.0.1", 0), Provider) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        home = Path(tmp)
        (home / "config.toml").write_text(f"""
model = "gpt-5.2"
model_provider = "fixture"
project_doc_max_bytes = 0
model_context_window = 10000
check_for_update_on_startup = false
[analytics]
enabled = false
[model_providers.fixture]
name = "fixture"
base_url = "http://127.0.0.1:{server.server_port}/v1"
wire_api = "responses"
request_max_retries = 0
stream_max_retries = 0
""")
        env = dict(HOME=tmp, CODEX_HOME=tmp, PATH=os.environ["PATH"],
                   NO_PROXY="127.0.0.1", HTTPS_PROXY="http://127.0.0.1:1")
        path = home / "events.jsonl"
        with subprocess.Popen(["codex", "app-server"], cwd=tmp, env=env, stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True) as proc:
            timer = threading.Timer(30, proc.kill)
            timer.start()
            try:
                with path.open("w") as feed:
                    thread = exercise(proc, feed)
                proc.stdin.close()
                proc.wait(timeout=10)
            finally:
                timer.cancel()
                if proc.poll() is None:
                    proc.kill()
        os.environ["CODEX_HOME"] = tmp
        for label, source in [("notification", path), ("rollout", None)]:
            sample = monitor.observe(source, thread)
            if not sample.latest or (sample.latest.inputs, sample.latest.total) != (123, 133):
                raise RuntimeError(f"Unexpected {label} counters")
            print(sample.report("mock"))


if __name__ == "__main__":
    main()
