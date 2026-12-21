#!/usr/bin/env python3
"""Create the project's documents in `.cursor/docs/` the first time an agent opens the project.

**Why a hook and not the installer.** The installer runs once, by a person, and may be run before the
folder is a project at all. A `sessionStart` hook runs whenever an agent opens the folder, so the files
exist by the time the first question is answered — which is the moment they are needed.

**What it writes, and only when absent.**
- `WORKFLOW.md` — arms the kit. Without it every gate allows, measured: a fresh install answered `allow`
  to a code edit and to a restart.
- `ARCHITECTURE.md` — the drawing. It is written as a template with `<!-- TODO: -->` markers, and
  `gate-understanding.py` refuses a code edit while those markers remain, so the first job is to fill it.
  A project that keeps its drawing under another name in `hookkit.DRAWINGS` already has one and gets none.
- `FLOW.md` — where things happen, also a template with markers and checked by the same gate. Measured: a
  fresh project got only the two above, so it had no flow document and nothing complained, because no
  gate asked for one.
- `AGENTS.md` — the project facts, copied from `AGENTS.md.template` rather than kept as a second copy of
  that text. `gate-understanding.py` refuses a code edit while it holds markers, so it cannot be ignored.

**Inside `.cursor/docs/`, never beside the code.** A project folder that is also a web root serves its top
level, so a document there is a download (`hookkit.DOCS` says why).

**And before every message, `hookkit.DOCS_RULE`** — a rule Cursor always loads, holding `AGENTS.md`, the current plan
and the section lists. It is generated, not a document: rewritten whenever the documents change. A chat keeps the
copy it started with — measured 2026-12-06: rewritten four times, an open chat still had the first — so the copy's
head sends the AI to `WORKFLOW.md` for the current plan.

**It never overwrites a document.** An existing file of either name is left byte-identical. A project that deleted
one on purpose gets it back on the next session — that is the one way it differs from the installer, and
it is deliberate: the files are the kit's own state, not documentation a person maintains by hand.

**It cannot raise.** A `sessionStart` hook that crashes must not stop a session opening; every failure is
swallowed and logged.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import hookkit

HOOKS = Path(__file__).resolve().parent

WORKFLOW = """# Workflow state

## Where we are

Phase: PLAN
Task: (none)
Approved: no
Next: (nothing planned)

## What I understood  (agent: what you think was asked, what you will change, what you assume)

- (not written yet)
- Reused: <file> `<function>`, or New because: `<the new part>` — <why nothing fits>
- Security: <what the change exposes and how it is handled>, or Security: none because <reason>
- Cause: <why the fault happens> — shown by <the log line or command>, or Cause: none because <not a fault>
- Edge: `<a risky case: a save that fails, an empty input, a refused user>` → <what must happen>, or Edge: none because <reason>
- Depends: `<name>` → used by <places>; still ok because <why>, or Depends: none because <reason>
- Traces: <the FLOW.md trace numbers this change touches, e.g. 1, 16b>, or Traces: none because <reason>
- Read: ARCHITECTURE.md — <the sections you used>; FLOW.md — <the traces you used>
- Searched: `<the words this change touches>` → <every file holding them>, or → nothing else
- Docs: <file> — <what this change writes there>, or Docs unchanged because: <reason>

## What the programmer wants

- (nothing yet)
"""

ARCHITECTURE = """# {name} — architecture and invariants

<!--
The drawing: what the program IS, and the rules that must stay true. It does not list the files — `FLOW.md`
owns the file map and the traces, because the same list written in two places drifts apart. Keep them
separate: this file answers "what must not break", FLOW.md answers "what happens when someone acts".

**This file already had code when the kit arrived. Study it, then write down what you found.**

A bounded survey, not a complete reading. In this order, and stop when you have enough to answer the
headings below:
  1. the entry point, in full — the file the systemd unit runs, or main.py / app.py;
  2. the route table — every `@router` path and the function it calls;
  3. the schema — the tables and the module that owns each;
  4. every other file by name and line count only, plus its docstring if it has one.

