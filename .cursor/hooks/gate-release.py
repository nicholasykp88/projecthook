#!/usr/bin/env python3
"""Check a service restart's paperwork **for that project**, then put the restart to the reader.

**Why this exists.** A rule file is read once and fades; a hook runs on the command itself. On
2026-11-14 twenty-two deploys went out with the documentation written late or not at all, which is
what a rule with no enforcement buys.

**Two decisions, two owners.** Whether the release is documented is checked here, from the project's own
files. Whether to ship is the reader's: a restart that passes is answered `ask`, so Cursor shows it to them
and runs it only if they allow it. A typed word did this job before, and the agent could still run the
restart without it.

**Recorded after it ran.** `ask` means this hook never learns the answer, so the same file is registered on
`afterShellExecution`, which carries no exit code — so that run asks systemd whether the unit is still running a
few seconds later, and records nothing while it is not. Then it writes the release into `WORKFLOW.md`, hashes the
design documents and resets the task.

**A restart is found by its words, not parsed.** Any command in the line (split at `; && || &` and newlines,
pipelines kept whole) that says restart, start or reload is a restart, and each word in it is tried as a
project name. Loose on purpose: `bash -c`, `eval`, `xargs` and `systemd-run` each slipped past a parser
once, and a loose match costs one question to the reader.

**A project is governed only if it carries a `WORKFLOW.md`**, the same opt-in the other hooks use. In a
workspace that governs nothing, every restart is allowed straight through, so dropping this kit into a
workspace cannot stop anybody's deploy.

The order of the checks is deliberate: **approval first**, then the restatement, then the paperwork.
Without the first, the state file is a note to self — written when convenient, ignored when busy.

**What ships is in SVN, where the project names a repository.** A restart runs whatever is on disk, so a
working copy with uncommitted paths is refused, and the revision is written into `Release:` after the restart
ran. Both come from `svn.py` and are local commands; a project with no `url` in `svn.conf` is reported by
`install.sh`, not refused here.

**Where nothing is restarted, the commit is the release.** A project no systemd unit on this computer belongs to
(`has_service()`) — a Mac, a site served from its files — releases by `svn.py commit`. A commit that carries
product code gets the same checks, minus "nothing uncommitted", and is put to the reader; after it ran, it is
recorded the same way. A commit of documents only is never a release. With a service, a commit that carries code
meets the same checks and is refused until they pass, but is not asked: the restart is the release there.
"""

from __future__ import annotations

import grp
import hashlib
import os
import pwd
import re
import shlex
import stat
import subprocess
import sys
import time
import urllib.request
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path

import hookkit

# **A missing `svn.py` must refuse in a sentence, not a traceback.** Measured: a branch switch deleted it, and
# `import svn` crashed — fail-closed refused the restart, but told the reader nothing they could act on.
try:
    import svn
    SVN_MISSING = False
except ImportError:
    SVN_MISSING = True

HOOKS = Path(__file__).resolve().parent

# The commands in a command line, the verb that makes one a restart, and the words tried as project names.
# A pipeline is one command: `echo unit | xargs systemctl restart` names its unit before the pipe.
COMMAND_SEPARATOR = re.compile(r"&&|\|\||[;&\n]")
RESTART_VERB = re.compile(r"\b(?:restart|start|reload)\b", re.I)
WORD = re.compile(r"[A-Za-z][\w@.-]*")
# A heredoc's body is a program's text, not commands. Measured: a release script whose text said "start" and
# named `svn.py` was asked as a restart. A body line counts only when it also names a service manager, so
# `bash <<EOF` with `systemctl restart x` inside is still a restart.
HEREDOC = re.compile(
    r"<<-?[ \t]*(['\"]?)(?P<tag>\w+)\1(?P<rest>[^\n]*)\n(?P<body>.*?)^[ \t]*(?P=tag)[ \t]*$", re.M | re.S
)
SERVICE_MANAGER = re.compile(r"\b(?:systemctl|service)\b")
# `svn.py commit`, the script's path, and the words after it up to the next command.
SVN_COMMIT = re.compile(r"(?P<script>[^\s'\";&|]*svn\.py)\s+commit\b(?P<rest>[^;&|\n]*)")

# A declared doc check is given this long before it is reported as failed rather than waited on. The
# gate itself is registered with `timeout: 10`, so a slower check would be killed by the caller first
# and the reader would see a timeout instead of the reason.
DOC_CHECK_TIMEOUT = 5
# How long after a restart the unit must stay up to be recorded. The after-run is registered with `timeout: 20`
# for this wait plus the doc checks. Measured in organization release 288: the app died 0.3 seconds after its
# start, and systemd (`RestartSec=3s`) had counted a restart by 3.5 seconds.
UNIT_SETTLE_SECONDS = 5

# **Where an installed copy learns that a newer kit exists.** The reader asked for an update reminder for people
# who installed from GitHub, checked only when they release: the release question is shown every time anyway.
# Two seconds at most, and any failure adds nothing — a reminder must never stop a release.
KIT_VERSION_URL = "https://raw.githubusercontent.com/nicholasykp88/projecthook/main/.cursor/hooks/VERSION"
KIT_FETCH_TIMEOUT = 2
KIT_STAMP = re.compile(r"^(\d{4}-\d{2}-\d{2})\.(\d+)$")


def read_config_release(project: Path) -> str:
    """The release stamp in the project's config.yaml, or empty when it cannot be read."""
    try:
        text = (project / "config.yaml").read_text(errors="replace")
    except OSError:
        return ""
    found = re.search(r"^release:\s*(\S+)\s*$", text, re.M)
    return found.group(1) if found else ""


def read_architecture_stamp(project: Path) -> str:
    """The release named on the project's "Last verified against the code" line."""
    try:
        text = hookkit.doc(project, "ARCHITECTURE.md").read_text(errors="replace")
    except OSError:
        return ""
    found = re.search(r"Last verified against the code:\*\*[^,]*,\s*release\s*`([^`]+)`", text)
    return found.group(1) if found else ""


def docs_commands(project: Path) -> list[str]:
    """The doc checks a project declared, one per `Docs:` line of its state file.

    **Why a declaration and not a guess.** No script can tell whether prose matches the code, but a
    project usually already has a tool that can answer a *narrow* part of it — `route_index.py --check`
    for the endpoint table, a line-count check for the file map. This hook cannot know that tool's
    name, and hard-coding one project's tool would deny every project that does not have it. So the
    project names its own checks, and a project that names none is checked by none.

    One command per line, and the line may repeat: splitting a single line on `;` was tried and broke
    every command that legitimately contains one.
    """
    try:
        text = hookkit.state_path(project).read_text(errors="replace")
    except OSError:
        return []
    # **`Docs:` means two things in one file, and they must not collide.** In the header it is a command the
    # gate runs (`Docs: python3 doclines.py --check`); inside `## What I understood` it is the claim that a
    # change updated a document (`Docs: ARCHITECTURE.md — invariant 1`). Measured: the claim was read as a
    # command and the deploy was refused for "could not run `ARCHITECTURE.md — invariant 1`".
    #
    # Only the restatement section is excluded, not "everything after it". Measured: a fixture with its
    # `Docs:` declaration at the end of the file lost the check entirely, and a real project laid out the
    # same way would have deployed with no doc check and no warning.
    #
    # The parse itself is `hookkit.field_pairs` — the one place a field is read — so the bullet and the
    # `Field:` shape are handled there and not a second time here.
    body = hookkit.section(text, "## What I understood")
    return [
        command
        for line in text.splitlines()
        if not (body and line.strip() and line.strip() in body)
        for field, command in hookkit.field_pairs(line)
        if field == "docs" and command
    ]

def run_doc_check(project: Path, command: str) -> str:
    """Empty when the check passed, otherwise a line saying what it reported."""
    try:
        result = subprocess.run(
            shlex.split(command), cwd=project, capture_output=True, text=True, timeout=DOC_CHECK_TIMEOUT
        )
    except (OSError, ValueError, subprocess.SubprocessError) as failure:
        # A check that cannot run is reported, never silently treated as passing: the reader declared
        # it, so they believe it is protecting them.
        return f"could not run `{command}`: {failure}"
    if result.returncode == 0:
        return ""
    lines = (result.stdout + result.stderr).strip().splitlines()
    first = next((line.strip() for line in lines if line.strip()), "") or "no output"
    return f"`{command}` reported: {first}"


def stamp_date(stamp: str) -> str:
    """The long date a stamp's day corresponds to: "2026-11-14" -> "14 November 2026"."""
    found = re.match(r"(\d{4})-(\d{2})-(\d{2})", stamp)
    if not found:
        return ""
    year, month, day = (int(part) for part in found.groups())
    months = [
        "January", "February", "March", "April", "May", "June",
        "July", "August", "September", "October", "November", "December",
    ]
    if not 1 <= month <= 12:
        return ""
    return f"{day} {months[month - 1]} {year}"


def release_page_has_entry(project: Path, stamp: str) -> bool:
    """Whether the project's Release page carries an entry for this deploy.

    A release entry is not required for a change a user cannot see — a refactor, a doc edit — but
    this hook cannot tell those apart. It therefore accepts **any** entry whose day heading matches
    the stamp's date, which is what "documented today" looks like in practice, and leaves the
    judgement of *what* to record to the agent and the person.

    **A project without the page is not asked for one** — the opt-in rule `changelog_has_entry` follows.
    Measured: only `organization` keeps `templates/bugfix.html`, so `bot`, `newbot` and `diagram` were refused
    every restart for a file they had never chosen to keep.
    """
    page = project / "templates" / "bugfix.html"
    if not page.exists():
        return True
    try:
        text = page.read_text(errors="replace")
    except OSError:
        return False
    day = stamp_date(stamp)
    if not day:
        # An unreadable stamp cannot be matched against a heading; do not block on it here, the
        # stamp checks above already report a missing or malformed release.
        return True
    return day.lower() in text.lower()


