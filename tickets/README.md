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

### Sampling two agents

Use explicit IDs supplied by the host. In a recorder terminal, `CODEX_THREAD_ID` can belong to the recorder. Without `--thread` the first observation is labelled `current`. Without a distinct recorder ID the monitor marks separate measurements unavailable. A shared session ID, parent ID, model, working directory or recent file time cannot identify the recorder.

```sh
python3 tickets/monitor.py MINIX-004 --thread "$LEAD_ID" --recorder-thread "$RECORDER_ID"
python3 tickets/monitor.py MINIX-004 --thread "$LEAD_ID" --recorder-thread "$RECORDER_ID" --feed tmp/notifications.jsonl
```

With no feed, each sample looks for one matching `$CODEX_HOME/sessions/YYYY/MM/DD/rollout-<timestamp>-<id>.jsonl` (default home `~/.codex`). Ambiguous matches are unavailable. A rollout requires the filename match and any `session_meta.id` must agree. For separate files, supply both `--feed PATH` and `--recorder-feed PATH`. Otherwise both IDs use the same notification feed when supplied. The monitor reads existing JSONL files. It does not subscribe to the app server. Keep real inputs private under ignored `tmp/` or outside the checkout.

### Reading a snapshot

- Each sample rescans the feed in append order. The last matching valid input wins. Malformed records and null token events are skipped. An unchanged sample can repeat indefinitely. A recognized compaction clears prior counters and item counts until new evidence arrives. A missing window stays unavailable.
- App-server `thread/tokenUsage/updated` supplies `params.threadId` and `tokenUsage` with `modelContextWindow`, `last.inputTokens` and `total.totalTokens`. Rollout `event_msg` / `token_count` uses `payload.info.model_context_window`, `last_token_usage.input_tokens` and `total_token_usage.total_tokens`. Cumulative usage can exceed the window. Cached input and reasoning output are breakdowns. Never add them again.
- The planning indicator divides **last request input by its reported window**. Below 70% monitor normally, at 70% checkpoint, at 85% consider compaction before a large step. These local thresholds reserve 30% and 15% of the nominal window for planning. They do not measure free space or reproduce Codex automatic compaction. Zero or absent input, invalid capacity and input above capacity suppress the indicator. The December 27 example gives 28,826 / 258,400 = 11.2%. Its 168,387 lifetime tokens play no part.
- A rollout can identify a turn model. A `thread/started` notification can identify a configured or persisted model. Neither proves which backend ran. Usage notifications alone provide no model or source breakdown. Optional `params.contentTokenCount` on `item/completed` measures the latest completed assistant message only.
- Observed items count structured `response_item` records or completed notification items since the last observed compaction in the file. User and assistant messages include history, and a user-role record can include injected context. Skills and attachments count explicit typed parts. Tool calls and standalone outputs count separately. Categories can overlap. Missing categories mean no evidence. File bytes do not prove a file was loaded. The recorder describes known guidance, skills, tools, history and attachments separately. No per-source prompt token costs can be inferred.

### Replay without changing the ticket log

```sh
python3 -B -m unittest discover -s tests
python3 tickets/workspace.py check
python3 -B tickets/monitor.py MINIX-004 --once --thread alpha --recorder-thread beta --feed tests/fixtures/monitor/shared.jsonl
python3 -B tickets/monitor.py MINIX-004 --once --thread alpha --recorder-thread beta --feed tests/fixtures/monitor/shared.jsonl --recorder-feed tests/fixtures/monitor/rollout-2026-12-27T21-04-49-beta.jsonl
```

The synthetic replays show 11.2% for the lead and 85% or 70% for the recorder. Run previews while the ticket lock is free. For a separate local integration check with the Codex CLI installed, run `python3 -B tickets/MINIX-004/probe.py`. It uses an isolated temporary home and a loopback mock provider. Live verification still requires two genuine host threads. Compare each preview with its own latest usage event, then check the next sample after compaction without copying the feed into evidence.

## Development evidence

Use the headings in the generated ticket.md in order. Write BDD examples as Given, When, Then. For each success criterion, include the required proof, observed result, replay command where applicable and any outstanding uncertainty. Keep the baseline and current observation on the single lines beginning `Before:` and `After:`. Under HTML artefact keep the report link, `Status:` and `Next:` lines. The report supports plain paragraphs, single-line bullets and inline code. Replace prompts as evidence becomes available. Identify planned work and missing proof explicitly.

Regenerate after editing ticket.md. Read the HTML alone to verify someone can assess the current state. The checker compares it with ticket.md and checks decision fields. The agent must verify the substance against the conversation and real results.

```sh
python3 tickets/workspace.py report MINIX-001
python3 tickets/workspace.py check
```

Before handoff or commit, update the result and next step, regenerate the relevant report and run the check. Run `python3 tests/test_tickets.py` when changing the workflow.