What you cannot answer from that, write as `unknown — <what you would need to check>`. That is an answer,
and it is honest. A guessed rule is loaded as fact on every turn and is worse than no rule at all; a
heading you cannot fill may be deleted outright.

A code edit is refused while any `<!-- TODO:` marker remains here, so this is the first job: the markers
go when you have either answered the heading or recorded it as unknown.

When a change alters a rule, a table or a flow described here, update the matching section in the same
change and refresh the `Last verified against the code` line.
-->

**What this is:** <!-- TODO: one sentence — what the program does, for whom. -->

**Stack and entry point:** <!-- TODO: language, framework, port, the file to run, the systemd unit. -->

**Last verified against the code:** release `unknown`.

## Contents

<!-- TODO: one line per `##` and `###` heading below, in order: `- <heading> — <what it covers>`. Read this
     first, then the sections it points to. `check-drift.py --check` refuses a heading missing from it. -->

## Data

<!-- TODO: the tables or files that hold state, and which module owns each. -->

## Invariants — do not break these

<!-- TODO: numbered rules the code depends on. Each one: what must stay true, and what breaks if not.
     These are what a change is checked against, so a vague invariant is worse than none. -->

## Modules — one section per feature that has rules

<!-- TODO: this is where the original organization file grew from 45 lines to 3,231, and it is the one
     section a template cannot supply. Give a module its own `###` section when it has an invariant of its
     own or has broken twice; a module with neither needs no section.

     Each module section answers the four questions that a change to it must not get wrong:

         ### Tasks
         **Owns:** routers/tasks.py, templates/tasks.html, static/tasks.js.
         **Rules:** a doer may postpone but not reassign; a reopen clears `done_at`.
         **Data:** `tasks`, `task_events`, `task_reads`, `task_reminders`.
         **Traps:** the status must be written before `_record()`, or the event log disagrees.

     Start with the module you are changing. An empty heading here is honest; a guessed rule is not. -->

## Logging

<!-- TODO: which logger is actually configured, what an important event writes, and what must never be
     logged (anything a person typed). -->

## How a change is made here

<!-- TODO: only what is peculiar to THIS codebase — a migration step, a cache to clear, a file to touch.
     The general release ritual lives in AGENTS.md ("Every change ships as a release"); repeating it here
     is the drift this kit exists to stop, because the two copies disagree within a month. -->

## Things that have bitten us

<!-- TODO: each past failure, with the file that caused it. This is the section that stops a repeat. -->
"""

FLOW = """# Flow — where things happen
<!--
This file answers "where does a click go?" — the file map and the movement. ARCHITECTURE.md answers "what
must not break". The file list belongs here and only here: written in both files it drifts, and then
neither is trusted.

**Study the code, then write down what you found — the same bounded survey as ARCHITECTURE.md.**

The file map is cheap: one line per file from the survey, with what calls it. The traces are not — a
3,000-line router cannot be followed end to end in one pass. For a module too large to trace now, write:

    **<module>**: unknown — not traced yet; start at <the route or function you would follow>

That is a real entry and it is better than a plausible chain you did not verify. A trace marked unknown is
a known gap; a trace invented is a rule someone will rely on.

A code edit is refused while any `<!-- TODO:` marker remains here, so this is answered in the same job as
ARCHITECTURE.md and before any feature work.
-->

## Every file, and what it is for

<!-- TODO: one line per file: what it owns and what calls it. Name the file, not the folder. -->

## Events and processes

<!-- TODO: timers, background loops, queues, systemd units, and what starts each. A project with none says
     so in one line — that is an answer, not a gap. -->

## Traces — a click, all the way to the row

<!-- TODO: one numbered trace per user action that matters. Start at the button or the request, name every
     function it passes through, and end at the row it writes:

         1. "Post" pressed -> static/chat.js `send()` -> POST /chat/send
            -> routers/chat.py `send()` -> `_insert()` -> `messages`
            rule: `_insert` writes before the broadcast, or the other client reads nothing.
            Involved: static/chat.js (since 12), routers/chat.py (since 12), db.py (since 30)

     `Involved:` is every file the feature needs, with the release each joined. A release is refused while
     a code file it changed is in no trace's `Involved:` line.

     Traces are what a change is checked against. If a trace cannot be followed end to end in the code,
     that is a finding worth recording, not a blank. -->