def changelog_has_entry(project: Path, stamp: str) -> bool:
    """Whether the project's `CHANGELOG.md` carries an entry for this release.

    **Why this exists.** The kit's own rule names `CHANGELOG.md` as the ledger — *"what changed, and why?"*,
    appended and never rewritten — but `install.sh` did not ship one, so every project was missing the file
    the rule named. Measured in this workspace: `organization` kept a Release page, `bot` had a
    describe-the-present memory file with **zero dated entries**, and `newbot` and `diagram` had nothing at
    all. A Release page says what shipped to a user; it does not say what was measured or what replaced it,
    which is the part that stops a fix being undone by the next agent.

    **A project without the file is not asked for it.** That is the opt-in rule every gate here uses, and it
    keeps a project whose history is a Release page from being forced to rewrite real entries into a second
    place. `install.sh` creates the file from a template for any project that will take one, so the check
    applies from the moment the file exists.

    The heading carries the stamp: `## 2026-01-01.1`. Matching the whole stamp rather than its date is
    deliberate — two releases in one day are two entries, and a same-day reuse would pass while saying
    nothing about the second.
    """
    path = hookkit.doc(project, "CHANGELOG.md")
    if not path.is_file():
        return True
    try:
        text = path.read_text(errors="replace")
    except OSError:
        # Unreadable is not absent: the file is there and this hook cannot see it. Falling through would
        # refuse a deploy for a permission the agent cannot fix, and the doc checks above already report it.
        return True
    # **A file still holding the installer's `<!-- TODO:` marker is a template, not a ledger.** Measured:
    # once the installer created the file everywhere, requiring an entry refused every deploy in every
    # project until someone filled in a document they had not chosen to keep. The marker is the same one
    # that governs the drawing and `AGENTS.md`: adoption is deleting it.
    if hookkit.is_template(text):
        return True
    return re.search(r"(?m)^#{2,3}\s+" + re.escape(stamp) + r"\b", text) is not None


def _set_line(text: str, label: str, value: str) -> str:
    """Set a `Label: value` line, adding it after the `Next:` line when the file has none.

    **`re.sub` alone wrote nothing.** Measured: a project whose state file has never been through a
    deploy is written from the template, which holds `Phase`, `Task`, `Approved` and `Next` and no
    release lines — so both substitutions matched nothing, the file was rewritten unchanged, and the
    gate reported a deploy it never recorded. One project looked fine only because its file already
    carried the lines from an earlier release.
    """
    line = f"{label}: {value}"
    if re.search(rf"^{re.escape(label)}:", text, re.M):
        return re.sub(rf"^{re.escape(label)}:.*$", line, text, flags=re.M)
    # No line yet: put it with the other facts, right after `Next:`, so the header stays readable.
    if re.search(r"^Next:.*$", text, re.M):
        return re.sub(r"^Next:.*$", lambda found: found.group(0) + "\n" + line, text, count=1, flags=re.M)
    return text


# **The documents a change is supposed to keep in step.** The restatement claims what a change wrote
# into the design documents (`Docs:`); nothing checked the claim, which is the reader's objection: a claim
# nobody checks is a sentence. A hash per file, written after each deploy, is the cheapest thing that can
# prove the document moved — and it needs no git, which none of the projects here has.
DOC_STATE = ".cursor/hooks/.doc-hashes"


# **The stamp line is the one line a release is required to change.** `gate-release.py` refuses a deploy
# whose `ARCHITECTURE.md` stamp does not match the release, so every deploy touches that line — and that
# alone changed the hash, which cleared the staleness check. Measured: a drawing whose stamp said 187 while
# its body still described 186 passed, because the bytes differed. The hash therefore ignores the stamp:
# only content counts.
STAMP_LINE = re.compile(r"^.*Last verified against the code.*$", re.M)


def digest(path: Path) -> str:
    """A hash of a document's content, with the release stamp removed.

    A stamp is a claim about *when* the file was read, not about what it says. Hashing it let a release
    satisfy the staleness check by bumping one line — the exact opposite of the check's purpose.
    """
    try:
        text = path.read_text(errors="replace")
    except OSError:
        return ""
    return hashlib.md5(STAMP_LINE.sub("", text).encode()).hexdigest()


def snapshot(project: Path) -> dict[str, str]:
    """The hash of every design document the project keeps."""
    return {name: digest(hookkit.doc(project, name)) for name in hookkit.DESIGN_DOCS
            if hookkit.doc(project, name).is_file()}


def saved_snapshot(project: Path) -> dict[str, str]:
    """The hashes written at the last allowed deploy, or {} when there has never been one."""
    try:
        text = (project / DOC_STATE).read_text(errors="replace")
    except OSError:
        return {}
    found: dict[str, str] = {}
    for line in text.splitlines():
        parts = line.split(None, 1)
        if len(parts) == 2:
            found[parts[1].strip()] = parts[0]
    return found


def last_deploy(project: Path) -> float | None:
    """When the gate last recorded a release, as epoch seconds, or None when it never has."""
    try:
        text = hookkit.state_path(project).read_text(errors="replace")
    except OSError:
        return None
    found = re.search(r"^Last deploy:\s*(\d{4}-\d{2}-\d{2} \d{2}:\d{2})", text, re.M)
    if not found:
        return None
    try:
        return datetime.strptime(found.group(1), "%Y-%m-%d %H:%M").timestamp()
    except ValueError:
        return None


def code_changed_since_deploy(project: Path) -> list[Path]:
    """The product code files newer than the last deploy recorded in the state file.

    Uses file times rather than a second hash store: `Last deploy` is already written by the gate, so this
    adds no state. A project with no recorded deploy is not judged — there is nothing to compare to.

    **What SVN ignores is the app's data, not its code.** Measured in organization, 2026-12-20 17:03: a user's
    uploaded `data/uploads/…/f2552b….html` and five daily backups of it were demanded in trace 23's `Involved:`
    line, and the agent wrote all six there. A top-level name in `svn.ignored_names()` is left out.
    """
    when = last_deploy(project)
    if when is None:
        return []
    ignored = svn.ignored_names(project) if not SVN_MISSING else set()
    return [path for path in hookkit.code_changed_since(project, when)
            if path.relative_to(project).parts[0] not in ignored]


def stale_documents(project: Path) -> list[str]:
    """The design documents that changed under the code and were never brought back in step.

    **This is the check the reader asked for.** Measured in a simulation: a change rounded `cart.py`'s
    total, `ARCHITECTURE.md` still said "adds prices as given", the restatement carried a `Docs:` line
    claiming an update, and every gate allowed it — the claim was never compared with the file. The
    drawing then described behaviour the code no longer had.

    A document is stale when code has changed since the last deploy and that document is byte-identical
    to what it was then. A document with no recorded hash yet is not judged, so an existing project is
    told once rather than blocked forever.
    """
    before = saved_snapshot(project)
    if not before:
        return []
    if not code_changed_since_deploy(project):
        return []
    now = snapshot(project)
    return [name for name, was in before.items() if now.get(name) == was]


# A trace's file list in FLOW.md: `Involved: auth.py (since 219), routers/chat.py (since 197)`.
INVOLVED_LINE = re.compile(r"^.*\bInvolved:(.*)$", re.M)


def trace_involved(flow: str, trace: str) -> str | None:
    """The `Involved:` lines of trace `trace`, joined; "" when it has none; None when FLOW.md has no such trace."""
    lines = hookkit.trace_text(flow, trace)
    if lines is None:
        return None
    return "\n".join(found for line in lines for found in INVOLVED_LINE.findall(line))


# A quote in the plan's `Asked:` line: the reader's own words, in straight or curly double quotes.
QUOTED = re.compile(r"[\"“]([^\"“”]{8,})[\"”]")


def plain(text: str) -> str:
    return " ".join(text.lower().split())


def unkept_reader_words(project: Path) -> str:
    """Why this release's instruction is not kept in a named trace, or "" when it is (or the plan names none).

    The reader's words of this task are quoted in `Asked:`; one of them must be a `Reader said` line in a trace the
    plan names, so the next change to that feature is held to them.
    """
    named = hookkit.plan_traces(project)
    if not named:
        return ""
    quotes = [plain(quote) for claim in hookkit.state_fields(project, "asked") for quote in QUOTED.findall(claim)]
    if not quotes:
        return "the plan's `Asked:` line quotes none of the reader's words"
    try:
        flow = hookkit.doc(project, "FLOW.md").read_text(errors="replace")
    except OSError:
        return ""
    said = [plain(line) for trace in named for kind, _, line in hookkit.behaviour_lines(flow, trace)
            if kind == "Reader said"]
    if any(quote in line for quote in quotes for line in said):
        return ""
    return f"no `Reader said` line in trace {', '.join(named)} holds the reader's words from `Asked:`"


