---
name: minix-commit
description: Prepares a traceable MINIX contribution message whenever an agent creates or amends a commit in this repository.
---

# Record a MINIX contribution

Inspect the staged diff and current shared milestone. Work directly on main. Identify the behavior this increment delivers and its prerequisites. Run relevant checks against the version being committed. Update Project status when the milestone advances.

Write an imperative subject describing the change. After a blank line, end the message with one of each Git trailer below. An optional body can explain the design decision.

| Trailer | What to record |
| --- | --- |
| Book | The printed section, e.g. `§2.2`, or `project-wide` for cross-cutting work. Use the section the change serves, independent of the author’s reading position. |
| Prerequisites | Name the existing behavior or prerequisite commit. Use `none` for an independent increment. |
| Harness | The source of evidence: `host`, `guest`, `host+guest`, `meta` (tooling, documentation, or audits), or `none`. |
| Evidence | The actual observation. For test-first work include the initial failure and final result. For guest runs include the case and image identity when available. If verification was unavailable, say why and which claim is still open. |
| Replay | One command to reproduce the observation from the repository root, or `manual —` followed by the reproduction steps. |
| Practice | A principle ID from `.principles/maps/`, a space-delimited dash, and concrete evidence that the contributor applied it. Choose the practice most material to this change. |

Example:

```text
Check contribution records before Git accepts a commit

Book: project-wide
Prerequisites: committed principle maps
Harness: meta
Evidence: a disposable repository rejected an unknown practice and accepted a mapped one
Replay: python3 tests/test_commit_message.py
Practice: engineering-check-failures — exercised rejection and acceptance through git commit
```

Git already records author and revision. Keep private learning checkpoints in `tmp/`. Check the evidence against the diff and observed output. The Git hook validates the message structure and staged practice ID.