"""

# **The first job, sent to the agent instead of pasted by the reader.** Measured: the instruction sheet asked
# a person to copy a long prompt into the chat by hand — work the hook can do, because `sessionStart` accepts
# `additional_context`. Kept short on purpose: it is read once, on the session that creates the files, and the
# full walkthrough stays in {kit}.
#
# The bounded survey and the `unknown` allowance are the two things that make this followable on a mature
# codebase. Measured: installed onto 37,173 lines, an unbounded "read the code and fill every heading" left a
# person with 19 `TODO`s and nothing to write.
STUDY_TASK = """The guardrail kit has just created {missing} in this project's `.cursor/docs/`. **Fill them in from the code, before
any feature work** — a code edit is refused while a template marker remains, so this is the first job. Ask the
reader to type `{generate}` first; this is how to do it when they do.

**Survey boundedly. Do not read the whole codebase.** In this order, and stop when the headings can be answered:

1. the entry point, in full — the file the systemd unit runs, or main.py / app.py;
2. the route table — every `@router` path and the function it calls: a list, not the bodies;
3. the schema — the tables or files that hold state, and which module owns each;
4. every other file by name, line count and docstring only. Never a whole file above ~1,000 lines.

Then:
- **ARCHITECTURE.md** — what the program is, its stack and entry point, the data, the invariants (quote
  `file:line` for each), one section per module that has rules of its own, the logging, and the traps the
  code proves. It does **not** hold the file map. It opens with `## Contents`: write it last, one line per `##`
  and `###` heading you kept — `- <heading> — <what it covers>` — and never delete it.
- **FLOW.md** — the file map (one line per file and what calls it), the events and background processes, and
  one numbered trace per action that matters: button or request → every function → the row it writes. Each
  trace ends with `Involved: <path> (since <release>), …` — every file the feature needs; a release is
  refused while a changed code file is in no trace's `Involved:` line.
- **AGENTS.md** — where the truth lives, how a release ships, how to test without real data, and the rules
  that keep repeating.

**Where the survey did not reach, write `unknown — <what you would need to check>`.** That is a correct
entry, not a failure: a guessed rule is loaded as fact on every turn. Delete a heading you cannot answer — never
`## Contents`.

Then fill `## What I understood` in WORKFLOW.md with `Asked:`, `Reused:` or `New because:`, `Security:`,
`Cause:`, `Edge:`, `Depends:` (who else uses this and why they still work), `Read:`
naming a section of each document, `Searched:` naming the words you searched for, and `Docs:` saying what you
wrote. Show the reader what you wrote, in plain words,
and do not write code until then. The full walkthrough is in {kit}."""


MISSING_KIT = """**Tell the reader first: guardrail files are missing from this project.** The install wrote them and
something removed them since — usually a `git checkout` of a branch that does not track `.cursor/hooks/`:

{files}

Until they are back, the gates that need them refuse. Give the reader this command to restore them, and do not
recreate the files by hand:

    {command}"""


SETUP_UNFINISHED = """**Setup was not finished when this chat started.** These lines were measured then:

{lines}

Open each reply with them, before the TLDR, only while `bash .cursor/hooks/install.sh --check .` still prints
them — run it again after a step is done, and once it prints none, drop them. `nudge-reply.py` asks for them while
a step is undone, and asks you to drop them once setup is finished.

**A document step (STEP 2 or 3) comes before any other work.** Do not start the reader's task. Ask one question —
with the question form if you have it: type `{generate}` to have the documents written now. On that phrase, follow
`.cursor/docs/install-mustdo.txt` yourself: PROMPT A if the project has code, PROMPT B if it is empty, PROMPT C if
the drawing is written but its `## Contents` is incomplete. Writing the design documents needs no `approve` while
the step is undone; code is refused until it is done.