def behaviour_drift(project: Path) -> list[str]:
    """One sentence per behaviour the release did not handle as the plan said: a kept one whose lines moved since
    `approve`, a changed one whose lines did not, or a changed one no `Tested:` line names with before and after."""
    before = hookkit.approved_behaviours(project)
    if before is None:
        return []
    now = hookkit.trace_behaviours(project)
    answers = hookkit.plan_behaviours(project)
    tested = [line.lower() for line in hookkit.state_fields(project, "tested")
              if "before:" in line.lower() and "after:" in line.lower()]
    problems: list[str] = []
    for number, lines in before.items():
        answer = answers.get(number)
        if answer == "kept" and now.get(number) != lines:
            problems.append(f"behaviour {number} is marked kept, and its lines in FLOW.md changed since `approve`")
        if answer == "changed" and now.get(number) == lines:
            problems.append(f"behaviour {number} is marked changed, and its `Rule ({number})` line was not rewritten")
        if answer == "changed" and not any(re.search(rf"\b{re.escape(number)}\b", line) for line in tested):
            problems.append(f"behaviour {number} is marked changed, and no `Tested:` line names it with before and after")
    return problems


def unknown_traces(project: Path) -> list[str]:
    """The trace ids the plan's `Traces:` line names that FLOW.md does not have."""
    named = hookkit.plan_traces(project) or []
    if not named:
        return []
    try:
        flow = hookkit.doc(project, "FLOW.md").read_text(errors="replace")
    except OSError:
        return []
    return [trace for trace in named if trace_involved(flow, trace) is None]


def files_missing_from_traces(project: Path) -> list[str]:
    """The code files changed since the last deploy that no `Involved:` line in `FLOW.md` names.

    **The reader asked for one place per feature that lists every file it touches** — "setting a permission,
    many pages involved and many places edited". Measured in `organization`: trace 10 named 3 files while
    about 25 code files touch permissions, so the next change had to search them all again. Only the files
    this release changed are demanded, so a project fills its lists as it touches them, not all at once.
    The file map at the top of `FLOW.md` does not count: it says what a file is, not which feature needs it.

    **Since `.99`, the traces the plan names.** With `Traces: 1, 16b` a file must be in one of *those* lists;
    with `Traces: none because …` or no line, any trace's list counts, as before.
    """
    changed = code_changed_since_deploy(project)
    if not changed:
        return []
    try:
        flow = hookkit.doc(project, "FLOW.md").read_text(errors="replace")
    except OSError:
        return []
    named = hookkit.plan_traces(project)
    if named:
        listed = "\n".join(trace_involved(flow, trace) or "" for trace in named)
    else:
        listed = "\n".join(INVOLVED_LINE.findall(flow))
    missing: list[str] = []
    for path in sorted(changed):
        relative = path.relative_to(project).as_posix()
        if not re.search(rf"(?<![\w/.-]){re.escape(relative)}(?![\w/])", listed):
            missing.append(relative)
    return missing


def record_documents(project: Path) -> None:
    """Write the hash of each design document, after a deploy was allowed.

    Called beside `record_deploy`, because both answer the same question later: what did the project look
    like when this release went out.

    **A failed write is logged, never swallowed.** Measured: the path is `<project>/.cursor/hooks/.doc-hashes`,
    and when the hooks live somewhere else the parent directory does not exist, so the write raised
    `FileNotFoundError` — which the old `except OSError: pass` hid. The next deploy then found no baseline and
    allowed a stale drawing with no message at all. The only place in this kit where silence is worse than
    noise: a missing baseline disables the check that the whole design rests on.
    """
    path = project / DOC_STATE
    lines = [f"{value} {name}" for name, value in sorted(snapshot(project).items())]
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(lines) + ("\n" if lines else ""))
    except OSError as failure:
        hookkit.record("failed", f"document hashes not written to {path}: {failure}")


def record_deploy(project: Path, stamp: str, moment: str, revision: str) -> None:
    """Rewrite the two fact lines after a deploy is allowed.

    The gate is the only thing that knows a release really went out, so it is the only thing that
    should write this down. A hand-maintained "last deploy" is wrong the first time somebody
    forgets, and then every reading of that file is suspect.

    `Release:` names the stamp and the SVN revision, each where the project has one: `2026-11-25-189 r412`.
    The stamp stays first, because the "Last release" heading takes the first word.
    """
    path = hookkit.state_path(project)
    try:
        text = path.read_text(errors="replace")
    except OSError:
        return
    text = _set_line(text, "Last deploy", moment)
    # A project with neither has no release to name; an empty `Release:` line would read as one that was lost.
    release = " ".join(part for part in (stamp, f"r{revision}" if revision else "") if part)
    if release:
        text = _set_line(text, "Release", release)
    try:
        path.write_text(text)
    except OSError:
        pass


def reset_for_next_task(project: Path) -> None:
    """Put the state file back to PLAN after a successful deploy.

    **The restatement is wiped on purpose.** It described the release that just went out; left in
    place it would be read as an answer about the *next* task, which is worse than an empty one.
    """
    path = hookkit.state_path(project)
    try:
        text = path.read_text(errors="replace")
    except OSError:
        return
    text = re.sub(r"^Phase:.*$", "Phase: PLAN", text, flags=re.M)
    text = re.sub(r"^Task:.*$", "Task: (none)", text, flags=re.M)
    text = re.sub(r"^Approved:.*$", "Approved: no", text, flags=re.M)
    text = re.sub(r"^Next:.*$", "Next: (nothing planned)", text, flags=re.M)
    # **A field's value can run past one line, and the rest was left behind.** Measured in `organization`: the
    # previous task's report began with `Next:` and continued for eleven lines, but only the first line was
    # replaced — so `Next: (nothing planned)` sat directly above a paragraph beginning *"is already
    # 2026-11-24-187 but the restart has not been run"*. That reads as an instruction for the next task, and
    # nothing marks it as old. A stale sentence under a fresh header is worse than no sentence.
    #
    # **The header is a list of fields, so anything else in it is stranded prose.** `## Where we are` is read
    # by `read_state()`, which only understands `Field: value`; free text in that section is never read and
    # only misleads a person. Removing it here is the root cause, not a tidy-up: the reset's job is to leave a
    # header the next task can be written into.
    head = re.search(r"(?m)^## Where we are\s*$\n(.*?)(?=^## |\Z)", text, re.S)
    if head:
        # **Evidence lines are dropped here, not kept.** `Tested:` and `Log:` describe the release that just
        # went out, and the body wipe below already carries them into `### Last release`. Keeping them here as
        # well prints the same two lines twice — measured in this change's own test, and that is the kind of
        # duplication this kit exists to prevent. They are history, not the next task's state.
        kept_lines: list[str] = []
        for line in head.group(1).splitlines():
            stripped = line.strip()
            if not stripped or re.match(r"^[A-Za-z][A-Za-z ]*:", stripped):
                if re.match(r"^(Tested|Log):", stripped):
                    continue
                kept_lines.append(line)
        text = text[:head.start(1)] + "\n".join(kept_lines).rstrip("\n") + "\n\n" + text[head.end(1):]
    # Measured in a real project: `(.*?)(?=^## )` requires a following `## ` heading, and `WORKFLOW.md` ends
    # with `## What I understood` — so the substitution matched nothing, every release left the previous
    # task's answer in place, and the next session read "Asked: round the total" as its own task. The second
    # failure the same test found: `Tested:` and `Log:` live *inside* that section, so wiping it destroys the
    # only record of what was run — the release page records what a user saw, not what was tested.
    #
    # So: the answer is replaced, but the two evidence lines are carried forward into a short "last release"
    # block above the placeholder. A released task's test and log line are history, not the next task's answer.
    #
    # **Only this task's Tested/Log — not the previous note's.** Scraping the whole body also kept lines already
    # under `### Last release`, so each wipe stacked old + new. Measured 2026-12-06: a second wipe left two
    # Tested and two Log under one heading. Strip `RELEASE_BLOCK` first (same pattern `understood()` uses).
    body = re.search(r"(^## What I understood.*?$\n)(.*?)(?=^## |\Z)", text, re.M | re.S)
    if body:
        previous = body.group(2)
        this_task = hookkit.RELEASE_BLOCK.sub("", previous)
        kept = [line.strip().lstrip("-*+ ").strip() for line in this_task.splitlines()
                if re.match(r"^\s*[-*+]?\s*(Tested|Log):", line)]
        evidence = ""
        if kept:
            stamp = re.search(r"^Release:\s*(\S+)", text, re.M)
            title = stamp.group(1) if stamp else "previous"
            evidence = "\n### Last release (" + title + ")\n" + "\n".join("- " + k for k in kept) + "\n\n"
        text = text[:body.start(2)] + evidence + hookkit.PLACEHOLDER + "\n\n" + text[body.end(2):]
    try:
        path.write_text(text)
    except OSError:
        pass


def tested_result(project: Path) -> str:
    """The recorded test line, or "" when the project has not opted in.

    **A claim needs a result.** The line must read `<command or name> -> <result>`; measured, a release
    went out with no browser test at all, and a bare word like "done" would have satisfied any looser
    check. The result half is what the reader can argue with.

    The line is found by `hookkit.state_fields`, which is the one place the bullet and the field name are
    parsed. This function keeps only what is about the *content*: a present-but-empty `Tested:` is refused,
    because opting out means having no line at all.
    """
    for claim in hookkit.state_fields(project, "tested"):
        if not claim:
            # The scanner never returns an empty value, so this can only be reached if that changes.
            return "no result: (empty)"
        # `->` is the separator between what was run and what it returned.
        if "->" not in claim:
            return f"no result: {claim}"
        ran, _, result = claim.partition("->")
        if not ran.strip() or not result.strip():
            return f"no result: {claim}"
        return claim
    return ""


