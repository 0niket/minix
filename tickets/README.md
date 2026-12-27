# Ticket workspaces

Open or resume `tickets/<ticketid>/` before planning, researching, experimenting or implementing a work item. This includes changes to the engineering harness. From the repository root, use the assigned ID or choose the next free `MINIX-NNN` if none exists.

```sh
python3 tickets/workspace.py new MINIX-003 "Describe the outcome"
```

Creation refuses to overwrite existing work. To resume, read the ticket README, ticket.md, agent instructions and both logs first. Fill in the scope, story, scenarios and acceptance criteria before implementation. Keep the README current and append to the logs as work proceeds.

| File | What belongs here |
| --- | --- |
| README.md | Scope, links to the specification and report, status and next step |
| ticket.md | User story, BDD scenarios, success criteria, proofs, before and after states and HTML artefact |
| evidence.html | Standalone development report generated from ticket.md |
| AGENTS.md | Ticket-specific instructions and constraints shared by both agents |
| CLAUDE.md | Import of the local AGENTS.md plus any Claude-specific notes |
| decision-log.md | Explicit user decisions and their stated reasons, including pending questions |
| agent-log.md | Date and time with UTC offset, agent, implementation choices, actions, results, replay commands, blockers and handoff |

Keep research, additional Markdown, one-off scripts, experiments and other ticket-specific artifacts alongside these files. Move reusable OS code, harness tools and regression tests into their normal project paths. Keep private notes, books and generated build or guest evidence under ignored `tmp/` and reference relevant evidence from the ticket.

## Scope and execution

During scoping, identify who benefits, the practical or business impact and the concept the learner should be able to explain. Use the learner’s explanation or prediction when available. Connect each Given/When/Then scenario to acceptance criteria for behavior and success criteria for impact. State what evidence would demonstrate each. A filled template alone cannot establish understanding.

When the outcome, scope, user choices and acceptance examples are clear, execute independently. Choose implementation details, test, verify, refresh the report and record the handoff. Continue to the next clearly scoped ticket in the agreed order without asking for routine approval. If new information requires a user choice about scope or impact, ask a focused question and keep working on independent items. Record blocked dependencies and skip to other ready work when possible.

## User decisions

Record each explicit user choice when it happens. Always use `## YYYY-MM-DD HH:MM:SS ±HHMM — User choice`. Capture the current local date, 24-hour time and UTC offset at logging time with `TZ=Asia/Kolkata date '+%Y-%m-%d %H:%M:%S %z'`. Preserve the original timestamp when clarifying the rationale. Label backfilled entries with the migration time if the original time is unknown. Never invent a decision time. Preserve the user's meaning and distinguish a choice from a suggestion, a question or silence. Keep proposals, agent defaults and implementation reasoning in agent-log.md.

- When the user supplies the reason, write `Status: Confirmed` and `Rationale: …` on separate lines. If a later decision supersedes this one, append a new entry referencing the earlier one.
- For obvious choices, proceed without asking. Mark a self-evident reason as `Rationale: Inferred — …` so it is distinguishable from the user’s words. When a missing reason materially affects scope, impact or a tradeoff, ask a focused question. Write `Status: Pending rationale` and `Question: …` with the actual question. Update the same entry when the user answers. Never attribute an inference to the user.
- If the choice itself is unclear, explain the consequence and ask which option the user intends before acting on it. Avoid requesting confirmation again for a clear instruction.

## Agent log monitor

At the start of active work, the lead spawns one logging subagent for the ticket. The recorder owns agent-log.md. It starts the foreground monitor in a dedicated terminal session, keeps it running through the work and stops it with Ctrl-C at handoff or pause. Use the active ticket ID in place of MINIX-001.

```sh
python3 tickets/monitor.py MINIX-001
```

The monitor appends a timestamped snapshot at startup, every 300 seconds and on graceful shutdown. One monitor can hold the ticket lock at a time. The lead sends the recorder concise updates at decisions, hook events and handoff. The recorder preserves prior entries, adds timestamps with UTC offsets and records the following.

- **Agent decisions** cover implementation choices that needed no user input, their practical reasons and consequences.
- **Context usage** identifies the model, capacity, consumed context and sources for each agent when available. Describe the contribution of skills, agent guidance, history, tool calls, output and attached material. Keep file bytes distinct from tokens.
- **Events and hooks** record actions, actual hook invocations and results, blocked steps, replay commands and handoff. Distinguish configured hooks from observed runs.
- **Suggested harness improvements** connect observed friction to a concrete improvement and how to verify it.

The monitor looks for the current Codex thread's local rollout. A host can instead supply a JSONL feed of `thread/tokenUsage/updated` notifications via `--feed PATH --thread ID`. Use the lead's thread ID for lead metrics and label separate recorder observations. Report only matching counters. Last request input is a snapshot of the prompt size. Cumulative usage across calls can exceed the window. Neither tells us exact remaining capacity. Mark unavailable counts explicitly and keep raw feeds out of version control. The monitor records counters and file sizes. The recorder supplies the interpretation, decisions and observed hook results.

## Development evidence

Use the headings in the generated ticket.md in order. Write BDD examples as Given, When, Then. For each success criterion, include the required proof, observed result, replay command where applicable and any outstanding uncertainty. Keep the baseline and current observation on the single lines beginning `Before:` and `After:`. Under HTML artefact keep the report link, `Status:` and `Next:` lines. The report supports plain paragraphs, single-line bullets and inline code. Replace prompts as evidence becomes available. Identify planned work and missing proof explicitly.

Regenerate after editing ticket.md. Read the HTML alone to verify someone can assess the current state. The checker compares it with ticket.md and checks decision fields. The agent must verify the substance against the conversation and real results.

```sh
python3 tickets/workspace.py report MINIX-001
python3 tickets/workspace.py check
```

Before handoff or commit, update the result and next step, regenerate the relevant report and run the check. Run `python3 tests/test_tickets.py` when changing the workflow.
