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

Review both agent entry points and inspect the resulting Git history.

### Before vs after states

Before: Small releases were encouraged without a specific commit cadence.

After: Verification pending.

### HTML artefact

[evidence.html](evidence.html)

Status: In progress

Next: Verify the guidance and commit history.