def log_pattern(project: Path) -> str:
    """The recorded log pattern, or "" when the project declared none.

    `<pattern>` is what the line should contain — a FLOW verb and its subject. A bare word would match
    anything in the journal, so the check refuses a pattern shorter than two words.
    """
    for pattern in hookkit.state_fields(project, "log"):
        if len(pattern.split()) < 2:
            return f"no pattern: {pattern}"
        return pattern
    return ""


# A case is the backticked words just before an arrow, so `save fails` → the form keeps `login_username` names one
# case and not two. A template placeholder (`<…>`) is no case.
#
# **An arrow is not the only way to write one.** Measured in `organization` on 2026-12-09: `` - Edge: `Undo` under
# the newest change → drawing back `` was reported as an Edge line naming no case, the release was held, the agent
# reworded four lines to satisfy it, and the plan changed — so the reader typed `approve` a third time. When no case
# sits against an arrow, the first backticked case in the line is the case.
EDGE_CASE = re.compile(r"`([^`<]+)`\s*(?:→|->)")
BACKTICKED = re.compile(r"`([^`<]+)`")


def edge_cases(claim: str) -> list[str]:
    """The risky cases an `Edge:` line names."""
    cases = EDGE_CASE.findall(claim)
    if cases:
        return cases
    first = BACKTICKED.search(claim)
    return [first.group(1)] if first else []


def untested_edges(project: Path) -> list[str]:
    """Each `Edge:` case that no `Tested:` line names, or `no case: <line>` for an Edge line that names none.

    `Edge: none because …` names no case on purpose and passes. A case counts as tested when its words appear,
    in any case, in a `Tested:` line — a claim of shape, like the rest of the plan.
    """
    tested = " ".join(hookkit.state_fields(project, "tested")).lower()
    problems: list[str] = []
    for claim in hookkit.state_fields(project, "edge"):
        if claim.lower().startswith("none because"):
            continue
        cases = edge_cases(claim)
        if not cases:
            problems.append(f"no case: {claim}")
        problems.extend(case for case in cases if case.strip().lower() not in tested)
    return problems


# An `after:` that is a run that passed: the word PASS anywhere after it — organization writes `after: <what it
# saw> (PASS)`. `PASS as code` is a code read, not a run; `NOT yet passed` holds no PASS word.
AFTER_PASSED = re.compile(r"\bafter:.*\bPASS\b(?!\s+as\s+code)", re.I)


PARKED_PLANS = re.compile(r"^## Parked plans\b.*?(?=^## |\Z)", re.M | re.S)


def this_task_text(text: str) -> str:
    """A state file without its `### Last release` block and its `## Parked plans` section — this task only.

    Measured in organization's WORKFLOW.md: `## Parked plans` held release 306's `Tested:` lines, and one of their
    passes counted as proof for plan 319."""
    return hookkit.RELEASE_BLOCK.sub("", PARKED_PLANS.sub("", text))
# The reader's question opens with this when `unproven_cases()` names any.
UNPROVEN = "Not proven yet — allowing ships untested what nobody has seen pass: {}. "


def unproven_cases(project: Path) -> list[str]:
    """Each `Tested:` line of this task whose `after:` is not a pass, as `<case> — after: <its words>`.

    **Measured in organization, release 317:** the iPhone share "fix" shipped on `after: pending vega's build — NOT
    yet passed`, the question said "Its paperwork is complete", and the fix was wrong. Code the server cannot run
    still ships — the reader decides — but the question names it first. The `### Last release` block is stripped.
    """
    try:
        text = hookkit.state_path(project).read_text(errors="replace")
    except OSError:
        return []
    cases: list[str] = []
    for line in hookkit.field_lines(this_task_text(text), "tested"):
        if "after:" not in line.lower() or AFTER_PASSED.search(line):
            continue
        named = re.search(r"`([^`]+)`", line)
        after = line[line.lower().index("after:") + len("after:"):].strip()
        if len(after) > 200:
            after = after[:200].rsplit(" ", 1)[0] + " …"
        cases.append(f"`{named.group(1) if named else line[:60]}` — after: {after}")
    return cases


def unproven_fix(project: Path) -> bool:
    """Whether the plan names a fault's cause but no `Tested:` line of this task shows `before:` and `after:`.

    `Cause: none because …` is not a fix and passes. Only this task counts (`this_task_text()`), so the previous
    release's before/after and a parked plan's cannot prove this one. A pending `after:` passes here — the reader
    picked that, 2026-12-20 — and `unproven_cases()` names it in their question instead.
    """
    try:
        text = this_task_text(hookkit.state_path(project).read_text(errors="replace"))
    except OSError:
        return False
    causes = [claim for claim in hookkit.field_lines(text, "cause") if not hookkit.is_skeleton(claim)]
    if all(claim.lower().startswith("none because") for claim in causes):
        return False
    return not any("before:" in line.lower() and "after:" in line.lower()
                   for line in hookkit.field_lines(text, "tested"))


# `New because:` anywhere in a line: organization writes `Reused: … New because: …` on one line, and
# `hookkit.field_pairs()` reads only a line's first label.
NEW_BECAUSE = re.compile(r"\bNew because:(.*)", re.I)
# A document a `Docs:` line names: `Docs: FLOW.md trace 5, ARCHITECTURE.md — the gates`.
NAMED_DOCUMENT = re.compile(r"\b[\w-]+\.md\b")


def new_names_missing(project: Path) -> list[str]:
    """Each part this task calls new that a document it says it updated does not hold, as "`name` — FLOW.md".

    The part is the first backticked words after a `New because:`, a trailing `()` dropped; the documents are the
    design documents and CHANGELOG.md that a `Docs:` line of `## What I understood` names and the project keeps.
    **Measured in `.172`:** the plan's `New because:` named `this_task_text()` and its `Docs:` named FLOW.md; FLOW.md
    never held it, and `stale_documents()` passed FLOW.md because other lines of it had changed.
    """
    try:
        text = hookkit.state_path(project).read_text(errors="replace")
    except OSError:
        return []
    plan = hookkit.section(this_task_text(text), "## What I understood")
    names: list[str] = []
    for line in plan.splitlines():
        for found in NEW_BECAUSE.finditer(line):
            # A label inside backticks (`New because:`) is the plan quoting the label, not using it.
            if line.count("`", 0, found.start()) % 2:
                continue
            first = BACKTICKED.search(found.group(1))
            if first:
                names.append(first.group(1).removesuffix("()"))
    claimed = {name for line in hookkit.field_lines(plan, "docs") for name in NAMED_DOCUMENT.findall(line)}
    missing: list[str] = []
    for document in (*hookkit.DESIGN_DOCS, "CHANGELOG.md"):
        path = hookkit.doc(project, document)
        if document not in claimed or not path.is_file():
            continue
        held = path.read_text(errors="replace")
        missing += [f"`{name}` — {document}" for name in names if name not in held]
    return missing


def verdict(project: Path, committing: bool = False) -> dict[str, str]:
    """Allow, or deny with every problem the release has — one refusal, not one per attempt.

    **Every problem at once.** Measured in organization on 2026-12-11 03:26–03:28: the checks stopped at the first
    problem, so one release took five restart attempts, each refused for the next thing (phase, untested cases,
    SVN, the host's mode, SVN again).
    """
    problems = list(release_problems(project, committing))
    if not problems:
        return {"permission": "allow"}
    if len(problems) == 1:
        return problems[0]
    return {
        "permission": "deny",
        "user_message": f"{len(problems)} things hold this release:\n" + "\n".join(
            f"{at}. {problem['user_message']}" for at, problem in enumerate(problems, 1)),
        "agent_message": f"Deploy blocked by {len(problems)} problems — fix all of them, then retry once:\n" + "\n".join(
            f"{at}. {problem['agent_message']}" for at, problem in enumerate(problems, 1)),
    }


