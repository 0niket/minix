"""Create and check ticket workspaces from the repository root."""
import argparse
import re
from datetime import datetime
from html import escape
from pathlib import Path

ROOT = Path("tickets")
SPEC = """# {id} — {title}

## User story

As a …, I want … so that …

Who benefits — Identify the person or group.

Intended impact — What improves for them and how will we know?

Learning goal — What concept can the learner explain or predict?

## BDD

- Given …, when …, then …

Acceptance criteria — Describe the behavior the user will accept.

## Success criteria

- Define an observable outcome.

### Required proofs and evidence

No evidence collected yet.

### Before vs after states

Before: Baseline pending.

After: No change verified yet.

### HTML artefact

[evidence.html](evidence.html)

Status: Planned

Next: Define the baseline and acceptance examples.
"""


def paragraphs(body):
    """Render the ticket's plain paragraphs, list items and inline code safely."""
    result = []
    for line in body.splitlines():
        if line.strip():
            content = re.sub(r"`([^`]+)`", r"<code>\1</code>", escape(line))
            result.append("<p>" + re.sub(r"^- ", "• ", content) + "</p>")
    return "".join(result)


def render(ticket):
    text = (ticket / "ticket.md").read_text(encoding="utf-8")
    headings = re.findall(r"^##+ .+$", SPEC, re.M)
    parts = re.split(r"^(##+ .+)$", text, flags=re.M)
    if (parts[1::2] != headings or not all(s.strip() for s in parts[::2])
            or not text.startswith("# ")):
        raise ValueError(f"{ticket}/ticket.md requires a title and sections in order: " +
                         ", ".join(headings))
    title, story, bdd, criteria, evidence, states, report = parts[::2]
    title = escape(title[2:].strip())
    if "[evidence.html](evidence.html)" not in report:
        raise ValueError(f"{ticket}/ticket.md must link to evidence.html")

    def field(name, source):
        match = re.search(rf"^{name}: (.+)$", source, re.M)
        if not match or not match[1].strip():
            raise ValueError(f"{ticket}/ticket.md requires {name}: followed by text")
        return escape(match[1].strip())

    return f"""<!doctype html>
<html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
*{{box-sizing:border-box}}
body{{margin:auto;max-width:960px;padding:5%;background:#f7f8f5;color:#18313a;font:17px/1.55 system-ui,sans-serif}}
header{{border-top:5px solid #11695c;padding-top:1rem}}
small{{letter-spacing:.13em;font-weight:700;color:#11695c}}
h1{{font-size:clamp(1.7rem,4vw,2.7rem);line-height:1.15;margin:.6em 0}}
h2{{font-size:1.2rem;margin:1.5em 0 .5em}}
p{{margin:.55em 0}}
strong{{color:#125848}}
section{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,290px),1fr));gap:1rem}}
article{{padding:1rem 1.3rem;background:white;border:1px solid #cddad7;border-radius:8px}}
article:last-child{{background:#e4f3eb}}
article h2{{margin:0}}
code{{font-size:.9em;overflow-wrap:anywhere;background:#e5ebec;padding:.12em .3em}}
body{{overflow-wrap:anywhere}}
</style>
<header><small>MINIX / DEVELOPMENT EVIDENCE</small><h1>{title}</h1>
<strong>{field("Status", report)}</strong><p>Next step — {field("Next", report)}</p></header>
<main><section>
<article><h2>Before</h2>{field("Before", states)}</article>
<article><h2>After</h2>{field("After", states)}</article>
</section>
<h2>Proofs and evidence</h2>{paragraphs(evidence)}
<h2>User story</h2>{paragraphs(story)}
<h2>BDD scenarios</h2>{paragraphs(bdd)}
<h2>Success criteria</h2>{paragraphs(criteria)}
</main></html>
"""


def write_report(ticket):
    (ticket / "evidence.html").write_text(render(ticket), encoding="utf-8")


AGENT_LOG = """# Agent log

## Agent decisions

Record timestamped implementation choices and why the agent made them.

## Context usage

Model: Unavailable until reported by the host.

Total context window: Unavailable until measured.

Context consumed: Unavailable until measured.

Context contributors: Identify instructions, skills, conversation, tool calls and outputs.

## Events and hooks

Record timestamped actions, observed hook results, evidence, blockers and handoff.

## Suggested harness improvements

Record observed friction and a change that could address it.
"""


