# MINIX-004 — Measure Codex prompt pressure per agent

[Ticket](ticket.md) · [Evidence](evidence.html) · [Replay commands](../README.md#replay-without-changing-the-ticket-log)

The monitor separates lead and recorder measurements, reports available source evidence and flags large prompts. The five-minute cadence, ticket lock and append-only lifecycle remain in place.

Local regression and mock-provider checks passed on Linux. Two live Debian runs confirmed recorder isolation across lead compaction. See the evidence for the observed counters and replay procedure.

## Protocol evidence

- [Codex app server](https://developers.openai.com/codex/app-server/) describes thread usage notifications and item lifecycle events.
- [Codex protocol definitions](https://github.com/openai/codex/blob/main/codex-rs/protocol/src/protocol.rs) distinguish the latest sample, cumulative usage, optional window, turn model and stable thread ID. The upstream branch can change.
- For the installed build use `codex --version` and `codex app-server generate-json-schema --out tmp/schema`. Inspect `v2/ThreadTokenUsageUpdatedNotification.json`, `v2/ThreadStartedNotification.json` and `v2/ItemCompletedNotification.json`. The last two lines of the shared fixture intentionally lack valid payloads.
- [Local CLI probe](probe.py) exercises one synthetic turn through both input formats. It starts an isolated app server with a temporary home and a loopback provider, then discards the generated files. Replaying it requires a compatible Codex CLI. The regression suite uses Python alone.