def release_problems(project: Path, committing: bool = False) -> Iterator[dict[str, str]]:
    """Each refusal the release earns, in the order a reader fixes them.

    `committing` is the release by `svn.py commit`: the commit itself empties `svn status`, so that check is skipped.
    """
    where = project.name + "/" + hookkit.STATE_FILE
    phase = hookkit.read_state(project)

    current = phase.get("phase", "").upper()
    # **The approval field is a word, and a comment after it must not change the verdict.** Measured:
    # `Approved: yes  # agreed` gave `"yes  # agreed"`, so a deploy the reader had approved was refused. The
    # first token is the value; anything after it is the reader's note.
    words = phase.get("approved", "no").lower().split()
    approved = words[0] if words else "no"
    if current not in ("VERIFY", "RELEASE"):
        yield {
            "permission": "deny",
            "user_message": (
                f"{where}: workflow phase is {current or 'unset'} — a deploy happens in VERIFY or "
                "RELEASE. Update it once the work has been checked."
            ),
            "agent_message": (
                f"Deploy blocked: {where} says phase {current!r}. The order is PLAN → APPROVED → "
                "IMPLEMENT → VERIFY → RELEASE; set Phase to VERIFY once the change is tested."
            ),
        }
    if approved != "yes":
        yield {
            "permission": "deny",
            "user_message": (
                f"{where}: this work is not marked approved. Set `Approved: yes` only after the plan "
                "was agreed, or say what changed."
            ),
            "agent_message": (
                f"Deploy blocked: {where} says `Approved: no`. Rule 4 requires the user to confirm "
                "the plan before code is written; do not set this yourself."
            ),
        }

    # **Check that the interpretation was written down.** This cannot verify the agent understood the
    # request — no script can — but it guarantees the reader was shown a plain-words restatement
    # before anything shipped, which is the part that catches a misreading in time.
    if not hookkit.understood(project):
        yield {
            "permission": "deny",
            "user_message": (
                f"`## What I understood` in {where} is still empty. Restate in plain words what was "
                "asked and what changed, so the reader can catch a misreading before it ships."
            ),
            "agent_message": (
                f"Deploy blocked: the 'What I understood' section of {where} is missing, empty, or "
                "still the placeholder. Write two or three bullets: what you think was asked, what "
                "you changed, what you assumed."
            ),
        }

    # **A project with no `release:` line has no stamp, so nothing is compared with one** — the drawing's stamp,
    # the Release page's day and the changelog heading are skipped; the checks after them need no stamp and still
    # apply. Measured: `bot` has no `config.yaml`, and `newbot` and `diagram` have one with no `release:`, so every
    # restart of the three was refused here for a line that only `organization` keeps.
    stamp = read_config_release(project)

    architecture = read_architecture_stamp(project)
    # Only checked where the project keeps an architecture file: a project without one has nothing
    # that can go stale, and demanding one would turn a documentation habit into a barrier.
    if stamp and architecture and architecture != stamp:
        yield {
            "permission": "deny",
            "user_message": (
                f"{project.name}/{hookkit.DOCS}/ARCHITECTURE.md is stamped {architecture} but the release is "
                f"{stamp}. Update its \"Last verified against the code\" line."
            ),
            "agent_message": (
                f"Deploy blocked: ARCHITECTURE.md's stamp is {architecture!r}, config.yaml's is "
                f"{stamp!r}. They must match in the same change."
            ),
        }

    if stamp and not release_page_has_entry(project, stamp):
        day = stamp_date(stamp)
        yield {
            "permission": "deny",
            "user_message": (
                f"Nothing on {project.name}'s Release page for {day or stamp}. Add an entry before "
                "deploying, or say why this release has nothing a user would notice."
            ),
            "agent_message": (
                f"Deploy blocked: {project.name}/templates/bugfix.html has no entry dated {day!r}."
            ),
        }

    # **The ledger, when the project keeps one.** A Release page answers "what did a user get?"; this
    # answers "what changed, and why?", which is the question the next agent asks and the one a release
    # page cannot answer. The heading carries the whole stamp, so two releases in a day are two entries.
    if stamp and not changelog_has_entry(project, stamp):
        yield {
            "permission": "deny",
            "user_message": (
                f"{project.name}/{hookkit.DOCS}/CHANGELOG.md has no `## {stamp}` entry. Add one saying what changed and "
                "how it was proven — the next reader needs the reason, not just the fact."
            ),
            "agent_message": (
                f"Deploy blocked: {project.name}/{hookkit.DOCS}/CHANGELOG.md has no `## {stamp}` heading. This project "
                "keeps a changelog, so each release adds one entry. Say what was measured, what replaced "
                "it, and the command that proved it — an entry that says only 'fixed it' is worth nothing "
                "in a year. Newest first."
            ),
        }

    # **The documents a project told us to check.** Last, because it is the slowest and the least
    # specific: a deploy whose stamp and release page are already right is one where a stale doc map is
    # the only thing left to blame. A project that declares no check passes here, which is what keeps
    # the kit usable in a project with no doc tooling at all.
    for command in docs_commands(project):
        problem = run_doc_check(project, command)
        if problem:
            yield {
                "permission": "deny",
                "user_message": (
                    f"{where} declares a doc check and it failed — {problem}. Fix the document or the "
                    "check before deploying."
                ),
                "agent_message": (
                    f"Deploy blocked: {where} has `Docs: {command}`, and it failed — {problem}. "
                    "Update the document it checks, or remove the line if the check is wrong."
                ),
            }

    # **A document nobody touched while the code changed is a document that now lies.** This is the check
    # the reader asked for, and it does not need a `Docs:` declaration or any tooling: it compares each
    # design document with the hash recorded at the last deploy, and refuses when code has moved and the
    # document has not. Measured in a simulation: `cart.py`'s total was rounded, `ARCHITECTURE.md` still
    # said "adds prices as given", the restatement claimed it had been updated, and every gate allowed the
    # deploy — the claim was never compared with the file.
    stale = stale_documents(project)
    if stale:
        listed = ", ".join(f"`{name}`" for name in stale)
        yield {
            "permission": "deny",
            "user_message": (
                f"{listed} has not changed since the last deploy, but the code has. The release waits until it "
                "holds this change. A drawing that describes the old behaviour is worse than none — the next "
                "reader trusts it."
            ),
            "agent_message": (
                f"Deploy blocked: {listed} is byte-identical to the last deploy while product code has "
                "changed since then. Update the section this change made inaccurate (and the "
                "`Last verified against the code` line), then retry. A note in "
                f"`{hookkit.STATE_FILE}` does not count — the document has to hold the change."
            ),
        }

    # **A document that changed is not a document that holds the change.** `stale_documents()` passes FLOW.md
    # when any line of it moved; this asks for the part the plan itself calls new.
    missing = new_names_missing(project)
    if missing:
        listed = "; ".join(missing)
        yield {
            "permission": "deny",
            "user_message": (
                f"The plan calls these new, and a document it says it updated does not name them: {listed}. "
                "The release waits until that document describes them."
            ),
            "agent_message": (
                f"Deploy blocked: {listed}. Each is the first backticked name after a `New because:` in {where}, "
                "and a `Docs:` line there says that document was updated. Describe it in that document, or correct "
                "the `Docs:` line."
            ),
        }

    # **Every file this release changed belongs to a feature's trace.** The reader asked where to find
    # everything a feature involves — a permission touches many pages — and the trace is that place.
    unknown = unknown_traces(project)
    if unknown:
        ids = ", ".join(unknown)
        yield {
            "permission": "deny",
            "user_message": f"The plan names trace {ids} in `Traces:`, and FLOW.md has no such trace.",
            "agent_message": (
                f"Deploy blocked: `Traces:` names {ids}, which FLOW.md does not have. Correct the number, or write "
                "the trace in FLOW.md (`**N. <the action>**`, the path it takes, then `Involved: …`). A changed plan "
                "needs the reader's `approve` again."
            ),
        }
    unlisted = files_missing_from_traces(project)
    if unlisted:
        named = ", ".join(f"`{name}`" for name in unlisted[:10])
        if len(unlisted) > 10:
            named += f" and {len(unlisted) - 10} more"
        traces = hookkit.plan_traces(project)
        involved = f"the `Involved:` line of trace {', '.join(traces)}" if traces else "any trace's `Involved:` line"
        yield {
            "permission": "deny",
            "user_message": (
                f"{named} changed since the last deploy but is not in {involved} in FLOW.md. "
                "Add each to the trace of the feature it serves, so the next change finds every file."
            ),
            "agent_message": (
                f"Deploy blocked: {named} changed since the last deploy and is not in {involved} in `FLOW.md`. "
                "Add it there as `Involved: <path> (since <release>), …`, or name the trace it belongs to in "
                "`Traces:` (a changed plan needs `approve`) — the file map at the top does not count."
            ),
        }

    # **The reader's words are kept for the next change, and the behaviours went as the plan said.**
    unkept = unkept_reader_words(project)
    if unkept:
        yield {
            "permission": "deny",
            "user_message": f"Your words for this change are not kept in FLOW.md yet: {unkept}.",
            "agent_message": (
                f"Deploy blocked: {unkept}. Quote the reader in `Asked:` (`Asked: \"<their words>\"`), and add "
                "`Reader said (<this release>): \"<their words>\"` to the trace of the feature they shaped, so the "
                "next change to it is held to them. Earlier `Reader said` lines stay."
            ),
        }
    drift = behaviour_drift(project)
    if drift:
        yield {
            "permission": "deny",
            "user_message": "The change did not keep to the behaviour list you approved: " + "; ".join(drift) + ".",
            "agent_message": (
                "Deploy blocked: " + "; ".join(drift) + ". A kept behaviour's lines stay as they were at `approve` — "
                "if it had to change, mark it changed and ask the reader. A changed one gets its `Rule` line "
                "rewritten and a `Tested: `<id> …` -> before: …; after: …` line."
            ),
        }

    # **Was it tested?** A restart ships whatever is on disk. The order puts this after the paperwork
    # because a stamp and a release page are cheap, and a test is the thing that costs time — so a
    # release that has both but no test is exactly the case worth refusing.
    # **A phase that claims the work is checked must show what was run.** `VERIFY` and `RELEASE` say the
    # change has been tested, so a project standing in either one has to record the test. Measured:
    # release 176 shipped with no browser test while the file said `Phase: VERIFY`; with only a `Tested:`
    # check, that release was still allowed, because there was no line to fail.
    tested = tested_result(project)
    if tested.startswith("no result:"):
        yield {
            "permission": "deny",
            "user_message": (
                f"{where} has a `Tested:` line with no result in it. Write what you ran and what it "
                "returned, as `Tested: <command> -> <result>`."
            ),
            "agent_message": (
                f"Deploy blocked: `Tested: {tested[len('no result: '):]}` names no result. Write the "
                "command and its outcome, e.g. `Tested: browser_test.py -> PASS`. A claim the reader "
                "cannot contradict is not evidence."
            ),
        }
    if not tested:
        yield {
            "permission": "deny",
            "user_message": (
                f"{where} says {current}, which claims the work has been checked, but records no test. "
                "Add `Tested: <what you ran> -> <what it returned>`."
            ),
            "agent_message": (
                f"Deploy blocked: {where} is at {current} and has no `Tested:` line. That phase means "
                "the change was verified, so name the check you ran and its outcome — a browser test, a "
                "test file, a curl of the pages — as `Tested: <command> -> <result>`. Write the line only "
                "after running it."
            ),
        }

    # **Was each risky case tested?** Measured in organization release 211: 20 tested paths, all where the save
    # works; the case its AI had noticed — a save that fails — shipped untested and stored a staff record with
    # no login on its first real use. The plan names the cases; this holds the restart until each is tested.
    untested = untested_edges(project)
    unnamed = [problem[len("no case: "):] for problem in untested if problem.startswith("no case: ")]
    if unnamed:
        yield {
            "permission": "deny",
            "user_message": f"{where} has an `Edge:` line that names no case in backticks.",
            "agent_message": (
                f"Deploy blocked: `Edge: {unnamed[0]}` names no case. Write it as `Edge: `<case>` → <what must "
                "happen>` — the case in backticks, then an arrow — or `Edge: none because <reason>`."
            ),
        }
    elif untested:
        listed = ", ".join(f"`{case}`" for case in untested)
        yield {
            "permission": "deny",
            "user_message": f"{where} names risky cases that were not tested: {listed}.",
            "agent_message": (
                f"Deploy blocked: the plan's `Edge:` cases {listed} appear in no `Tested:` line. Test each one — "
                "make the save fail, send the empty input, sign in as the refused user — and record it as "
                "`Tested: <case>: <command> -> <result>`. Write the line only after running it."
            ),
        }

    # **A fix is proven by a test that failed before it.** The reader picked "test first": a `Tested:` line
    # that only passes cannot tell a fix from a test that never reached the fault.
    if unproven_fix(project):
        yield {
            "permission": "deny",
            "user_message": f"{where} names a fault's cause, but no test shows it failing before the fix.",
            "agent_message": (
                "Deploy blocked: the plan has a `Cause:`, and no `Tested:` line of this task holds both "
                "`before:` and `after:`. Run the test on the code without the fix, then with it, and write "
                "`Tested: `<case>` -> before: FAIL; after: PASS`. Write the line only after running both."
            ),
        }

    # **Was the event instrumented?** This is a claim, not proof — see the module docstring. It is
    # refused only when the line exists and says nothing usable, or when a phase that claims the work is
    # checked has no line at all.
    logged = log_pattern(project)
    if logged.startswith("no pattern:"):
        yield {
            "permission": "deny",
            "user_message": (
                f"{where} has a `Log:` line with no usable pattern. Write what the journal should show, "
                "as `Log: <FLOW verb and subject>`."
            ),
            "agent_message": (
                f"Deploy blocked: `Log: {logged[len('no pattern: '):]}` does not name what to look for. "
                "Write something the journal would contain, e.g. `Log: FLOW signal people`. One word "
                "would match anything and prove nothing."
            ),
        }
    if not logged:
        yield {
            "permission": "deny",
            "user_message": (
                f"{where} says {current} but records no `Log:` line. Name the event this release "
                "instrumented, so the journal can explain it later."
            ),
            "agent_message": (
                f"Deploy blocked: {where} is at {current} and has no `Log:` line. A change that cannot "
                "be read in the journal cannot be debugged from it. Add the FLOW line where the event "
                "happens, then record what it will print as `Log: <pattern>`."
            ),
        }

    # **Last, because it is the one a commit fixes:** every line above changes files, and each change would
    # need committing again. A restart runs what is on disk, so what is on disk must be what SVN holds.
    uncommitted = "" if committing else svn.release_problem(project)
    if uncommitted:
        yield {
            "permission": "deny",
            "user_message": f"{project.name}: {uncommitted}.",
            "agent_message": (
                f"Deploy blocked: {uncommitted}. This project keeps its releases in SVN "
                f"({svn.CONFIG}), so the restart waits until `svn status` is empty."
            ),
        }


