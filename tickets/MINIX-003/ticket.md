# MINIX-003 — Commit meaningful increments frequently

## User story

As a contributor, I want a verified checkpoint for each coherent change so I can review or revert it independently.

Who benefits — The learner and contributors following the OS build.

Intended impact — Small changes are easier to understand, isolate and undo.

Learning goal — Recognize when a change is useful and testable on its own.

## BDD

- Given two independently verified improvements in five minutes, when each is ready, then commit each immediately.
- Given one change that takes longer, when five minutes pass, then keep it coherent and verify it before committing.

Acceptance criteria — Both agents follow the same guidance without imposing a time quota.

## Success criteria

- Map the rule to the existing small increments principle.
- Demonstrate focused commits with verification evidence.

### Required proofs and evidence

The staging clone recorded b331e35 at 20:54:01 and 076bec9 at 20:54:46 on 2026-12-27 (+0530). The first commit applies the rule and the second records the audit of the committed revision. The gap was 45 seconds. Both passed the contribution hook.

All 12 host tests passed and three ticket workspaces validated. The audit found all five mapped passages current. The shared checkout restricts writes to Git metadata and the commit skill. The rule lives in AGENTS.md with pointers from CLAUDE.md and README.md.

`git log -2 --format="%h %ci %s" 076bec9`

`principles list-member-problems engineering-small-increments --short`

`python3 -B -m unittest discover -s tests`

### Before vs after states

Before: Small releases were encouraged without a specific commit cadence.

After: Each verified outcome gets a prompt commit. Multiple commits within five minutes are encouraged when independent outcomes are ready.

### HTML artefact

[evidence.html](evidence.html)

Status: Verified in the staging clone

Next: Apply the rule during the next scoped ticket.
