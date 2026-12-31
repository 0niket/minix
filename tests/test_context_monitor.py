"""Synthetic feeds only. Never depend on the invoking Codex session."""
import json
import os
from pathlib import Path
import select
import signal
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tickets/monitor.py"
FIXTURES = ROOT / "tests/fixtures/monitor"
SHARED = FIXTURES / "shared.jsonl"
ROLLOUT = FIXTURES / "rollout-2026-12-27T21-04-49-beta.jsonl"
sys.path.insert(0, str(SCRIPT.parent))
import monitor


class ContextMonitorTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.log = self.root / "tickets/T/agent-log.md"
        self.log.parent.mkdir(parents=True)
        self.log.write_text("Prior entry\n")
        self.env = dict(os.environ, CODEX_HOME=str(self.root), CODEX_THREAD_ID="alpha")

    def preview(self, *args, success=True):
        result = subprocess.run([sys.executable, str(SCRIPT), "T", "--once", *args],
                                cwd=self.root, env=self.env, text=True, capture_output=True,
                                timeout=5)
        self.assertEqual(result.returncode == 0, success, result.stderr)
        self.assertNotIn("PRIVATE", result.stdout + result.stderr)
        self.assertEqual(self.log.read_text(), "Prior entry\n")
        return result.stdout if success else result.stderr

    def test_separate_agents_and_pressure(self):
        out = self.preview("--thread", "alpha", "--recorder-thread", "beta", "--feed", SHARED)
        lead, recorder = out.split("recorder · ")
        self.assertIn("lead · ", lead)
        self.assertIn("last request input 28826 tokens · cumulative usage 168387 tokens", lead)
        self.assertIn("11.2% (monitor)", lead)
        self.assertIn("model unavailable", lead)
        self.assertIn("sources unavailable", lead)
        self.assertNotIn("9700", lead)
        self.assertIn("input 850 tokens", recorder)
        self.assertIn("85.0% (consider compaction)", recorder)
        self.assertIn("configured model gpt-5.2", recorder)
        self.assertIn("skills 1", recorder)
        self.assertIn("attachments 1", recorder)
        for private in ["49999", "alpha", "beta", str(SHARED)]:
            self.assertNotIn(private, out)
        self.assertIn("latest assistant content 6 tokens", recorder)
        self.assertNotIn("assistant content", lead)

    def test_rollout_counts_only_structured_evidence(self):
        out = self.preview("--thread", "alpha", "--recorder-thread", "beta",
                           "--feed", SHARED, "--recorder-feed", ROLLOUT)
        lead, recorder = out.split("recorder · ")
        self.assertIn("sources unavailable", lead)
        for metric in ["turn model gpt-5.2-codex", "70.0% (checkpoint)", "cached input 500",
                       "output 12", "reasoning output 6", "calls 1", "outputs 1", "user 1",
                       "developer 1", "assistant 1", "attachments 1", "exact remaining unavailable"]:
            self.assertIn(metric, recorder)
        self.assertNotIn("user 2", recorder)
        self.assertNotIn("2000000", lead)

    def test_no_parent_or_suffix_matching_or_conflicting_metadata(self):
        self.assertIn("No matching", monitor.usage(ROLLOUT, "alpha"))
        self.assertIn("No matching", monitor.usage(ROLLOUT, "eta"))
        spoof = self.root / ROLLOUT.name
        spoof.write_text(ROLLOUT.read_text().replace('"id":"beta"', '"id":"alpha"'))
        result = monitor.observe(spoof, "beta").report("recorder")
        self.assertIn("No matching", result)
        self.assertNotIn("700", result)
        self.assertNotIn("gpt", result)

    def test_policy_boundaries_and_invalid_values(self):
        for value, action in [(1, "monitor"), (699, "monitor"), (700, "checkpoint"),
                              (849, "checkpoint"), (850, "consider compaction"),
                              (1000, "consider compaction")]:
            self.assertIn(f"({action})", monitor.pressure(value, 1000))
        for inputs, window in [(0, 100), (1001, 1000), (1, 0), (1, None)]:
            self.assertEqual(monitor.pressure(inputs, window), "unavailable")

    def test_bad_tail_and_numeric_validation(self):
        feed = self.root / "events.jsonl"
        feed.write_bytes(SHARED.read_bytes() + b'null\n[]\n\xff\n{"partial"\n')
        sample = json.loads(SHARED.read_text().splitlines()[0])
        sample["params"]["tokenUsage"]["modelContextWindow"] = 100
        with feed.open("a") as stream:
            for value in (True, -1, 1.5, None, {}, "PRIVATE", 2**63):
                sample["params"]["tokenUsage"]["last"]["inputTokens"] = value
                stream.write(json.dumps(sample) + "\n")
        self.assertIn("11.2%", self.preview("--feed", feed))
        sample["params"]["tokenUsage"] = {"last": {"inputTokens": 123}}
        with feed.open("a") as stream:
            stream.write(json.dumps(sample))
        out = self.preview("--feed", feed)
        self.assertIn("Window unavailable", out)
        self.assertIn("input 123 tokens", out)
        self.assertIn("cumulative usage unavailable", out)
        self.assertIn("prompt/window unavailable", out)
        self.assertNotIn("168387", out)

    def test_compaction_invalidates_only_matching_thread(self):
        feed = self.root / "events.jsonl"
        for marker in [{"method": "thread/compacted", "params": {"threadId": "beta"}},
                       {"method": "item/completed", "params": {"threadId": "beta",
                        "item": {"type": "contextCompaction"}}}]:
            feed.write_text(SHARED.read_text() + json.dumps(marker) + "\n")
            out = self.preview("--feed", feed, "--recorder-thread", "beta")
            self.assertIn("11.2%", out)
            self.assertIn("Compaction observed", out)
            self.assertNotIn("85.0%", out)
            self.assertNotIn("skills 1", out)
            self.assertNotIn("assistant content", out)

    def test_rollout_compaction_and_new_sample(self):
        feed = self.root / ROLLOUT.name
        feed.write_text(ROLLOUT.read_text() + '{"type":"compacted","payload":{"message":"PRIVATE"}}\n')
        self.assertIn("Compaction observed", self.preview("--feed", feed, "--thread", "beta"))
        with feed.open("a") as stream:
            stream.write(ROLLOUT.read_text().splitlines()[-2].replace('"input_tokens":700',
                                                                     '"input_tokens":100'))
        out = self.preview("--feed", feed, "--thread", "beta")
        self.assertIn("10.0% (monitor)", out)
        self.assertNotIn("calls 1", out)

    def test_discovery_and_ambiguity(self):
        sessions = self.root / "sessions/2026/12/27"
        sessions.mkdir(parents=True)
        self.assertIn("No matching", self.preview("--thread", "beta"))
        (sessions / ROLLOUT.name).write_bytes(ROLLOUT.read_bytes())
        self.assertIn("70.0%", self.preview("--thread", "beta"))
        (sessions / "rollout-other-beta.jsonl").write_bytes(ROLLOUT.read_bytes())
        self.assertIn("Ambiguous", self.preview("--thread", "beta"))

    def test_reject_unsafe_or_duplicate_bindings(self):
        for args in [("--recorder-thread", "alpha"), ("--recorder-thread", "../bad"),
                     ("--recorder-feed", ROLLOUT), ("--thread", "*")]:
            self.assertIn("error:", self.preview(*args, success=False))

    def test_live_process_lock_privacy_and_signal(self):
        for sig in (signal.SIGINT, signal.SIGTERM):
            with subprocess.Popen([sys.executable, str(SCRIPT), "T", "--feed", SHARED,
                                  "--recorder-thread", "beta"], cwd=self.root, env=self.env,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as proc:
                try:
                    self.assertTrue(select.select([proc.stdout], [], [], 5)[0])
                    second = subprocess.run([sys.executable, str(SCRIPT), "T"], cwd=self.root,
                                            env=self.env, capture_output=True, text=True, timeout=5)
                    self.assertNotEqual(second.returncode, 0)
                    self.assertIn("already active", second.stderr)
                    proc.send_signal(sig)
                    out, err = proc.communicate(timeout=5)
                    self.assertEqual(proc.returncode, 0, err)
                finally:
                    if proc.poll() is None:
                        proc.kill()
            log = self.log.read_text()
            self.assertTrue(log.startswith("Prior entry\n"))
            self.assertIn("file bytes only", log)
            self.assertIn("current · ", log)
            self.assertIn("recorder · ", log)
            self.assertIn("Stopped", log)
            for private in ["PRIVATE", "alpha", "beta", str(SHARED)]:
                self.assertNotIn(private, log + out + err)
        self.assertEqual(log.count("Started"), 2)
        self.assertEqual(log.count("Stopped"), 2)

    def test_foreign_rollout_record_and_text_cannot_create_attribution(self):
        feed = self.root / ROLLOUT.name
        feed.write_text(
            '{"type":"turn_context","payload":{"model":"PRIVATE\\n# heading"}}\n'
            '{"type":"response_item","payload":{"type":"message","role":"user",'
            '"content":[{"type":"input_text","text":"PRIVATE SKILL.md AGENTS.md"}]}}\n'
            '{"type":"event_msg","payload":{"thread_id":"alpha","type":"token_count",'
            '"info":{"last_token_usage":{"input_tokens":9876}}}}\n')
        out = self.preview("--feed", feed, "--thread", "beta")
        self.assertIn("No matching", out)
        self.assertIn("model unavailable", out)
        self.assertIn("user 1", out)
        self.assertNotIn("skills", out)
        self.assertNotIn("9876", out)

    def test_usage_only_and_missing_recorder(self):
        feed = self.root / "events.jsonl"
        feed.write_text(SHARED.read_text().splitlines()[0])
        out = self.preview("--feed", feed, "--thread", "alpha", "--recorder-thread", "missing")
        lead, recorder = out.split("recorder · ")
        self.assertIn("notification", lead)
        self.assertIn("sources unavailable", lead)
        self.assertIn("90.0%", lead)
        self.assertIn("No matching", recorder)
        self.assertIn("prompt/window unavailable", recorder)
        self.assertNotIn("900", recorder)

    def test_only_genuine_assistant_completion_has_content_count(self):
        feed = self.root / "events.jsonl"
        feed.write_text(SHARED.read_text() +
                        '{"method":"item/completed","params":{"threadId":"beta",'
                        '"contentTokenCount":null,"item":{"type":"agentMessage"}}}\n'
                        '{"method":"item/completed","params":{"threadId":"beta",'
                        '"contentTokenCount":999,"item":{"type":"mcpToolCall"}}}\n')
        out = self.preview("--feed", feed, "--thread", "beta")
        self.assertNotIn("assistant content", out)
        self.assertIn("calls 1", out)
        self.assertIn("assistant 2", out)

    def test_ctrl_c_in_foreground_terminal(self):
        # Exercise the terminal line discipline, not just send_signal(SIGINT).
        pid, terminal = os.forkpty()
        if pid == 0:
            os.chdir(self.root)
            os.execve(sys.executable, [sys.executable, str(SCRIPT), "T"], self.env)

        def wait_for(marker):
            output = b""
            while marker not in output:
                self.assertTrue(select.select([terminal], [], [], 5)[0])
                chunk = os.read(terminal, 4096)
                self.assertTrue(chunk)
                output += chunk

        try:
            wait_for(b"Started")
            os.write(terminal, b"\x03")
            wait_for(b"Stopped")
            self.assertTrue(select.select([terminal], [], [], 5)[0])
            _, status = os.waitpid(pid, 0)
            pid = None
            self.assertEqual(status, 0)
            self.assertEqual(self.log.read_text().count("Stopped"), 1)
        finally:
            os.close(terminal)
            if pid:
                os.kill(pid, signal.SIGKILL)
                os.waitpid(pid, 0)
