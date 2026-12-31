# MINIX-005 — Reuse private reference books across sessions

## User story

As a learner, I want agents to find my saved books in a fresh checkout so I can resume without repeated uploads. Contributors should know which copies persist across sessions.

## BDD

- Given readable local editions, when a session starts, then reuse both.
- Given a missing copy, when Library is available, then retrieve only that book and verify its edition and readability.
- Given only the publisher preview for XP, allow work using the project guidance and flag claims requiring missing chapters. Keep private copies out of Git.

## Success criteria

A contributor can identify both filenames, check local copies and recover missing files from private storage. Both destinations are ignored by Git.

### Required proofs and evidence

With the full XP edition absent, verified the publisher preview title and contents and saved it separately in Library. Replay with `pdfinfo tmp/extreme-programming-explained-2e-preview.pdf` (46 pages) and `git check-ignore tmp/*.pdf`. Both working copies are ignored.

### Before vs after states

Before: The agreement assumed pre-existing local copies.

After: AGENTS.md names both editions, describes local reuse and Library retrieval, and requires reading checks. Both paths matched the existing /tmp/ rule. Replay with `git check-ignore -v tmp/operating-systems-design-and-implementation-3e.pdf tmp/extreme-programming-explained-2e.pdf`.

### HTML artefact

[evidence.html](evidence.html)

Status: Preview fallback verified locally.

Next: Check Library restoration in a fresh session.
