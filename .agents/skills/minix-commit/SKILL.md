---
name: minix-commit
description: Prepares a traceable MINIX contribution message whenever an agent creates or amends a commit in this repository.
---

# Record a MINIX contribution

Inspect the staged diff and current shared milestone. Work directly on main. Identify the behavior this increment delivers and its prerequisites. Run relevant checks against the version being committed. Update Project status when the milestone advances.

Use five literal bracketed fields in this order. Put the chapter, section and imperative title on the subject line. Leave a blank line for Git, write the body in brackets, and finish with the bracketed list of principles followed.

```text
[Chapter 1] [§1.1] [Demonstrate a one-byte file read]

[Read one byte from the existing README on the host. The caller saw the byte 23 in hexadecimal. Replay with head -c 1 README.md | od -An -tx1.]
[learning-observable-predictions, engineering-test-level]
```

Use the printed chapter and section the change serves. For cross-cutting tooling, documentation or audits use `[project-wide] [n/a]`. Keep the title short enough to scan in Git history.

In the body, name relevant prerequisites, the harness used (host, guest, both, or tooling), what actually happened, and how to replay it. Include the initial failure for test-first changes and the image identity for guest observations when available. If verification was unavailable, identify the open claim. Free-form prose can span multiple lines within the brackets.

In the final field, list one or more comma-separated IDs from the staged `.principles/maps/`. Choose the principles the evidence in the body actually demonstrates. Git records authorship. Private learning checkpoints stay under `tmp/`. The hook validates structure, chapter and section agreement, and each mapped ID.