**SVN (STEP 4) does not block.** Ask the reader for the url, the username, and the password or the path of a pem
key. Write them into `.cursor/svn.conf` as `url:`, `username:`, `password:` or `pem:` lines; never print the file
or the password. Then run `python3 .cursor/hooks/svn.py check`, do what it names (a `chmod`, a wrong url), and run
`python3 .cursor/hooks/svn.py checkout`. Say once that a pem path keeps the password out of the chat history."""


# **The documents are put in front of the AI; asking it to open them did not work.** Measured in sandbox
# (2026-12-05): "how it work?" was answered with no file opened, and the note asking for one reaches the AI only at
# its next tool call — a chat answer has none. Cursor always loads a rule's body, so this copies the start of each
# document into one before every message. Each part is cut at `DOCS_RULE_WORDS`: organization's drawing alone is
# 46,216 words, so whole documents cannot ride on every message — the section lists say where to look.
DOCS_RULE_WORDS = 2000
DOCS_RULE_HEAD = """---
description: This project's documents, copied from .cursor/docs/ before every message
alwaysApply: true
---
# This project's documents

Copied from `.cursor/docs/` by `first-run.py` before every message — do not edit this file; edit the document.
**A chat keeps the copy it started with**, so in a long chat this can be older than the file: take the phase,
the approval and the plan from `WORKFLOW.md` opened this turn. This is the start of each document, not all of
it. Before answering from a section named below, find it by searching its heading this turn and open it there —
never at a line number remembered from an earlier turn."""
TRACE_TITLE = re.compile(r"^(?:\*\*)?\d+[a-z]?\.\s")


def capped(text: str, name: str) -> str:
    """`text` up to `DOCS_RULE_WORDS` words, cut at a line, with a pointer to the rest."""
    kept: list[str] = []
    words = 0
    for line in text.splitlines():
        words += len(line.split())
        if words > DOCS_RULE_WORDS:
            kept.append(f"\n… cut at {DOCS_RULE_WORDS} words — open `{hookkit.DOCS}/{name}` for the rest.")
            break
        kept.append(line)
    return "\n".join(kept).strip()


def docs_rule(project: Path) -> str:
    """The rule's text: AGENTS.md, the current plan, the drawing's Contents, FLOW.md's headings and traces."""
    def read(name: str) -> str:
        try:
            return hookkit.doc(project, name).read_text(errors="replace")
        except OSError:
            return ""

    parts = [DOCS_RULE_HEAD]
    facts = read(hookkit.FACTS_FILE)
    if facts.strip():
        parts.append(f"## {hookkit.FACTS_FILE} — whole\n\n" + capped(facts, hookkit.FACTS_FILE))
    state = read(hookkit.STATE_FILE)
    for heading in ("## Where we are", "## What I understood"):
        body = hookkit.section(state, heading)
        if body:
            parts.append(f"## {hookkit.STATE_FILE} — {heading[3:]}\n\n" + capped(body, hookkit.STATE_FILE))
    drawing = next((name for name in hookkit.DRAWINGS if hookkit.doc(project, name).is_file()), "")
    contents = hookkit.section(read(drawing), hookkit.CONTENTS) if drawing else ""
    if contents:
        parts.append(f"## {drawing} — its Contents\n\n" + capped(contents, drawing))
    flow = [line for line in read("FLOW.md").splitlines() if line.startswith("## ") or TRACE_TITLE.match(line)]
    if flow:
        titles = "\n".join(line if len(line) <= 160 else line[:157] + "…" for line in flow)
        parts.append("## FLOW.md — its headings and traces\n\n" + capped(titles, "FLOW.md"))
    return "\n\n".join(parts) + "\n"


def write_docs_rule(project: Path) -> None:
    """Rewrite `hookkit.DOCS_RULE` when its text changed; one log line with the word count."""
    rule = project / hookkit.DOCS_RULE
    text = docs_rule(project)
    try:
        if rule.is_file() and rule.read_text(errors="replace") == text:
            return
        rule.parent.mkdir(parents=True, exist_ok=True)
        rule.write_text(text)
    except OSError as error:
        hookkit.record("docs rule", f"{project.name}: not written: {error}")
        return
    hookkit.record("docs rule", f"{project.name}: {len(text.split())} words")


RELOAD_ALARM = HOOKS / ".reload-alarm"