# How many removed lines one refusal shows per definition, and how many definitions it lists.
SHOWN_LINES = 8
SHOWN_DEFINITIONS = 15


def unexplained_changes(project: Path, chat: str | None) -> tuple[str, str] | None:
    """The refusal for a commit whose removed or changed definitions the plan does not account for, or None.

    Each one must have been searched this turn in the drawing, FLOW.md and CHANGELOG.md — so the AI finds the
    feature and the reader's words it served — and have a `Gone:` line; a `Gone:` line written after `approve` is a
    changed plan, so the reader's `approve` again. The reader: "ask user about it. and let user make decision".
    """
    changed = svn.changed_definitions(project)
    if not changed:
        return None
    drawing = next((hookkit.doc(project, name) for name in hookkit.DRAWINGS
                    if hookkit.doc(project, name).is_file()), None)
    documents = [path for path in (drawing, hookkit.doc(project, "FLOW.md"), hookkit.doc(project, "CHANGELOG.md"))
                 if path is not None and path.is_file()]
    entries = hookkit.journal_entries(chat)
    gone = " ".join(hookkit.state_fields(project, "gone"))
    unsearched: list[str] = []
    unexplained: list[svn.Changed] = []
    for item in changed:
        if entries is not None and not all(hookkit.heading_reached(path, 0, item.name, entries) for path in documents):
            unsearched.append(item.name)
        if not re.search(rf"(?<![\w$/.-]){re.escape(item.name)}(?![\w$])", gone):
            unexplained.append(item)
    if unsearched or unexplained:
        shown: list[str] = []
        for item in (unexplained or changed)[:SHOWN_DEFINITIONS]:
            shown.append(f"  `{item.name}` in {item.file} — {'removed' if item.removed else 'changed'}:")
            shown += [f"    - {line.strip()[:160]}" for line in item.lines[:SHOWN_LINES] if line.strip()]
        listed = "\n".join(shown)
        searched = ", ".join(document.name for document in documents)
        missing = []
        if unsearched:
            missing.append(f"search {searched} this turn for " + ", ".join(f"`{name}`" for name in unsearched))
        if unexplained:
            missing.append("add a `Gone:` line for " + ", ".join(f"`{item.name}`" for item in unexplained))
        return (
            f"{project.name}'s commit waits: it removes or changes code the plan does not account for. The AI must "
            "say what each piece did and whether it still works, then ask you.",
            f"Commit refused — {'; '.join(missing)}. The code this commit removes or changes:\n{listed}\nRead each. "
            f"Search {searched} for its name to find the feature it served and the reader's words (`Reader said`) "
            "behind it. Then write `Gone: <name> — <the feature it served, in plain words> — <lost / changed / "
            "still works, and why>`, one per name. Show the reader those lines; a feature lost or a behaviour that "
            "drifted is a question for them. A `Gone:` line changes the plan, so they type `approve` before the "
            "commit runs.",
        )
    kept = hookkit.approved_plan(project)
    try:
        current = hookkit.plan_fingerprint(hookkit.state_path(project).read_text(errors="replace"))
    except OSError:
        return None
    if kept is None or current == kept:
        return None
    if hookkit.reader_said_approved(chat):
        hookkit.spend_approval(project, current, chat)
        return None
    return (
        f"{project.name}'s commit waits for your `approve`: the plan changed after you approved it — its `Gone:` "
        "lines say what this commit removes or changes.",
        "Commit refused: the plan is not the one the reader approved — the `Gone:` lines, or another plan line, "
        "came after `approve`. Show the reader each `Gone:` line in plain words, ask about any feature lost, and "
        "wait for `approve`; then run the commit again.",
    )


def newer_kit_note() -> str:
    """One sentence for the release question when GitHub has a newer kit than this copy, else "".

    GitHub's raw file can lag a few minutes after a kit release; it then reads older or equal, and no note is
    the right answer.
    """
    try:
        local = (HOOKS / "VERSION").read_text().strip()
        with urllib.request.urlopen(KIT_VERSION_URL, timeout=KIT_FETCH_TIMEOUT) as response:
            remote = response.read(64).decode("ascii", "replace").strip()
    except Exception:  # a reminder never stops a release, whatever the network does
        return ""
    mine, theirs = KIT_STAMP.match(local), KIT_STAMP.match(remote)
    if mine is None or theirs is None:
        return ""
    if (theirs.group(1), int(theirs.group(2))) <= (mine.group(1), int(mine.group(2))):
        return ""
    return f"Kit {local}; GitHub has {remote} — type `update projecthook` after this release. "


def restart_segments(command: str) -> list[str]:
    """The commands in `command` that say restart, start or reload; in a heredoc body, only those that also
    name `systemctl` or `service`."""
    bodies = [match.group("body") for match in HEREDOC.finditer(command)]
    outside = HEREDOC.sub(lambda match: match.group("rest") + "\n", command)
    segments = [part for part in COMMAND_SEPARATOR.split(outside) if RESTART_VERB.search(part)]
    for body in bodies:
        for part in COMMAND_SEPARATOR.split(body):
            if RESTART_VERB.search(part) and SERVICE_MANAGER.search(part):
                segments.append(part)
    return segments


