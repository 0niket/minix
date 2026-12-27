# MINIX-001 — Ticket workspaces

## User story

As a contributor, I want one place to see what changed, why and how it was verified so I can resume work without reconstructing a conversation.

Who benefits — The learner and agents working across sessions.

Intended impact — The learner can assess each feature’s value up front. Agents can continue across scoped tickets without routine interruptions.

Learning goal — Explain how a user need translates into observable behavior and proof.

## BDD

- Given a new ID, when I create a ticket, then I get the plan, instructions, logs and an HTML report.
- Given an existing ID, when I try to reuse it, then the original files remain untouched.
- Given a changed plan, when I check the workspace, then a stale report fails validation.

- Given two clearly scoped tickets, when the first is verified and handed off, then the agent starts the next without a routine approval request.
- Given a material choice that genuinely needs explanation, when the agent records it, then the agent asks why and keeps the rationale pending.

- Given an active ticket, when five minutes pass, then a monitor records a timestamped snapshot in the dedicated subagent’s log.

Acceptance criteria — A contributor can open a ticket, find the intended impact and verify progress from its HTML alone.

## Success criteria

- Both agents open the ticket before work and use a shared set of instructions.
- Every ticket has a structured specification and a standalone, current report.
- Validation flags incomplete files and stale evidence without requiring a guest build.

- Every decision heading includes a valid date, time and UTC offset.
- User decisions are separate from agent choices. Confirmed entries include the user’s rationale. Pending entries include the question asked.

- A logging subagent records agent decisions, context metrics and sources, events and hooks, and suggested harness improvements.

### Required proofs and evidence

2026-12-27 · Local checks passed. The first tests reproduced two gaps. New tickets lacked the specification and report, and a malformed specification passed validation. A further test showed that a confirmed choice without a reason also passed.

`python3 -B -m unittest discover -s tests`

Observed result — 12 tests passed. The suite covers workspace creation, preservation, missing files, invalid IDs, malformed specifications, stale reports, date and time validation, decision fields the contribution hook and the agent monitor. A simulated clock exercised two five-minute intervals. Synthetic usage events verified separation of last input and cumulative tokens.

`python3 tickets/workspace.py check`

Observed result — Checked 2 ticket workspaces. MINIX-001 and MINIX-002 have all seven required files and current HTML reports.

Manual review — Both root agent files route work through the ticket guide. A dedicated recorder started the monitor. No matching usage feed was available in this session. Live token counts remain unverified. Implementation choices moved to the agent logs. Five earlier decisions have stated reasons. Their original times were unavailable, so they carry an explicitly labeled migration timestamp. The new timestamp requirement is in effect. Both agents have instructions to proceed across scoped tickets. A multi-ticket execution run has yet to be observed.

Integration remains open. The checkout denied Git index writes, and the formal Principles audit requires a commit.

### Before vs after states

Before: Five files captured scope and history. No structured BDD or standalone report was required.

After: Each ticket now has a structured specification and a readable report. Validation detects stale reports and incomplete decision entries.

### HTML artefact

[evidence.html](evidence.html)

Status: Locally verified · integration pending

Next: Commit and audit the workflow when Git access is available.
