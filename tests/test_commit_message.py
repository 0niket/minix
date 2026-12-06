"""Exercise the contributor hook through real commits in a disposable repository."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
MESSAGE = """Exercise a host file read

Book: §1.1
Prerequisites: existing host file
Harness: host
Evidence: the caller observed one byte
Replay: python3 read_one.py
Practice: learning-observable-predictions — compared the read with the prediction
"""


class CommitMessageTest(unittest.TestCase):
    def test_contributor_commits(self):
        with tempfile.TemporaryDirectory() as directory:
            def git(*args, check=True, message=None):
                return subprocess.run(
                    ["git", *args], cwd=directory, text=True, input=message,
                    capture_output=True, check=check,
                    env={**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"},
                )

            git("init", "-q")
            git("config", "user.name", "Test contributor")
            git("config", "user.email", "test@example.invalid")
            git("config", "core.hooksPath", str(ROOT / ".githooks"))
            path = Path(directory, ".principles/maps/learning-observable-predictions.json")
            path.parent.mkdir(parents=True)
            path.write_text("{}")
            git("add", ".")

            def commit(message):
                return git("commit", "--allow-empty", "-F", "-", message=message, check=False)

            for message, diagnostic in [
                ("Bare subject", "Book"),
                (MESSAGE.replace("§1.1", "sometime"), "Book"),
                (MESSAGE.replace("Harness: host", "Harness: simulator"), "Harness"),
                (MESSAGE.replace("Evidence: the caller observed one byte", "Evidence: "), "Evidence"),
                (MESSAGE.replace("learning-observable-predictions", "unknown-rule"), "Practice"),
                (MESSAGE + "Book: §2.1\n", "Book"),
            ]:
                with self.subTest(diagnostic=diagnostic, message=message):
                    result = commit(message)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(diagnostic, result.stderr)
            for message in [MESSAGE, MESSAGE.replace("§1.1", "project-wide").replace("Harness: host", "Harness: meta")]:
                result = commit(message)
                self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