def claim_reload_alarm(chat: str | None, event: str) -> None:
    """Turn install's `.reload-alarm` into one `KitNote` for this chat, then delete the marker.

    **Install is a shell script** — it cannot journal for a conversation it does not know. The next
    typed message (`beforeSubmitPrompt`) claims the marker so `read-journal.py` / `nudge-reply.py` can
    make the agent tell the reader once (choice B, 2026-12-06).

    **A chat that starts after the install already has the new rules.** Measured in organization on 2026-12-13:
    a Qwen session started at 23:51, four minutes after `.167` was installed, and its first message was told to
    quit and start qwen again. On `sessionStart` the chat's id is added under the note; such a chat is not told,
    and the marker waits for a chat that was open during the install.
    """
    try:
        if not RELOAD_ALARM.is_file():
            return
        lines = RELOAD_ALARM.read_text(errors="replace").splitlines()
        if event == "sessionStart":
            if chat:
                with RELOAD_ALARM.open("a") as marker:
                    marker.write(chat + "\n")
            return
        if chat and chat in (line.strip() for line in lines[1:]):
            hookkit.record("reload alarm", f"{chat}: started after the install, not told")
            return
        RELOAD_ALARM.unlink()
    except OSError:
        return
    text = lines[0].strip() if lines else ""
    if text:
        hookkit.journal_line(chat, "KitNote", text)


def project_for(payload: dict) -> Path:
    """The folder this session was opened on.

    `workspace_roots` is what a payload carries; the folder above the hooks is the fallback, and it is the
    right answer for a kit installed inside a single project.
    """
    roots = payload.get("workspace_roots")
    if isinstance(roots, list) and roots and isinstance(roots[0], str):
        candidate = Path(roots[0])
        if candidate.is_dir():
            return candidate
    return hookkit.ROOT