def named_project(segments: list[str]) -> Path | None:
    """The first governed project named by a word in a restart segment, or None."""
    for segment in segments:
        for word in WORD.findall(segment):
            project = hookkit.project_of_unit(word)
            if hookkit.governed(project):
                return project
    return None


# The options of `svn commit` that take a value, so the value is not read as a path.
SVN_VALUE_OPTIONS = {"-m", "--message", "-F", "--file", "--depth", "--changelist", "--cl", "--username",
                     "--password", "--config-dir", "--config-option", "--with-revprop", "--encoding"}
# A command that runs Python, a line of it that loads the kit's `svn` module, and the absolute paths it names.
PYTHON_RUN = re.compile(r"\bpython[\d.]*\b")
KIT_SVN_IMPORT = re.compile(r"\bimport\s+svn\b|\bfrom\s+svn\s+import\b")
ABSOLUTE_PATH = re.compile(r"(?<![\w.])/[\w.@+-]+(?:/[\w.@+-]+)*")


def plain_commit_project(command: str, payload: dict) -> Path | None:
    """The governed project, with a repository, that a plain `svn commit` (or `svn ci`) in `command` commits — or
    that a Python program in `command` reaches by loading the kit's `svn` module — or None.

    **The SVN program run directly skips every check `svn.py commit` meets.** Measured in organization on
    2026-12-11 16:56: Qwen ran `svn commit` with 144 files scheduled, and no gate wrote a line. Each part of the
    command (split at `;`, `&&`, `||`, `&`, `|`, line breaks) is read as words, so a quoted message stays one word:
    `svn.py commit -m "after svn commit"` is not one. A `cd` moves the folder the next part starts in; the project is
    the one owning the first path argument, else that folder.

    **So does a program that borrows the kit's login.** Measured in organization on 2026-12-13: Qwen read `svn.py`,
    then committed r262–r264 from a `python3 - <<'PY'` program calling `svn.run(…, ["svn", "commit", …])`. A part
    that loads the module (`import svn`, `from svn import`) in a command that runs Python, and names no `svn.py`, is
    such a program; its project is the folder's, else the first one a path in the command names.
    """
    cwd = payload.get("cwd")
    folder = Path(cwd) if isinstance(cwd, str) and cwd else hookkit.ROOT
    runs_python = PYTHON_RUN.search(command) is not None
    for part in COMMAND_SEPARATOR.split(command):
        for piece in part.split("|"):
            try:
                words = shlex.split(piece)
            except ValueError:
                words = piece.split()
            if not words:
                continue
            if words[0] == "cd" and len(words) > 1:
                folder = folder / Path(words[1]).expanduser()
                continue
            if runs_python and KIT_SVN_IMPORT.search(piece) and not any(Path(word).name == "svn.py" for word in words):
                for place in [folder, *(Path(found) for found in ABSOLUTE_PATH.findall(command))]:
                    project = hookkit.owning_project(place if place.is_dir() else place.parent)
                    if project is not None and hookkit.governed(project) and svn.configured(project):
                        return project
                continue
            if Path(words[0]).name != "svn" or len(words) < 2 or words[1] not in ("commit", "ci"):
                continue
            paths: list[str] = []
            skip_next = False
            for word in words[2:]:
                if skip_next:
                    skip_next = False
                elif word in SVN_VALUE_OPTIONS:
                    skip_next = True
                elif not word.startswith("-"):
                    paths.append(word)
            try:
                target = (folder / paths[0] if paths else folder).resolve()
            except (OSError, ValueError):
                continue
            project = hookkit.owning_project(target if target.is_dir() else target.parent)
            if project is not None and hookkit.governed(project) and svn.configured(project):
                return project
    return None


def committed_project(command: str, payload: dict) -> Path | None:
    """The governed project an `svn.py commit` in `command` commits, or None.

    The folder after `commit` when one is given, else the project that `svn.py` copy belongs to — as `svn.py`
    itself decides. A relative path starts at the command's last `cd`, else the payload's cwd.
    """
    found = SVN_COMMIT.search(command)
    if found is None:
        return None
    cwd = payload.get("cwd")
    start = Path(cwd) if isinstance(cwd, str) and cwd else hookkit.ROOT
    moves = hookkit.CHANGE_DIR.findall(command[:found.start()])
    base = start / moves[-1] if moves else start
    try:
        words = shlex.split(found.group("rest"))
    except ValueError:
        words = found.group("rest").split()
    folders: list[str] = []
    skip_next = False
    for word in words:
        if skip_next:
            skip_next = False
        elif word in ("-m", "-r"):
            skip_next = True
        elif not word.startswith("-"):
            folders.append(word)
    script = Path(found.group("script")).expanduser()
    try:
        if folders:
            project = (base / folders[0]).resolve()
        else:
            project = (script if script.is_absolute() else base / script).resolve().parents[2]
    except (OSError, ValueError, IndexError):
        return None
    return project if hookkit.governed(project) else None


def has_service(project: Path) -> bool:
    """Whether a systemd unit on this computer belongs to `project`. None can on a computer without systemd."""
    for folder in hookkit.UNIT_DIRS:
        try:
            unit_files = sorted(folder.glob("*.service"))
        except OSError:
            continue
        if any(hookkit.unit_owner(unit_file) == project for unit_file in unit_files):
            return True
    return False


def unit_state(unit: str) -> dict[str, str]:
    """systemd's `LoadState`, `ActiveState`, `MainPID`, `NRestarts`, `User` and `Group` for `unit`; empty when
    systemctl cannot answer."""
    try:
        done = subprocess.run(
            ["systemctl", "show", unit, "-p", "LoadState", "-p", "ActiveState", "-p", "MainPID", "-p", "NRestarts",
             "-p", "User", "-p", "Group"],
            capture_output=True, text=True, timeout=3,
        )
    except (OSError, subprocess.SubprocessError):
        return {}
    if done.returncode != 0:
        return {}
    return dict(line.split("=", 1) for line in done.stdout.splitlines() if "=" in line)


def unit_down(project: Path, segments: list[str]) -> str:
    """Why a unit of `project` named in the restart is not running `UNIT_SETTLE_SECONDS` after it, or "".

    **A restart that ran is not an app that runs.** Measured in organization release 288: the restart returned,
    the release was recorded at 04:07:31, and from 04:07:40 the app crashed on start 54 times (`PermissionError`
    on `config.yaml`). Up means still `active`, the same main process, and no restart counted in between.
    A unit systemd does not know, or a computer without systemctl, is not judged: recorded as before, and logged.
    """
    units = [word for segment in segments for word in WORD.findall(segment) if hookkit.project_of_unit(word) == project]
    before = {unit: unit_state(unit) for unit in dict.fromkeys(units)}
    judged = {unit: state for unit, state in before.items() if state.get("LoadState") == "loaded"}
    if not judged:
        hookkit.record("not checked", f"{project.name}: no unit systemd knows in the restart, so whether it came up was not asked")
        return ""
    time.sleep(UNIT_SETTLE_SECONDS)
    for unit, first in judged.items():
        last = unit_state(unit)
        if last.get("ActiveState") != "active":
            return f"{unit} is {last.get('ActiveState') or 'unknown'}"
        if last.get("MainPID") != first.get("MainPID") or last.get("NRestarts") != first.get("NRestarts"):
            return f"{unit} restarted by itself within {UNIT_SETTLE_SECONDS} seconds (restarts {first.get('NRestarts')} → {last.get('NRestarts')})"
    return ""


def unreadable_by_unit(project: Path, segments: list[str]) -> str:
    """The first file changed since the last deploy that the account of a unit named in the restart cannot read, or "".

    **A release edit made as root can take a file away from the app.** Measured in organization release 288: the
    `release:` stamp edit left `config.yaml` `640 root:root`, the service runs as `organization`, and the app
    crashed on start 54 times. Any kind of file counts, not only code — the settings file is not code. A unit with
    no `User=` runs as root and is not judged; nor is a project with no recorded deploy.
    """
    when = last_deploy(project)
    if when is None:
        return ""
    skipped = hookkit.CODE_SCAN_SKIP | {".svn"}
    units = [word for segment in segments for word in WORD.findall(segment) if hookkit.project_of_unit(word) == project]
    for unit in dict.fromkeys(units):
        state = unit_state(unit)
        user = state.get("User", "")
        if state.get("LoadState") != "loaded" or user in ("", "root"):
            continue
        try:
            account = pwd.getpwnam(user)
            gid = grp.getgrnam(state["Group"]).gr_gid if state.get("Group") else account.pw_gid
        except KeyError:
            continue
        groups = set(os.getgrouplist(user, gid))
        for path in project.rglob("*"):
            if any(part in skipped for part in path.relative_to(project).parts):
                continue
            try:
                info = path.stat()
            except OSError:
                continue
            if not stat.S_ISREG(info.st_mode) or info.st_mtime <= when:
                continue
            if info.st_uid == account.pw_uid:
                readable = info.st_mode & stat.S_IRUSR
            elif info.st_gid in groups:
                readable = info.st_mode & stat.S_IRGRP
            else:
                readable = info.st_mode & stat.S_IROTH
            if not readable:
                try:
                    owner = f"{pwd.getpwuid(info.st_uid).pw_name}:{grp.getgrgid(info.st_gid).gr_name}"
                except KeyError:
                    owner = f"{info.st_uid}:{info.st_gid}"
                where = path.relative_to(project)
                return f"`{where}` is {owner} {stat.S_IMODE(info.st_mode):o} and {unit} runs as {user}, which cannot read it"
    return ""


