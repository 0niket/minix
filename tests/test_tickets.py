import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1] / "tickets" / "workspace.py"


class TicketTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.ticket = self.root / "tickets" / "T-1"

    def invoke(self, *args, success=True):
        result = subprocess.run([sys.executable, str(TOOL), *args], cwd=self.root,
                                text=True, capture_output=True)
        self.assertEqual(result.returncode == 0, success, result.stderr)
        return result.stderr

    def test_create_and_resume(self):
        self.invoke("new", "T-1", "Boot a guest")
        self.assertIn("Boot a guest", (self.ticket / "README.md").read_text())
        self.assertEqual((self.ticket / "CLAUDE.md").read_text().strip(), "@AGENTS.md")
        log = self.ticket / "agent-log.md"
        original = log.read_text() + "Preserve this entry"
        log.write_text(original)
        for name in ["research.md", "probe.sh", "trace.txt"]:
            (self.ticket / name).touch()
        self.invoke("new", "T-1", "Replacement", success=False)
        self.assertEqual(log.read_text(), original)
        self.invoke("check")

    def test_missing_or_empty_files(self):
        self.invoke("new", "T-1", "Boot")
        (self.ticket / "decision-log.md").unlink()
        (self.ticket / "AGENTS.md").write_text(" ")
        errors = self.invoke("check", success=False)
        self.assertIn("decision-log.md", errors)
        self.assertIn("AGENTS.md", errors)

    def test_report_tracks_ticket(self):
        self.invoke("new", "T-1", "Boot <guest>")
        spec = self.ticket / "ticket.md"
        report = self.ticket / "evidence.html"
        self.assertTrue(spec.exists() and report.exists())
        self.assertIn("Boot &lt;guest&gt;", report.read_text())
        for prompt in ("Who benefits", "Intended impact", "Learning goal", "Acceptance criteria"):
            self.assertIn(prompt, spec.read_text())
            self.assertIn(prompt, report.read_text())
        spec.write_text(spec.read_text().replace("No evidence collected yet.", "Observed 42 bytes."))
        self.assertIn("evidence.html", self.invoke("check", success=False))
        self.invoke("report", "T-1")
        self.assertIn("Observed 42 bytes.", report.read_text())
        self.invoke("check")
        report.unlink()
        self.assertIn("evidence.html", self.invoke("check", success=False))

    def test_invalid_specification(self):
        self.invoke("new", "T-1", "Boot")
        spec = self.ticket / "ticket.md"
        spec.write_text("# Boot")
        self.assertIn("BDD", self.invoke("check", success=False))

    def test_user_decisions_need_reasons_or_open_questions(self):
        self.invoke("new", "T-1", "Boot")
        log = self.ticket / "decision-log.md"
        entry = "# User decisions\n\n## 2026-12-27 20:36:59 +0530 — Use serial output\n"
        log.write_text(entry + "Status: Confirmed\n")
        self.assertIn("Rationale", self.invoke("check", success=False))
        log.write_text(entry + "Status: Pending rationale\n")
        self.assertIn("Question", self.invoke("check", success=False))
        log.write_text(entry + "Status: Pending rationale\nQuestion: Why serial?\n")
        self.invoke("check")
        log.write_text(entry + "Status: Confirmed\nRationale: I need a text trace for CI.\n")
        self.invoke("check")

    def test_decisions_require_real_dates_times_and_offsets(self):
        self.invoke("new", "T-1", "Boot")
        log = self.ticket / "decision-log.md"
        for stamp in ("2026-12-27", "2026-12-27 20:36:59",
                      "2026-02-30 20:36:59 +0530", "2026-12-27 24:00:00 +0530",
                      "2026-12-27 20:36:59 +2500"):
            with self.subTest(stamp=stamp):
                log.write_text(f"# User decisions\n\n## {stamp} — Use serial output\n"
                               "Status: Confirmed\nRationale: I need a trace.\n")
                self.assertIn("HH:MM:SS", self.invoke("check", success=False))

    def test_agent_log_fields(self):
        self.invoke("new", "T-1", "Boot")
        path = self.ticket / "agent-log.md"
        log = path.read_text()
        self.assertIn("Context consumed:", log)
        path.write_text(log.replace("Context consumed:", "Other:"))
        self.assertIn("Context consumed", self.invoke("check", success=False))

    def test_invalid_id(self):
        self.assertIn("ticket ID", self.invoke("new", "../outside", "Boot", success=False))
        self.assertFalse((self.root / "outside").exists())


if __name__ == "__main__":
    unittest.main()