def main() -> int:
    payload = hookkit.read_payload()
    project = project_for(payload)

    # Only a project that carries a state file is governed. Writing `WORKFLOW.md` here is what makes a
    # fresh install a governed project instead of a folder of files that do nothing.
    state = hookkit.state_path(project)
    created: list[str] = []
    try:
        state.parent.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass
    if not state.is_file():
        try:
            state.write_text(WORKFLOW)
            created.append(hookkit.STATE_FILE)
        except OSError:
            pass

    # **A drawing under its other name is still the drawing.** A second, empty `ARCHITECTURE.md` beside
    # `AGENT_MEMORY.md` would be chosen first by the gate and refuse every code edit until the project held
    # two blueprints — the drift this kit exists to prevent.
    drawing = hookkit.doc(project, "ARCHITECTURE.md")
    if not any(hookkit.doc(project, name).is_file() for name in hookkit.DRAWINGS):
        try:
            drawing.write_text(ARCHITECTURE.format(name=project.name))
            created.append("ARCHITECTURE.md")
        except OSError:
            pass

    # **The flow file was missing and nothing said so.** Measured: a fresh project got `WORKFLOW.md` and
    # `ARCHITECTURE.md` only, so it had no record of where a click goes — and no gate asked, which is the
    # silent-gap failure this kit exists to remove. Same rule as the drawing: written once, as a template,
    # never overwritten.
    flow = hookkit.doc(project, "FLOW.md")
    if not flow.is_file():
        try:
            flow.write_text(FLOW)
            created.append("FLOW.md")
        except OSError:
            pass

    # **The facts file travels with the hook, not as a second copy of its text.** `AGENTS.md.template`
    # beside this file is the one source; copying it keeps this hook and the installer in step when the
    # template changes. Absent template means an older install, and a missing facts file is better than a
    # skeleton invented here that answers the template check with a shape it does not expect.
    facts = hookkit.doc(project, "AGENTS.md")
    template = HOOKS / "AGENTS.md.template"
    if not facts.is_file() and template.is_file():
        try:
            facts.write_text(template.read_text(errors="replace"))
            created.append("AGENTS.md")
        except OSError:
            pass

    # **The ledger is created the same way, from its own template.** Measured: the kit's rule names
    # `CHANGELOG.md` as the record of what changed and why, `install.sh` did not ship one, and every project
    # in this workspace was missing it — `newbot` and `diagram` had no history of any kind. Written only when
    # absent, so a project that already keeps one (or records on a Release page) is never overwritten.
    changelog = hookkit.doc(project, "CHANGELOG.md")
    changelog_template = HOOKS / "CHANGELOG.md.template"
    if not changelog.is_file() and changelog_template.is_file():
        try:
            changelog.write_text(changelog_template.read_text(errors="replace"))
            created.append("CHANGELOG.md")
        except OSError:
            pass

    if created:
        hookkit.record("first run", f"{project.name}: wrote {', '.join(created)}")

    if hookkit.governed(project):
        write_docs_rule(project)

    # **A message arms the kit too, not only a new chat.** Measured in airouter (2026-12-04): the install ran in
    # the terminal of the window already open, the chat's `sessionStart` had passed, no document was written, and
    # without `WORKFLOW.md` every hook stayed silent — "hi" got no setup instruction. On `beforeSubmitPrompt` only
    # the writes above run; `nudge-reply.py` then asks the reply for the setup warning, now that the project is
    # governed. That event takes `continue`, not context.
    #
    # **Reload alarm is claimed only on a real message.** `sessionStart` has no reader turn yet; claiming there
    # left a `KitNote` in the journal that every later reply check in the same hooks folder saw (verify fixtures).
    # The next typed message is when the agent must tell the reader to reload the window; `sessionStart` only
    # marks the chat as started after the install.
    event = str(payload.get("hook_event_name"))
    if event in ("sessionStart", "beforeSubmitPrompt"):
        claim_reload_alarm(hookkit.conversation(payload), event)
    if event == "beforeSubmitPrompt":
        print(json.dumps({"continue": True}))
        return 0

    # **A kit file the install wrote and something later removed.** Measured on a Mac: `install.sh` wrote
    # `svn.py`, then `git checkout project` deleted it, and nothing said so — no hook ever rewrites a hook file.
    # `.kit-manifest` lists what was installed (`<md5> <path>`, relative to the folder the kit sits in). This
    # reports; it writes nothing, because putting the kit back is the installer's job.
    kit_root = HOOKS.parent.parent
    missing: list[str] = []
    try:
        for line in (HOOKS / ".kit-manifest").read_text(errors="replace").splitlines():
            path = line.split(" ", 1)[-1].strip()
            if path and not (kit_root / path).is_file():
                missing.append(path)
    except OSError:
        pass
    if missing:
        hookkit.record("first run", f"{project.name}: kit files missing: {', '.join(missing)}")

    # **The study task is sent to the agent, not pasted by the reader.** Measured: `install-mustdo.txt` asked
    # a person to copy a long prompt out of a text file and into the chat, which is work the hook can do —
    # Cursor's `sessionStart` contract accepts `additional_context`, injected into the conversation's initial
    # context. So the first session arrives already knowing what to fill in and what is forbidden until then.
    #
    # Only on the session that created the files: once the documents exist, the gate speaks for itself and a
    # repeated instruction would be noise on every future session.
    context: list[str] = []
    if missing:
        context.append(MISSING_KIT.format(
            files="\n".join(f"- `{path}`" for path in missing),
            command=hookkit.REINSTALL.format(project=kit_root),
        ))
    # **Every session, not only the first.** An unfinished step is the reader's to do, and a warning said once is
    # forgotten — measured on 2026-12-02: bot, diagram and newbot each had STEP 2 and STEP 4 undone.
    warning = hookkit.setup_warning(project)
    if warning:
        context.append(SETUP_UNFINISHED.format(lines="\n".join(warning), generate=hookkit.GENERATE))
    if created:
        context.append(STUDY_TASK.format(
            generate=hookkit.GENERATE,
            name=project.name,
            missing=", ".join(created),
            kit=f"{hookkit.DOCS}/install-mustdo.txt",
        ))
    if context:
        print(json.dumps({"additional_context": "\n\n".join(context)}))
        return 0
    return hookkit.allow()


if __name__ == "__main__":
    sys.exit(main())