def commit_release(project: Path, payload: dict) -> int:
    """The release of a project with no service: its `svn.py commit` is checked and recorded like a restart.

    The reader: "other computer project which installed your hook doesnt do release", then "once approve need
    release svn". A project served straight from its files (a Mac under MAMP, a static site) never restarts
    anything, so before this its releases were never checked or written down.
    """
    if payload.get("hook_event_name") == "afterShellExecution":
        # **Recorded only when this commit carried code that the last release did not.** A failed commit leaves files
        # uncommitted; "nothing to commit" leaves the previous release as the newest revision, already recorded.
        when = last_deploy(project)
        if not svn.committed_code(project) or (when is not None and not code_changed_since_deploy(project)):
            return hookkit.allow()
        result = verdict(project)
        if result["permission"] != "allow":
            hookkit.record("not recorded", f"{project.name}: {result['user_message']}")
            return hookkit.allow()
        record_release(project, hookkit.conversation(payload))
        return hookkit.allow()
    result = verdict(project, committing=True)
    if result["permission"] != "allow":
        return hookkit.deny(
            result["user_message"],
            result["agent_message"] + f" {project.name} has no service on this computer, so this commit is its "
            "release and needs the same paperwork a restart does.",
        )
    stamp = read_config_release(project)
    release = f" as release {stamp}" if stamp else ""
    unproven = unproven_cases(project)
    return hookkit.ask(
        f"{newer_kit_note()}{UNPROVEN.format('; '.join(unproven)) if unproven else ''}"
        f"Commit {project.name}{release}? It has no service here, so this commit is the release. "
        "Its paperwork is in place: approval, restatement, test and log line were checked, and the stamps, "
        "release page and changelog wherever the project keeps them.",
        "The release checks passed; the commit is now the reader's decision. It is recorded only if they allow it "
        "and nothing is left uncommitted.",
    )


def record_release(project: Path, chat: str | None) -> None:
    """Write down a release that went out: the stamp, the SVN revision, the document hashes, and a fresh task.
    A newer kit on GitHub is journaled for `chat`, the chat that ran the release."""
    stamp = read_config_release(project)
    revision = svn.revision(project)
    unproven = unproven_cases(project)
    record_deploy(project, stamp, datetime.now().strftime("%Y-%m-%d %H:%M"), revision)
    # The document hashes describe the project as it is *at this release*, which is what the next
    # deploy compares against. Written here and nowhere else, so they cannot be set by hand.
    record_documents(project)
    reset_for_next_task(project)
    committed = f" svn r{revision}" if revision else ""
    shipped_untested = f"; unproven: {'; '.join(unproven)}" if unproven else ""
    hookkit.record("released", f"{project.name} {stamp or '(no stamp)'}{committed} recorded; the task in "
                               f"{hookkit.STATE_FILE} is reset{shipped_untested}")
    # **The agent learns of a newer kit from the reply check, not from this hook's answer.** Measured in
    # organization release 226: an allowed restart shows the agent only the command's output, so `.92`'s
    # request in `agent_message` never arrived. `nudge-reply.py` reads this line.
    note = newer_kit_note()
    if note:
        hookkit.journal_line(chat, "KitNote", note)


# **Every Qwen mode shows the release question to a person.** `.140` refused a restart outside `default` mode,
# reading two restarts recorded 9 and 16 s after the question as answered by Qwen itself. Qwen's own record says
# `accept` for both (2026-12-09 13:47:50 and 17:34:32 UTC) — a person's choice in the dialog; Qwen's own approval
# is `auto_accept` — and Qwen 0.29.7 runs no call unasked while a hook says `ask`, in `yolo` and `auto` too.


def main() -> int:
    payload = hookkit.read_payload()

    # **Refuse a payload it cannot judge.** Measured: an empty payload returned `allow`, so one changed
    # shape would switch the deploy gate off silently. Both shell events always carry the command.
    refusal = hookkit.missing_payload(payload, "command")
    if refusal is not None:
        return refusal

    command = str(payload.get("command"))
    if not SVN_MISSING:
        after = payload.get("hook_event_name") == "afterShellExecution"
        plain = None if after else plain_commit_project(command, payload)
        if plain is not None:
            return hookkit.deny(
                f"{plain.name}'s code is committed through the kit, so its checks run first.",
                f"Command refused: a plain `svn commit` in {plain.name}, or a program that loads the kit's `svn` "
                "module, skips the release checks, the check of the code it removes (`Gone:`) and the secret check. "
                "Commit with `python3 .cursor/hooks/svn.py commit -m \"<the release>\"` from the project's folder, "
                "and use `svn.py <command>` for everything else.",
            )
        committed = committed_project(command, payload)
        pending = bool(committed is not None and not after and svn.pending_code(committed))
        # **Every commit of code, service or not, accounts for what it removes.**
        if pending:
            refusal = unexplained_changes(committed, hookkit.conversation(payload))
            if refusal is not None:
                return hookkit.deny(*refusal)
        # Before the commit, it is a release when it carries code; after it, `commit_release` asks the revision.
        if committed is not None and not has_service(committed) and (after or pending):
            return commit_release(committed, payload)
        # **Code reaches the repository with its paperwork, service or not.** Measured in organization on
        # 2026-12-13: the app's fixes (r263–r265) never meet a restart, so they shipped with no document.
        # The restart stays the release there: it is asked and recorded, not this commit.
        if pending:
            result = verdict(committed, committing=True)
            if result["permission"] != "allow":
                return hookkit.deny(
                    result["user_message"],
                    result["agent_message"] + f" This commit carries code, so it needs the same paperwork a "
                    f"release does, even though {committed.name}'s restart is its release.",
                )
    segments = restart_segments(command)
    if not segments:
        return hookkit.allow()
    if SVN_MISSING:
        return hookkit.deny(
            f"`.cursor/hooks/svn.py` is missing, so the release gate cannot check SVN. Put the kit back:  "
            f"{hookkit.REINSTALL.format(project=hookkit.ROOT)}",
            "Restart refused: a kit file is missing — usually a `git checkout` of a branch that does not track "
            "`.cursor/hooks/`. Give the reader the reinstall command above; do not recreate the file by hand.",
        )
    project = named_project(segments)

    if payload.get("hook_event_name") == "afterShellExecution":
        # The command ran, so the reader allowed it. The checks run again so that nothing they refused
        # can be written down as released.
        if project is None:
            return hookkit.allow()
        result = verdict(project)
        if result["permission"] != "allow":
            hookkit.record("not recorded", f"{project.name}: {result['user_message']}")
            return hookkit.allow()
        down = unit_down(project, segments)
        if down:
            hookkit.record("not recorded", f"{project.name}: the restart ran but {down}")
            hookkit.journal_line(hookkit.conversation(payload), "ReleaseHeld", f"{project.name}: {down}")
            return hookkit.allow()
        record_release(project, hookkit.conversation(payload))
        return hookkit.allow()

    if project is None:
        folders = [hookkit.ROOT, *(child for child in hookkit.ROOT.iterdir() if child.is_dir())]
        if not any(hookkit.governed(folder) for folder in folders):
            return hookkit.allow()
        # **A unit built at runtime names no project, so its paperwork could never be checked.**
        # Measured allowed before: `$(echo systemctl) restart x` and `S=systemctl; $S restart x`.
        if any("$" in segment or "`" in segment for segment in segments):
            return hookkit.deny(
                "A restart whose unit is built at runtime cannot be matched to a project, so its release "
                "record cannot be checked. Name the unit directly.",
                "Command refused: write the unit out, e.g. `systemctl restart <unit>`, so the release gate "
                "can check that project's paperwork.",
            )
        return hookkit.ask(
            "This restarts something no enrolled project owns, so there is no release record to check. "
            "Allow it?",
            "Restart put to the reader: it names no enrolled project.",
        )

    result = verdict(project)
    if result["permission"] != "allow":
        return hookkit.deny(
            result["user_message"],
            result["agent_message"] + " This gate reads words, not intent: a command that only mentions "
            "restarting this project (a search, a note) is judged the same — use the Grep or Write tool.",
        )
    unreadable = unreadable_by_unit(project, segments)
    if unreadable:
        return hookkit.deny(
            f"{project.name}'s restart waits: {unreadable}, so the app would not start. Give the file back to "
            "that account (`chown`), then restart.",
            f"Restart refused: {unreadable}. An edit made as root replaced the file's owner. Set the owner back "
            "to the one the app needs (`chown <user>:<group> <file>`, keeping its mode), then run the restart again.",
        )
    stamp = read_config_release(project)
    release = f" as release {stamp}" if stamp else ""
    committed = " Everything on disk is committed to SVN." if svn.configured(project) else ""
    unproven = unproven_cases(project)
    # **The kit note goes first.** Measured in organization: as the last sentence of this question it was
    # allowed in 8 seconds and never read.
    return hookkit.ask(
        f"{newer_kit_note()}{UNPROVEN.format('; '.join(unproven)) if unproven else ''}"
        f"Restart {project.name}{release}? Its paperwork is in place: approval, restatement, test "
        f"and log line were checked, and the stamps, release page and changelog wherever the project keeps them.{committed}",
        "The release checks passed; the restart is now the reader's decision. It is recorded only if they "
        "allow it and it runs.",
    )


if __name__ == "__main__":
    sys.exit(main())
