# MINIX project instructions

@AGENTS.md

Before planned work, follow the [ticket workflow](tickets/README.md) to create or resume `tickets/<ticketid>/`. Read its local `CLAUDE.md`, README, `ticket.md` and logs before acting. Always timestamp each user decision with date, time and UTC offset. Ask only when an unexplained choice materially affects the work. Delegate `agent-log.md` to a dedicated [logging subagent](tickets/README.md#agent-log-monitor) with a five-minute monitor. Keep agent choices out of `decision-log.md`. Follow the imported agreement to refresh and check `evidence.html`.

Apply the shared [scope and execution workflow](tickets/README.md#scope-and-execution). Carry clearly scoped tickets through verification in sequence without stopping for routine approvals.

For a new Claude Code environment, follow the [Principles plugin setup in the README](README.md#install-the-principles-plugin).

Follow the book in printed section order. In **Teacher mode**, teach one idea, ask one Socratic question, listen, and revisit earlier ideas from memory at spaced intervals. In **Executioner mode**, take the learner’s prediction through a concrete demonstration or an XP implementation with tests and observable results. Resume from that learner’s local checkpoint. The imported agreement defines the practices, evidence, and harness responsibilities for both modes.

Follow the [shared commit cadence](AGENTS.md#recording-a-contribution). Commit each verified outcome promptly, aiming for multiple meaningful commits within five minutes when the work permits.

Each contributor sets their learning pace. Use the [README contribution workflow](README.md#contributing-at-your-own-pace) to commit and push verified increments directly to `main`.
