import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

script = Path(__file__).resolve().parents[1] / "tickets" / "monitor.py"
spec = importlib.util.spec_from_file_location("monitor", script)
monitor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(monitor)


class MonitorTest(unittest.TestCase):
    def test_five_minute_snapshots_and_handoff(self):
        with tempfile.TemporaryDirectory() as directory:
            log = Path(directory) / "agent-log.md"
            log.write_text("# Agent log\n")
            wait = Mock(side_effect=[False, False, True])
            monitor.watch(log, wait)
            self.assertEqual([call.args[0] for call in wait.call_args_list], [300] * 3)
            data = log.read_text()
            self.assertTrue(data.startswith("# Agent log"))
            self.assertEqual(data.count("Periodic"), 2)
            self.assertIn("Started", data)
            self.assertIn("Stopped", data)

    def test_usage_is_scoped_and_separates_last_input_from_total(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "events.jsonl"
            source.write_text('{"method":"thread/tokenUsage/updated","params":{"threadId":"here",'
                              '"tokenUsage":{"modelContextWindow":8000,"last":{"inputTokens":421},'
                              '"total":{"totalTokens":12345}}}}\n'
                              '{"method":"thread/tokenUsage/updated","params":{"threadId":"other"}}\n')
            self.assertEqual(monitor.usage(source, "here"),
                             "Window 8000 tokens · last request input 421 tokens · cumulative usage 12345 tokens")
            self.assertIn("No matching", monitor.usage(source, "missing"))

    def test_rollout_requires_matching_filename_and_skips_partial_lines(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "rollout-example-here.jsonl"
            source.write_text('{"type":"event_msg","payload":{"type":"token_count","info":'
                              '{"model_context_window":4000,"last_token_usage":{"input_tokens":123},'
                              '"total_token_usage":{"total_tokens":231}}}}\n{"partial"')
            self.assertIn("input 123 tokens", monitor.usage(source, "here"))
            self.assertIn("No matching", monitor.usage(source, "elsewhere"))
