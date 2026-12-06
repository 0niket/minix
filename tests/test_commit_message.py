"""Exercise the contributor hook through real commits in a disposable repository."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
MESSAGE = """[Chapter 1] [§1.1] Exercise a host file read

Using an existing host file, the caller observed one byte.
Replay with python3 read_one.py.

- learning-observable-predictions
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
            path.with_name("engineering-test-first.json").write_text("{}")
            git("add", ".")

            def commit(message):
                return git("commit", "--allow-empty", "-F", "-", message=message, check=False)

            for message, diagnostic in [
                ("Bare subject", "subject"),
                (MESSAGE.replace("[§1.1]", "[§2.1]"), "chapter"),
                (MESSAGE.replace("Exercise a host file read", "[Exercise a host file read]"), "subject"),
                (MESSAGE.replace(MESSAGE.split("\n\n")[1], ""), "body"),
                (MESSAGE.replace("learning-observable-predictions", "unknown-rule"), "principle"),
                (MESSAGE.replace("- learning-observable-predictions", "[learning-observable-predictions]"), "principle"),
                (MESSAGE + "extra prose after the list", "principle"),
            ]:
                with self.subTest(diagnostic=diagnostic, message=message):
                    result = commit(message)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(diagnostic, result.stderr)
            for message in [
                MESSAGE,
                MESSAGE.replace("[Chapter 1] [§1.1]", "[project-wide] [n/a]"),
                MESSAGE + "- engineering-test-first\n",
                MESSAGE.replace("file, the caller", "file [fixture], the caller"),
            ]:
                result = commit(message)
                self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