def check_agent_log(ticket):
    path = ticket / "agent-log.md"
    text = path.read_text(encoding="utf-8")
    for heading in re.findall(r"^## .+$", AGENT_LOG, re.M):
        if heading not in text.splitlines():
            raise ValueError(f"{path}: missing {heading}")
    context = text.split("## Context usage", 1)[1].split("\n## ", 1)[0]
    for label in re.findall(r"^[A-Za-z ]+:", AGENT_LOG, re.M):
        if not re.search(rf"^{label} \S", context, re.M):
            raise ValueError(f"{path}: missing {label}")


FILES = {
    "ticket.md": SPEC,
    "README.md": "# {id} — {title}\n\n## Scope\n\n[Ticket](ticket.md) · [Evidence](evidence.html)\n\n## Status and next step\n",
    "AGENTS.md": "# Ticket guidance\n\nFollow the root agreement. Add local constraints here.\n",
    "CLAUDE.md": "@AGENTS.md\n",
    "decision-log.md": "# User decisions\n\nUse `## YYYY-MM-DD HH:MM:SS ±HHMM — User choice`. See the [decision workflow](../README.md#user-decisions).\n",
    "agent-log.md": AGENT_LOG,
}


def check_decisions(ticket):
    log = ticket / "decision-log.md"
    text = log.read_text(encoding="utf-8")
    for entry in re.split(r"^## ", text, flags=re.M)[1:]:
        choice = entry.partition("\n")[0]
        stamp, _, title = choice.partition(" — ")
        try:
            if not title.strip() or not re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} [+-]\d{4}", stamp):
                raise ValueError
            datetime.strptime(stamp, "%Y-%m-%d %H:%M:%S %z")
        except ValueError:
            raise ValueError(f"{log}: use ## YYYY-MM-DD HH:MM:SS ±HHMM — User choice") from None
        statuses = re.findall(r"^Status: (.*)$", entry, re.M)
        if statuses == ["Confirmed"]:
            required = "Rationale"
        elif statuses == ["Pending rationale"]:
            required = "Question"
        else:
            raise ValueError(f"{log}: expected Confirmed or Pending rationale for {choice}")
        if not re.search(rf"^{required}: \S", entry, re.M):
            raise ValueError(f"{log}: missing {required} for {choice}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    new = commands.add_parser("new")
    new.add_argument("id")
    new.add_argument("title")
    commands.add_parser("report").add_argument("id")
    commands.add_parser("check")
    args = parser.parse_args()
    if args.command in ("new", "report"):
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", args.id):
            parser.error("Use a single ticket ID beginning with a letter or digit")
        ticket = ROOT / args.id
        if args.command == "report":
            try:
                write_report(ticket)
            except (OSError, ValueError) as error:
                parser.error(str(error))
            return
        try:
            ticket.mkdir(parents=True)
        except FileExistsError:
            parser.error(f"{ticket} already exists. Resume it or choose another ID.")
        for name, template in FILES.items():
            (ticket / name).write_text(template.format(**vars(args)), encoding="utf-8")
        write_report(ticket)
        print(ticket)
        return

    tickets = sorted(p for p in ROOT.iterdir() if p.is_dir() and
                     not p.name.startswith(".") and p.name != "__pycache__")
    if not tickets:
        parser.error("No ticket workspaces found")
    for ticket in tickets:
        missing = [name for name in FILES if not (ticket / name).is_file()
                   or not (ticket / name).read_text(encoding="utf-8").strip()]
        if missing:
            parser.error(f"{ticket} missing or empty files: {', '.join(missing)}")
        try:
            check_decisions(ticket)
            check_agent_log(ticket)
            expected = render(ticket)
        except ValueError as error:
            parser.error(str(error))
        report = ticket / "evidence.html"
        if not report.is_file() or report.read_text(encoding="utf-8") != expected:
            parser.error(f"Missing or stale {report}. Run python3 tickets/workspace.py report {ticket.name}")
    print(f"Checked {len(tickets)} ticket workspaces")


if __name__ == "__main__":
    main()
