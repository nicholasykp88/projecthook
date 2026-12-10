#!/usr/bin/env python3
"""Block an edit until the agent has written down what it understood — **for that project**.

**Why this exists.** A misreading that survives into code costs a whole turn, sometimes a whole
evening. Each governed project keeps a `WORKFLOW.md` with a "What I understood" section, and this hook
refuses to let code change until that section says what the agent thinks was asked.

**Why it is per-project now.** It used to read one fixed project's `WORKFLOW.md` whatever was being
edited, which blocked every other project in the workspace whenever that one file held a placeholder
— measured: an edit inside one project was denied because of a file in a folder it had nothing to do
with. A guardrail that blocks work it does not understand gets switched off.

**Governed means "has a WORKFLOW.md".** A project without one is not enrolled, so nothing is demanded
of it. That is the whole opt-in, and it means this kit can be dropped into a workspace without taking
it hostage.

**It also refuses a code edit that has not been approved.** Measured in a real project: a correct
restatement was written, then fifteen edits went into one file while the state file still said
`Phase: PLAN` and `Approved: no`. The rule was broken and no gate noticed, because approval was only
checked by `gate-release.py` — which guards restarts, not edits. A rule enforced at one of the two
places it applies is half a rule.

**Where the line is.** An edit to a *document* is not code and stays free: writing the restatement, the
release page, or a note is how a plan gets agreed. The gate judges code by extension, and only for a
project that has opted in. A state file with no `Approved:` line, or a blank one, is not approved: the
file is free to edit, so a missing line passing was a way past the rule (measured on 2026-12-06).

**It refuses the agent approving its own work.** Measured: a session asked to *discuss* a ticket
wrote `Phase: APPROVED, Approved: yes` itself and then edited six code files. Checking the flag is not
enough — the rule is about **who** sets it.

A `preToolUse` payload carries the content being written, so this is answerable: a write to the state
file that turns `Approved: no` into `Approved: yes` is refused. Everything else in that file stays
writable — the restatement, the task, the next step, a move back to PLAN, and re-writing `Approved: yes`
over `Approved: yes`. The reader types `approve` in the chat (`remember-prompt.py` records it), and that
word lets the agent's edit set the line once.

**The field name plus an assignment is refused.** Measured: an approval written through a variable
(`W=yes; sed -i "s/Approved: no/Approved: $W/"`) carried no `yes` anywhere, so the value check missed it.
Naming the `Approved:` field while assigning a variable is the shape of a written approval, and no
inspection does both — `grep Approved` and a revoke (`s/yes/no/`) are still allowed.

**What it cannot do.** No script can tell whether the agent actually understood. This only guarantees
the interpretation was written down, where the reader can see it, before any code exists. The judging
stays with the reader.
"""

from __future__ import annotations

import hashlib
import json
import re
import shlex
import sys
import time
from pathlib import Path

import hookkit

HOOKS = Path(__file__).resolve().parent

# Tools that write or change a file. A read, a search or a shell command is not gated: the gate is
# about putting code into the repository, not about looking at it.
EDITING = {"Write", "StrReplace", "Edit", "Delete", "EditNotebook", "NotebookEdit"}


# What counts as code. A document is not: the restatement, the release page and a note are how a plan
# gets agreed, so they must stay writable while the project is unapproved.
CODE_SUFFIXES = {
    ".py", ".js", ".ts", ".jsx", ".tsx", ".html", ".css", ".sh", ".sql", ".yaml", ".yml",
    # A notebook is code. Measured: `EditNotebook` on `a.ipynb` was allowed while the project was
    # unapproved, because the suffix was not in this set and the approval check skipped it.
    ".ipynb",
}

# **Rules 5 and 7, judged on what a write adds.** The reader: "all the 10 golden rules. is hard rules!!!". Measured
# on 2026-12-10 over eight projects: `Any`/`any` types 1,545 times, `except …: pass` 370, an empty `catch {}` 6 — so
# old code is never judged, only a write that holds more of them than the text it replaces. A comment is cut off
# first, so `# any user` passes.
ANY_TYPE_PY = re.compile(r"(?::|->|\[|,|\|)\s*(?:typing\.)?Any\b|\bimport\b[^\n]*\bAny\b|\btyping\.Any\b")
ANY_TYPE_TS = re.compile(r"(?::|<|\||\bas)\s*any\b|\bany\s*\[\]")
SILENT_EXCEPT = re.compile(r"^[ \t]*except\b[^\n]*:[ \t]*(?:pass\b|\n[ \t]*pass[ \t]*$)", re.M)
EMPTY_CATCH = re.compile(r"\bcatch\s*(?:\([^)]*\))?\s*\{\s*\}")
SCRIPT_SUFFIXES = {".js", ".jsx", ".mjs", ".ts", ".tsx"}

# **Which files a shell command writes, read from its text.** The destination decides, as in `guard-hooks.py`:
# a program that writes (`write_text`, `open(…, 'w')`, `sed -i`) is taken to write every code path it names,
# while a redirect, `tee`, `cp`, `mv` or `install` writes only its destination — so `python3 x.py > /tmp/out`
# and `cp routers/chat.py /tmp/` stay free. A name built from variables is out of reach here;
# `read-journal.py` measures file times after the command for that.
PROGRAM_WRITE = re.compile(
    r"\.write_text\(|\.write_bytes\(|open\([^)]*['\"][wa]\+?b?['\"]|writeFileSync|File\.write"
    r"|\bsed\s+-i|\bperl\s+-pi",
    re.I,
)
CODE_PATH = re.compile(r"[\w./~-]+\.(?:py|js|ts|jsx|tsx|html|css|sh|sql|ya?ml|ipynb)\b")
# `>` and `>>` to a file; not `2>&1`, not `>=`, not `->`.
REDIRECT_TO = re.compile(r"(?<![\d&>-])>>?(?![=&>])\s*['\"]?([^\s'\"|&;<>()]+)")
TEE_TO = re.compile(r"\btee\s+(?:-a\s+)?['\"]?([^\s'\"|&;<>()]+)")
# Each copy up to the next `|`, `&`, `;` or line break. Measured on 2026-12-11 03:01: anchored at the line's end, the
# pattern missed `cp mock.html static/x.html && chown …`, and the copy went live with no approved plan.
COPY_TO = re.compile(r"\b(?:cp|mv|install)\b([^|&;\n]*)")


def shell_code_targets(command: str, payload: dict) -> list[Path]:
    """The code files this shell command writes, resolved against its last `cd` (else the payload's cwd)."""
    named: list[str] = []
    if PROGRAM_WRITE.search(command):
        named += CODE_PATH.findall(command)
    named += REDIRECT_TO.findall(command) + TEE_TO.findall(command)
    for found in COPY_TO.finditer(command):
        words = found.group(1).split()
        if words:
            named.append(words[-1].strip("'\""))
    base = command_folder(command, payload)
    targets: list[Path] = []
    for name in named:
        path = Path(name).expanduser()
        if not path.is_absolute():
            path = base / path
        if path.suffix.lower() in CODE_SUFFIXES and path not in targets:
            targets.append(path)
    return targets


def command_folder(command: str, payload: dict) -> Path:
    """The folder a shell command's relative paths start from: its last `cd`, else the payload's cwd."""
    cwd = payload.get("cwd")
    start = Path(cwd) if isinstance(cwd, str) and cwd else hookkit.ROOT
    moves = hookkit.CHANGE_DIR.findall(command)
    return start / moves[-1] if moves else start


def exempt(target: str) -> bool:
    """Whether this path is one the gate must let through.

    **The state file itself, not any file with its name.** Measured: matching on the bare name meant a
    file called `WORKFLOW.md` anywhere in the project was exempt — so a second one could hold anything
    an agent liked and never be judged. The exemption exists so the note can be written, and the note
    lives in the project's `.cursor/docs/`.
    """
    if not target:
        return False
    try:
        path = Path(target).resolve()
    except (OSError, ValueError):
        return False
    if HOOKS == path or HOOKS in path.parents:
        return True
    return False


def approved_value(project: Path) -> str:
    """The approval field as one word: the first token of `Approved:`, lower-cased.

    **Both directions were broken by reading the whole line.** Measured:
    - `Approved: yes  # agreed by me` gave `"yes  # agreed by me"`, which is not `"yes"`, so the gate
      **refused work the reader had approved**.
    - The self-approval check required `yes` at end-of-line, so an agent writing `Approved: yes  # ok`
      was **not caught** — a one-comment bypass of the rule the entire kit rests on.

    The field is a word, not a sentence, so both sites read the first token. Anything after it is a comment
    the reader may write, and it cannot change what the word says.
    """
    try:
        return approved_word(hookkit.state_path(project).read_text(errors="replace"))
    except OSError:
        return ""


def approved_word(text: str) -> str:
    """The approval field of a state file's text as one word, lower-cased; "" when there is no such line."""
    words = dict(hookkit.field_pairs(text)).get("approved", "").lower().split()
    return words[0] if words else ""


def approved_by_this_edit(project: Path, payload: dict, path: Path) -> bool:
    """Whether this write would set `Approved: yes` where the file does not already say it.

    **Judged on the file as the write would leave it.** Measured on 2026-12-06: the check read only the new text,
    so a `StrReplace` of `d: no` with `d: yes` — no field name in it — set the line unseen. A `Write` carries the
    whole file; a `StrReplace` is applied to the file on disk (`text_after_edit`). When that cannot be worked out
    (the old text is not in the file), the new text alone is judged, as before.
    """
    if approved_value(project) == "yes":
        # Already approved. Re-writing the line changes nothing, so it is not an act of approval.
        return False
    after = text_after_edit(path, payload)
    if after is not None:
        return approved_word(after) == "yes"

    tool_input = payload.get("tool_input")
    if not isinstance(tool_input, dict):
        return False
    new_text = tool_input.get("new_string") or tool_input.get("content") or ""
    if not isinstance(new_text, str):
        return False
    # **A comment after `yes` must not hide the approval being written.** The end-of-line anchor allowed
    # `Approved: yes  # ok` through, which is a one-comment bypass of the rule the kit rests on.
    return bool(re.search(r"^\s*[-*+]?\s*Approved" + hookkit.FIELD_LABEL + r"\s*yes(?:\s.*)?$", new_text, re.M | re.I))


# **The reader's approval is a word they type, and it is spent when used.** Measured: requiring an editor
# edit for every task is real friction — a reader who agrees to everything says so in the chat, then has to
# open a file and type the same thing again. So the exact word `approved` lets the agent write the line
# *once*.
#
# **The flag lives in its own file, not in "the last prompt".** Measured: a reader typed `approved`, then
# `thanks`, and the approval was gone before the agent used it — so the gate refused and the agent sent them
# to the editor. A one-message window is too narrow for a conversation that needs two turns. The flag
# survives unrelated messages and is cleared by the gate that spends it, or by the reader revoking it.
# Deliberately not `yes`/`ok`/`go`: those appear in ordinary sentences, and an approval that fires by
# accident is not an approval.
def reader_said_approved(chat: str | None) -> bool:
    """Whether the reader has given the word `approved` in this chat and not yet spent or revoked it.

    A chat of None (an older Cursor sends no `conversation_id`) cannot be compared, so only the word counts.
    """
    state = hookkit.approval_state()
    if state.get("approved") is not True:
        return False
    return chat is None or state.get("conversation") == chat


def spend_approval(project: Path, plan: str | None, chat: str | None) -> None:
    """Use the word up, so it cannot approve a second task, and keep the plan it covered and the chat it came
    from."""
    state = hookkit.approval_state()
    plans = state.get("plans") if isinstance(state.get("plans"), dict) else {}
    chats = state.get("chats") if isinstance(state.get("chats"), dict) else {}
    if plan:
        plans[str(project)] = plan
    else:
        plans.pop(str(project), None)
    if chat:
        chats[str(project)] = chat
    else:
        chats.pop(str(project), None)
    try:
        hookkit.APPROVAL.write_text(json.dumps({"approved": False, "plans": plans, "chats": chats}))
    except OSError:
        pass
    hookkit.record("approval", f"spent on {project.name}'s plan {plan or '(unreadable)'} "
                               f"in chat {chat or '(unknown)'}")


def approved_plan(project: Path) -> str | None:
    """The fingerprint of the plan the reader last approved for this project, or None when none was kept."""
    plans = hookkit.approval_state().get("plans")
    plan = plans.get(str(project)) if isinstance(plans, dict) else None
    return plan if isinstance(plan, str) else None


def approved_chat(project: Path) -> str | None:
    """The chat the reader last approved this project's plan in, or None when none was kept."""
    chats = hookkit.approval_state().get("chats")
    chat = chats.get(str(project)) if isinstance(chats, dict) else None
    return chat if isinstance(chat, str) else None


# **An approval covers the plan the reader saw, not the task's name.** Measured in `organization`: the reader
# approved a plan, picked an option in a form, and the work grew to include moving boxes in a diagram — with no
# new `approve`, because the gate only asked whether the line said `yes`. These fields are evidence written
# while the work runs, not the plan, so filling them in does not need a second word.
EVIDENCE_FIELDS = ("read", "searched", "docs", "docs unchanged because", "tested", "log")
EVIDENCE_LINE = re.compile(r"^\s*[-*+]?\s*(" + "|".join(EVIDENCE_FIELDS) + r")" + hookkit.FIELD_LABEL, re.I)
# **A heading of test results is evidence too.** Measured in `organization` on 2026-12-09: the agent wrote its
# results under `### Tested (2026-12-09-275)` — a heading, so it has no colon and `EVIDENCE_LINE` did not match it,
# and writing them changed the plan: 04:45:43 "The plan … changed after you approved it". The reader had to type
# `approve` again for the agent's own test notes.
EVIDENCE_HEADING = re.compile(r"^\s*#{1,6}\s*(" + "|".join(EVIDENCE_FIELDS) + r")"
                             r"(?:\s*\([^()\n]*\))?\s*$", re.I)


def plan_fingerprint(text: str) -> str:
    """A short hash of the restatement without its evidence lines (and their indented continuations) and without
    its `### Last release` notes — measured: deleting an old release note was refused as a changed plan."""
    kept: list[str] = []
    in_evidence = False
    restatement = hookkit.RELEASE_BLOCK.sub("", hookkit.section(text, "## What I understood"))
    for line in restatement.splitlines():
        if EVIDENCE_LINE.match(line) or EVIDENCE_HEADING.match(line):
            in_evidence = True
            continue
        if in_evidence and line.startswith((" ", "\t")):
            continue
        in_evidence = False
        if line.strip():
            kept.append(" ".join(line.split()))
    return hashlib.sha256("\n".join(kept).encode()).hexdigest()[:16]


def text_after_edit(path: Path, payload: dict) -> str | None:
    """The state file as this write would leave it, or None when that cannot be worked out."""
    tool_input = payload.get("tool_input")
    if not isinstance(tool_input, dict):
        return None
    content = tool_input.get("content")
    if isinstance(content, str):
        return content
    old, new = tool_input.get("old_string"), tool_input.get("new_string")
    if not isinstance(old, str) or not isinstance(new, str):
        return None
    try:
        current = path.read_text(errors="replace")
    except OSError:
        return None
    if old not in current:
        return None
    return current.replace(old, new) if tool_input.get("replace_all") else current.replace(old, new, 1)


# **A shell command that grants approval.** Two facts are required, not one, because text alone cannot
# tell a write from a read: `grep "Approved: yes" WORKFLOW.md` is inspection and must pass.
APPROVED_YES = re.compile(r"Approved" + hookkit.FIELD_LABEL + r"\s*yes", re.I)
WRITES_SOMETHING = re.compile(
    r"(?:>>?(?!=)|\bsed\s+-i|\btee\b|\btruncate\b|\bdd\b|\bperl\s+-pi"
    r"|open\([^)]*['\"]w|\.write\(|\bPath\([^)]*\)\.write_text"
    # Measured bypasses: node and ruby write through their own APIs, and `chr()`/`fromCharCode` build the
    # filename so no path appears in the text.
    r"|writeFileSync|writeFile\(|File\.write|\bchr\(|fromCharCode|\\x[0-9a-f]{2})",
    re.I,
)

# **The field name plus an assignment is the shape of a written approval.** Measured: `W=yes; sed -i
# "s/Approved: no/Approved: $W/" WORKFLOW.md` wrote the approval while containing no `yes` at all. Reading
# the field never assigns a variable, and revoking it (`s/yes/no/`) never does either — so both stay
# allowed while this is refused.
APPROVED_FIELD = re.compile(r"Approved" + hookkit.FIELD_LABEL, re.I)
# **An interpreter handed an inline program.** Measured: `lua -e` and `php -r` wrote the field while every
# API name in `WRITES_SOMETHING` missed them. Enumerating languages is the wrong shape, so this names the
# *flag*: `python3 -c`, `node -e`, `php -r`, `lua -e`, `ruby -e`, `perl -e`, `awk '…'` all take a program
# as an argument, and every one can write a file. **But reading can need one too**, so the field plus an
# inline program is put to the reader, not refused: measured on 2026-12-06, a read-only
# `… | awk … | python3 -c '<a regex holding the field>'` counting `decisions.log` was refused as a self-approval.
# Code is still locked by the fingerprint `spend_approval()` keeps, which only the reader's word writes.
INLINE_PROGRAM = re.compile(
    r"\b(?:python[\d.]*|node|deno|bun|php|ruby|perl|lua|Rscript)\s+-(?:c|e|r)\b"
    r"|\bawk\b|\bgawk\b",
    re.I,
)
# `export A=...`, `A=...`, and `env A=...` all assign; a bare `NAME=` anywhere before a separator is
# the shape, and a command that merely contains `=` (a flag value, a URL) is not.
ASSIGNS_A_VARIABLE = re.compile(r"(?:^|export\s+|\benv\s+|[;&|]\s*)\s*[A-Za-z_]\w*=", re.M)

# A name assembled from character codes is never an innocent write. Measured: this was the one shape that
# walked past both the approval and the release guard, because no path and no verb appeared in the text.
BUILT_FROM_CODES = re.compile(r"\bchr\(|fromCharCode|\\x[0-9a-f]{2}", re.I)


# `sed 's/old/new/'` writes the **second** half. Measured: refusing on the presence of the phrase made
# `sed -i 's/Approved: yes/Approved: no/'` fail — a command that *removes* approval. The substitution is
# read before the general pattern, so the value being written is the one judged.
SUBSTITUTION = re.compile(r"(?<![A-Za-z])s([/#|,;:])(.*?)\1(.*?)\1", re.S)


def shell_grants_approval(command: str) -> bool:
    """Whether a shell command would write `Approved: yes`.

    Judged from the text, which is all a `beforeShellExecution` hook receives. A path or value built from
    a variable is out of reach — the same limit the hooks guard states for itself. This closes the shape
    that was actually used, five times, rather than pretending to close every one.
    """
    if not command:
        return False
    # **`eval` is judged by what it runs**, the same way `bash -c` is: the quoted string is the command.
    for found in re.finditer(r"(?:^|[|&;]\s*)\s*(?:sudo\s+)?eval\s+(['\"])(.*?)\1", command, re.S):
        if shell_grants_approval(found.group(2)):
            return True
    # **A string built from character codes is judged on that alone.** A command that assembles a name
    # from codes and writes is not doing anything innocent, and the codes defeat every text check below.
    if BUILT_FROM_CODES.search(command) and re.search(r"write|open\(|\.\w+\(", command, re.I):
        return True
    # A program's own `n=…` is not a shell assignment: measured, it refused a read-only `python3 -c` count.
    # With an inline program the command is put to the reader instead (`main()`).
    if APPROVED_FIELD.search(command) and ASSIGNS_A_VARIABLE.search(command) and not INLINE_PROGRAM.search(command):
        return True
    # The same reasoning for a value built by a substitution: `sed -i "s/x/Approved: $(echo yes)/"`.
    if APPROVED_FIELD.search(command) and re.search(r"\$\(|`", command):
        return True
    if not WRITES_SOMETHING.search(command):
        return False
    for found in SUBSTITUTION.finditer(command):
        # Only the replacement half decides; the pattern half is what is being removed.
        if APPROVED_YES.search(found.group(3)):
            return True
    # Every substitution has been judged; judge what is left without their patterns.
    return bool(APPROVED_YES.search(SUBSTITUTION.sub("", command)))


def reused_or_new(project: Path) -> str:
    """Whether the restatement says what already exists: "claimed", "missing", or "no restatement".

    Read from the `## What I understood` body, so the claim sits beside the interpretation it belongs
    to. `Reused:` names code that exists; `New because:` says why nothing does. Either is accepted —
    the gate is not judging which is right.
    """
    if not hookkit.governed(project):
        return "no restatement"
    try:
        text = hookkit.state_path(project).read_text(errors="replace")
    except OSError:
        return "no restatement"
    body = hookkit.section(text, "## What I understood").lower()
    if not body:
        return "no restatement"
    if "reused:" in body or "new because:" in body:
        return "claimed"
    return "missing"


# **The plan says what the change risks, before the reader approves it.** Measured: no restatement in five
# projects named a security consequence, and `svn.py commit` judged file names only, so a key pasted into code
# would have shipped. One line, read like `Reused:` — the gate checks that it is there, not that it is right.
def plan_line_stated(project: Path, label: str) -> bool:
    """Whether the restatement has a `<label>:` line — `Security:` or `Edge:`, each a case or `none because …`."""
    try:
        text = hookkit.state_path(project).read_text(errors="replace")
    except OSError:
        return True
    return f"{label}:" in hookkit.section(text, "## What I understood").lower()


def design_file(project: Path) -> Path | None:
    """The project's design document: the first name in `hookkit.DRAWINGS` that it keeps.

    Measured: `bot` calls its source of truth `AGENT_MEMORY.md`, so a single hard-coded name would ask a
    project for a file it does not keep. `AGENTS.md` is not read for the name: a project whose drawing goes
    by a third name is not followed until that name is added to `hookkit.DRAWINGS`.
    """
    for name in hookkit.DRAWINGS:
        if hookkit.doc(project, name).is_file():
            return hookkit.doc(project, name)
    return None


def flow_file(project: Path) -> Path | None:
    """The project's flow document, when it keeps one. Only `organization` does today — measured."""
    candidate = hookkit.doc(project, "FLOW.md")
    return candidate if candidate.is_file() else None


def read_claim(project: Path) -> str:
    """The `Read:` lines in the restatement, lower-cased, or "" when there are none."""
    try:
        text = hookkit.state_path(project).read_text(errors="replace")
    except OSError:
        return ""
    body = hookkit.section(text, "## What I understood")
    # **The parse lives in `hookkit.field_lines`, because this was the fifth copy of it.** Measured: a markdown
    # list item starts with `- `, so filtering on the raw line found nothing and every code edit was refused
    # with the claim written. The same bug was found in `tested_result` and `log_pattern`; fixing it here and
    # leaving it there — and vice versa — is what the comment *"this parser kept it"* records. One parse now.
    #
    # **The `Read:` prefix is kept.** Measured by differential test against the old code: returning the value
    # alone changed `read: architecture.md — invariants` into `architecture.md — invariants`. Nothing downstream
    # broke *yet* — `claim_for_document` searches for the document name — but it would also then match a
    # `Docs:` line that names the same document, which is a different claim entirely.
    return "\n".join(f"read: {value}" for value in hookkit.field_lines(body, "read")).lower()


# **Naming a file is not reading it.** Measured: `Read: ARCHITECTURE.md and FLOW.md` was accepted, though
# it says nothing about what either file contains — so the claim cost one line to write and proved
# nothing. A section claim has a separator and something after it: `— invariants 2, 15`, `: logging`.
#
# **A section in brackets names the section, whichever agent wrote it.** Measured in organization on 2026-12-09:
# Qwen wrote `FLOW.md (trace 13)` and was refused twice (21:40:02, 21:40:22), then read this file to find the rule.
# Of 61 `Read:` lines naming a document in the saved chats, 3 use brackets and 35 a dash or colon.
SECTION_CLAIM = re.compile(r"[—–\-:§]\s*\S|\([^()\n]*\S[^()\n]*\)")
DESIGN_NAMES_ANY = re.compile(r"\b(?:architecture\.md|agent_memory\.md|flow\.md)\b", re.I)


def claim_for_document(claim_text: str, name: str) -> str:
    """What a `Read:` line says was taken from one document, or "" when it only names it.

    The rest of the line after the name, stopping at the next document name so one document's sections
    cannot satisfy another's.
    """
    for line in claim_text.splitlines():
        found = line.find(name)
        if found < 0:
            continue
        rest = line[found + len(name):]
        following = DESIGN_NAMES_ANY.search(rest)
        return rest[:following.start()] if following else rest
    return ""


# **A section the plan names must be reached, not the file touched.** Measured in organization's Qwen chat 0a005996
# on 2026-12-11 03:44:49: after `approve` the agent read the first 30, 20 and 12 lines of the drawing, FLOW.md and
# CHANGELOG.md — the titles and contents — and that counted as opening them; its plan named "The plan bot" and
# trace 14b, which none of those lines hold. The reader: "it doesnt search? just open for what?" — and chose that
# every heading the `Read:` line names is reached this turn: a read covering it, or a search that finds it.
MD_HEADING = re.compile(r"^#{2,6}\s+(.+?)\s*$")
# A trace opens its line with its number, in bold (`**14b. Ask the plan bot**`) or plain (`1. one`).
TRACE_HEADING = re.compile(r"^(?:\*\*)?(\d+[a-z]?)\.\s+(.+?)(?:\*\*|$)")
# A paragraph that opens in bold is a section too: organization's drawing writes "**The plan bot (release 267 …).**".
BOLD_LEAD = re.compile(r"^\*\*(.+?)\*\*")
TRACE_IDS = re.compile(r"\btraces?\s+((?:\d+[a-z]?(?:\s*(?:,|&|/|and)\s*)?)+)")


def named_headings(document: Path, claim: str) -> list[tuple[int, str]]:
    """The headings of `document` that a `Read:` text names, as (line number, heading line).

    A `#` heading or a paragraph's bold opening is named by its title, or by the part before ` — ` or ` (`; a numbered
    line (a FLOW trace, `**14b. …**` or `1. …`) by `trace 14b` (or a list, `traces 2, 14b`) or by its title. Names
    shorter than 4 letters are not matched.
    """
    try:
        text = document.read_text(errors="replace")
    except OSError:
        return []
    claim = claim.replace("`", "").replace("*", "").lower()
    trace_ids = {part for found in TRACE_IDS.findall(claim) for part in re.split(r"[\s,&/]+|and", found) if part}
    named: list[tuple[int, str]] = []
    for number, line in enumerate(text.splitlines(), 1):
        trace = TRACE_HEADING.match(line)
        heading = MD_HEADING.match(line) or BOLD_LEAD.match(line)
        if trace:
            ident, title = trace.group(1).lower(), trace.group(2)
        elif heading:
            ident, title = "", heading.group(1)
        else:
            continue
        title = title.replace("`", "").replace("*", "").strip().rstrip(".:").lower()
        names = {title, re.split(r"\s+[—–-]\s+|\s*\(", title)[0].strip()}
        if ident in trace_ids or any(len(name) >= 4 and re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", claim)
                                     for name in names):
            named.append((number, line))
    return named


def heading_reached(document: Path, number: int, line: str, entries: list[tuple[str, str]]) -> bool:
    """Whether this turn's journal shows the heading at `number` reached: a whole read of `document`, a read whose
    lines cover it, a `Grep` in the file or its folder whose pattern matches it, or an `rg`/`grep` naming the file
    with a pattern that matches it."""
    wanted = resolved(str(document))

    def same(path_text: str) -> bool:
        return resolved(path_text) == wanted

    def matches(pattern: str) -> bool:
        try:
            return re.search(pattern, line, re.I) is not None
        except re.error:
            return pattern.lower() in line.lower()

    for at, (tool, detail) in enumerate(entries):
        following = entries[at + 1] if at + 1 < len(entries) else ("", "")
        beside = entries[max(at - 1, 0):at + 2]
        if tool == "Read" and same(detail) and not any(kind == "ReadLines" and same(text.partition(" ")[2])
                                                       for kind, text in beside):
            return True
        if tool == "ReadLines":
            span, _, path_text = detail.partition(" ")
            first, _, last = span.partition("-")
            if same(path_text) and first.isdigit() and int(first) <= number and (not last or number <= int(last)):
                return True
        elif tool == "Grep" and following[0] == "Search" and (same(detail) or resolved(detail) == wanted.parent):
            if matches(following[1]):
                return True
        elif tool == "Shell" and document.name in detail and re.search(r"(?<![\w-])(?:rg|grep)\s", detail):
            try:
                words = shlex.split(detail)
            except ValueError:
                words = detail.split()
            if any(len(word) >= 3 and not word.startswith("-") and document.name not in word and matches(word)
                   for word in words if word not in ("rg", "grep")):
                return True
    return False


def unreached_sections(project: Path, needed: list[str], claim_text: str, chat: str | None) -> list[str]:
    """For each needed document, what its `Read:` text names that this turn did not reach — or, when the text names
    no heading but the contents, that. One phrase per document; none when the journal cannot tell."""
    entries = hookkit.journal_entries(chat)
    if entries is None:
        return []
    problems: list[str] = []
    for name in needed:
        claim = claim_for_document(claim_text, name)
        document = hookkit.doc(project, document_name(project, name))
        if not claim or not document.is_file():
            continue
        named = named_headings(document, claim)
        if not [line for _, line in named if "contents" not in line.lower()]:
            problems.append(f"`{document.name}`: the `Read:` text names no section of it — write the heading as it "
                            "reads (a title, `trace 14b`, a changelog version)")
            continue
        missed: list[str] = []
        for number, line in named:
            if heading_reached(document, number, line, entries):
                continue
            bold = BOLD_LEAD.match(line)
            missed.append((bold.group(0) if bold else line.strip())[:100])
        if missed:
            problems.append(f"`{document.name}`: " + ", ".join(f"`{line}`" for line in missed))
    return problems


def updated_claim(project: Path) -> str:
    """Whether the restatement says what this change wrote into a design document.

    **The gap this closes, in the reader's words:** the documents exist so a change is checked against
    them — and nothing checked that a change *updated* them. Measured: with the restatement filled and the
    work approved, a code edit was allowed while `ARCHITECTURE.md` went untouched, so the drawing kept
    describing the behaviour that had just changed and the next reader trusted it.

    A script cannot tell whether a sentence is still true, so this asks for the claim that can be checked:
    a line naming the document this change writes, or a reason none needs writing.
    """
    if not hookkit.governed(project):
        return "no restatement"
    # A project that keeps no design document is not asked what it updated — the opt-in rule.
    if design_file(project) is None and flow_file(project) is None:
        return "no document"
    try:
        text = hookkit.state_path(project).read_text(errors="replace")
    except OSError:
        return "no restatement"
    for line in hookkit.section(text, "## What I understood").splitlines():
        written = line.strip().lstrip("-*+ ").strip()
        lowered = written.lower()
        if lowered.startswith("docs unchanged because:") and len(written) > len("docs unchanged because:"):
            return "claimed"
        if not lowered.startswith("docs:"):
            continue
        # **The skeleton's own hint must not satisfy this.** Measured: the line
        # `- Docs: <file> — <what this change writes there>` sits in every new `WORKFLOW.md`, and a
        # check for the prefix alone accepted it as a real claim — so the gate passed on the placeholder
        # it was meant to replace. A `<` inside a real claim (`the <img> note`) is not the hint.
        if hookkit.is_skeleton(written):
            continue
        return "claimed"
    return "missing"


def needs_documents(project: Path, target: Path) -> list[str]:
    """The document names this edit's job requires the restatement to have read.

    A document the project does not keep is not required — that is the opt-in rule the whole kit uses.
    """
    needed: list[str] = []
    design = design_file(project)
    if design is not None:
        needed.append(design.name.lower())
    # A code edit under routers/ or a fault report is about behaviour, so the flow file matters when it
    # exists. `tests/` does not: a test is written to discover behaviour, not to describe it.
    flow = flow_file(project)
    if flow is not None and "tests" not in target.parts:
        needed.append(flow.name.lower())
    # **The changelog says why each change was made, and it is the one document nobody reads.** Measured in
    # the kit's own folder: the journal nudge, the 45-line ceiling and the "enrol is ceremony" argument each
    # came round twice, because what had already been tried and rejected was recorded there and opened
    # nowhere. The drawing says what the program *is* and the flow file says what *happens*; only the
    # changelog says what was tried.
    #
    # **A file still holding the installer's `<!-- TODO:` marker is not adopted.** Measured: once the
    # installer created the file for every project, this rule demanded a `Read:` of a skeleton that says
    # nothing — so a code edit was refused for a document the project had not started keeping. The same
    # marker rule already governs the drawing and `AGENTS.md`: a template is not a document.
    changelog = hookkit.doc(project, "CHANGELOG.md")
    if changelog.is_file():
        try:
            if not hookkit.is_template(changelog.read_text(errors="replace")):
                needed.append("changelog.md")
        except OSError:
            pass
    return needed


# **The claim was never verified, and that is the gap this closes.** `Read: ARCHITECTURE.md — invariants
# 2, 15` proves a line was typed, not that the file was opened. Measured in this very session: both documents
# were written and then never opened again — zero `Read` calls — while the hooks kept being edited, and every
# check passed. The question is therefore worth asking: did this turn open the document it claims to have used?

def read_paths_this_turn(chat: str | None) -> set[str] | None:
    """The paths this chat read this turn, or None when that cannot be told.

    **The transcript used to answer this, and it cannot.** Measured on a live session: the file was 5,917,500
    bytes and did not grow across eight samples over 24 seconds, because it is written when the turn *ends* —
    so during the turn that matters it holds none of that turn's calls, and this function returned `0 paths`
    for a turn that had read the file twice. The `organization` project deadlocked on exactly that: the agent
    read `ARCHITECTURE.md`, the gate saw nothing, and every retry was refused. A hook's own nudge made it worse:
    a nudge is recorded as a `user` record and the turn boundary was the first `user` record, so one nudge
    erased the reads before it.

    **A lagging file may witness a read; it may never witness the absence of one.** That is why there is no
    transcript fallback here: absence in a file that is behind by definition is not evidence, and treating it
    as evidence refused correct work every time. `read-journal.py` records each call as it completes and
    `remember-prompt.py` empties the file on a real prompt, so the journal knows both what happened and where
    the turn began.

    `None` means "cannot tell", and the caller treats that as permission to continue: a project installed
    before the journal existed has no `reads.log`, and an upgrade must not refuse every edit until the reader
    happens to prompt again.
    """
    journaled = hookkit.journal_entries(chat)
    if journaled is None:
        return None
    return {detail for tool, detail in journaled if tool in ("Read", "Grep", "Glob") and detail}


def document_name(project: Path, name: str) -> str:
    """The real file name for a lower-cased document name.

    `needs_documents()` lower-cases what it returns so a `Read:` line can be matched case-insensitively; the
    filesystem needs the real case back. Measured: comparing a lower-cased name against full transcript paths
    refused an edit whose transcript held both reads.
    """
    for candidate in (*hookkit.DESIGN_DOCS, "AGENTS.md", "CHANGELOG.md"):
        if candidate.lower() == name and hookkit.doc(project, candidate).is_file():
            return candidate
    return name


def opened_this_turn(payload: dict, document: Path, project: Path) -> bool:
    """Whether this turn read the given document.

    A whole `Read` of the file, or a `Grep`/`Glob` naming it, counts — in this payload's chat only.

    **A read of the top lines is not a read of the document.** Measured in organization on 2026-12-11: after
    `approve` Qwen read the first 30, 20 and 12 lines of the three documents (chat 0a005996, 03:44:49), and again
    30, 20, 12 and 14 lines at 04:30 — titles and contents only — and each opened the gate to code. A `Read` now
    counts only when no `ReadLines` of the file sits beside it (Cursor's is journaled just before, by `judge_read()`;
    Qwen's just after), or a `ReadLines` runs from line 1 to the file's last line.
    """
    entries = hookkit.journal_entries(hookkit.conversation(payload))
    if entries is None:
        return True

    # **The comparison is by resolved path, not by substring.** Measured: `short in seen` allowed six
    # bypasses — recording a `Read` of *another project's* `ARCHITECTURE.md`, of `ARCHITECTURE.md.bak`, of
    # `/tmp/fake-ARCHITECTURE.md`, of a *directory* named `ARCHITECTURE.md`, and even a `Grep` whose pattern
    # was the file name. Any of them satisfied "this document was opened", so the `Read:` claim cost nothing.
    # A path that cannot be resolved never matches, so an odd entry can never crash the gate.
    wanted = resolved(str(document)) or document
    try:
        total = len(document.read_text(errors="replace").splitlines())
    except OSError:
        total = 0
    for at, (tool, detail) in enumerate(entries):
        if tool in ("Grep", "Glob") and detail and resolved(detail) == wanted:
            return True
        if tool == "Read" and detail and resolved(detail) == wanted:
            beside = entries[max(at - 1, 0):at + 2]
            if not any(kind == "ReadLines" and resolved(text.partition(" ")[2]) == wanted for kind, text in beside):
                return True
        if tool == "ReadLines" and resolved(detail.partition(" ")[2]) == wanted:
            first, _, last = detail.partition(" ")[0].partition("-")
            if first == "1" and (not last or (last.isdigit() and int(last) >= total)):
                return True
    return False


def unopened_documents(payload: dict, project: Path, target: Path) -> list[str]:
    """The documents this write needs that this turn has not opened, lower-cased.

    **The document being edited is excluded, or the rule is circular.** Measured: once a filled design document
    became gated, editing `ARCHITECTURE.md` demanded a `Read:` of `ARCHITECTURE.md` — which an agent can satisfy
    by opening the file it is about to save, so it proves nothing and costs a turn.
    """
    return [name for name in needs_documents(project, target)
            if document_name(project, name) != target.name
            and not opened_this_turn(payload, hookkit.doc(project, document_name(project, name)), project)]


# **A plan is written from the documents, not only checked against them at the code.** Measured in organization on
# 2026-12-08: the Plan B plan was written from code alone, its `Read:` naming only code files; the reader typed
# `approve` at 23:31:57, and the first code edit at 23:33:55 was refused for unopened `architecture.md`, `flow.md`,
# `changelog.md` — so the plan changed and needed a second `approve`. These are the lines a proposed change is made
# of — and, since `2026-11-25.149`, the understanding it starts from (`Asked:`, `Limits:`, `Found:`, `Decision:`): the
# reader, "also the referand search in md files for understanding. !!!! without refering cannot proceed". Only the
# evidence lines, filled in after approval, stay free.
PLAN_FIELDS = ("asked", "limits", "found", "decision",
               "reused", "new because", "security", "cause", "edge", "depends", "traces")
PLAN_FIELD_NAMED = re.compile(r"\b(?:" + "|".join(PLAN_FIELDS) + r")" + hookkit.FIELD_LABEL, re.I)
STATE_FILE_NAMED = re.compile(r"[\w./~-]*" + re.escape(hookkit.STATE_FILE))


def plan_lines(text: str) -> set[str]:
    """The plan lines in a state file's restatement (or in a fragment of one), whitespace folded."""
    body = hookkit.section(text, "## What I understood") or text
    return {f"{field}: {' '.join(value.split())}" for field, value in hookkit.field_pairs(body)
            if field in PLAN_FIELDS and value and not hookkit.is_skeleton(value)}


def writes_plan_lines(path: Path, payload: dict) -> bool:
    """Whether this write to the state file adds or changes a plan line; deleting one does not count."""
    after = text_after_edit(path, payload)
    if after is None:
        tool_input = payload.get("tool_input")
        new_text = tool_input.get("new_string") if isinstance(tool_input, dict) else None
        return isinstance(new_text, str) and bool(plan_lines(new_text))
    try:
        before = path.read_text(errors="replace")
    except OSError:
        before = ""
    return bool(plan_lines(after) - plan_lines(before))


def refuse_plan_before_documents(payload: dict, project: Path, state: Path) -> int | None:
    """Refuse writing plan lines while a document this project keeps is unopened this turn; None to go ahead."""
    unopened = unopened_documents(payload, project, state)
    if not unopened:
        return None
    listed = ", ".join(f"`{document_name(project, name)}`" for name in unopened)
    return hookkit.deny(
        f"The plan waits until the AI has opened {listed} in this turn — a plan written from the code alone is "
        "the one that changes after you approve it.",
        f"Edit blocked: this write adds plan lines (`Asked:`, `Limits:`, `Reused:`, `Edge:` …) to "
        f"{hookkit.STATE_FILE}, and this turn's record holds no `Read` or `Grep` of {listed}. Open each one — its "
        "invariants, the traces this change touches, the changelog entries for this code — then write what you "
        "understood and the plan from what they say. Only evidence lines (`Tested:`, `Log:` …) stay free.",
    )


def refuse_plan_by_shell(command: str, payload: dict) -> int | None:
    """The same refusal for a shell command that names a state file, may write and carries a plan field.

    The text cannot show which lines a command adds, so the shape is judged: a write (`>` but not `2>&1`, `sed -i`,
    `tee`, an inline program …), a state file named, a plan field named. A read-only `grep 'Edge:' WORKFLOW.md`
    stays free.
    """
    if not PLAN_FIELD_NAMED.search(command):
        return None
    writes = (REDIRECT_TO.search(command) is not None
              or WRITES_SOMETHING.search(command.replace(">", "")) is not None
              or INLINE_PROGRAM.search(command) is not None)
    if not writes:
        return None
    base = command_folder(command, payload)
    for name in STATE_FILE_NAMED.findall(command):
        path = Path(name).expanduser()
        if not path.is_absolute():
            path = base / path
        project = hookkit.owning_project(path.parent)
        if project is None or hookkit.state_path(project).resolve() != path.resolve():
            continue
        refused = refuse_plan_before_documents(payload, project, path)
        if refused is not None:
            return refused
    return None


# **"Search before you write" was prose, and the kit's own author broke it.** Measured in `2026-11-25.74`: the
# index rule was added to the drawing template and the gate, and two other copies of the same instructions —
# `install-mustdo.txt`'s prompts and `first-run.py`'s study task — were missed until the reader asked. A search
# for the words being changed would have found both. `Searched:` names those words in backticks; the journal
# must show a `Grep` pattern, or an `rg`/`grep` command, holding each one this turn.
SEARCH_TERM = re.compile(r"`([^`]+)`")
SEARCH_COMMAND = re.compile(r"(?:^|[\s|;&(])(?:rg|grep|egrep|fgrep|git\s+grep)\s")


def search_claim_problem(
    project: Path,
    chat: str | None,
    field: str = "searched",
    *,
    allow_none_because: bool = False,
) -> str | None:
    """What is wrong with a backtick-search plan claim (`Searched:` or `Depends:`), or None when it holds.

    `Searched:` always needs a backticked term. `Depends:` may be `none because …` with no backticks
    (other callers do not exist); any backticked name still needs a Search this turn — same proof.
    """
    label = "Depends" if field == "depends" else "Searched"
    try:
        text = hookkit.state_path(project).read_text(errors="replace")
    except OSError:
        return None
    claims = hookkit.field_lines(hookkit.section(text, "## What I understood"), field)
    if not claims:
        if field == "depends":
            return ("has no `Depends:` line. Name what else uses the thing you change and why those places "
                    "still work — e.g. Depends: `showError` → used by app.js, admin.js; still ok because same "
                    "signature — or Depends: none because nothing else calls it.")
        return ("has no `Searched:` line. Search the project for the words this change touches, then write "
                "e.g. Searched: `showError` → app.js, admin.js — or Searched: `showError` → nothing else.")
    # Only the part before the arrow names terms: the places found may be backticked too.
    terms = [term for claim in claims for term in SEARCH_TERM.findall(re.split(r"→|->", claim)[0])
             if "<" not in term]
    if not terms:
        if allow_none_because and all(re.search(r"\bnone\s+because\b", claim, re.I) for claim in claims):
            return None
        if field == "depends":
            return ("has a `Depends:` line with no backticked name. Write Depends: `helper` → used by "
                    "<places>; still ok because <why> — or Depends: none because <reason>.")
        return ("has a `Searched:` line with no term in backticks. Write the words you searched for, e.g. "
                "Searched: `showError` → app.js, admin.js.")
    journaled = hookkit.journal_entries(chat)
    if journaled is None:
        return None
    # **A search written as a regular expression still searched for the name.** Measured in organization on
    # 2026-12-09: Qwen grepped `static/chat\.js`, wrote `Depends: static/chat.js`, and was refused ten times
    # (22:26:20–22:26:37) because the escaped dot is not the plain one; 1,144 of 7,348 Cursor greps use that form.
    searches = [re.sub(r"\\(.)", r"\1", detail.lower()) for tool, detail in journaled
                if tool == "Search" or (tool == "Shell" and SEARCH_COMMAND.search(detail))]
    # **A grep whose path is the file itself searched inside that file.** Measured on the same turn: the agent ran
    # `Grep` with `static/chat.js` as the path and the file's own words as the pattern, which proved nothing.
    searched_paths = [detail.lower().rstrip("/") for tool, detail in journaled if tool == "Grep"]
    unsearched = [term for term in terms
                  if not any(term.lower() in search for search in searches)
                  and not any(path.endswith(term.lower()) for path in searched_paths)]
    if unsearched:
        listed = ", ".join(f"`{term}`" for term in unsearched)
        return (f"names {listed} under `{label}:`, and no search this turn looked for it. Run `Grep` (or "
                "`rg`) for it, write what it found after the arrow, then retry.")
    return None


# **A line number is good for one version of a file, and the documents change every release.** Measured on
# 2026-12-06 in every saved chat: 953 `Read` jumps into a project document, 314 with no search or read of that
# file earlier in the turn, and 271 more by `sed -n N,Mp`; after `.115` put it in the rules, 8 of 23 still had
# none. Cursor hands `preToolUse` a `Read`'s path only (`createToolInput: {file_path}` in its agent code), so a
# read is judged on `beforeReadFile`, which Cursor calls after the read with the text it returned, and obeys.
#
# **A shell command is judged by the documents it names, not by how it picks lines.** `sed -n`, `awk 'NR>=…'`
# (10 in the saved chats), `head … | tail` (about 19) and Python each pick lines differently, and a list of forms
# is always one short. So a command naming a document waits until this turn has searched or read it — except a
# search itself, which is how a document is located. A document reached without its name is caught from the
# output on `afterShellExecution` (`note_shown_documents()`), the only event that sees it.
DOCUMENT_PATH = re.compile(r"[\w./~*-]*\.md\b")
COMMAND_SEGMENT = re.compile(r"&&|\|\||[;|\n]")
SHOWN_RUN = 3


def resolved(raw: str) -> Path | None:
    try:
        return Path(raw).resolve()
    except (OSError, ValueError):
        return None


def project_document(path: Path) -> bool:
    """Whether `path` is one of a project's documents, in its `.cursor/docs/`."""
    return path.suffix.lower() == ".md" and path.parent.as_posix().endswith("/" + hookkit.DOCS)


def located_this_turn(document: Path, chat: str | None) -> bool:
    """Whether this chat's turn read or searched `document` after its last edit of it.

    A `Read` of the file, a `Grep` over it or a folder holding it (no path: the whole workspace), or an
    `rg`/`grep` command naming it or the documents folder. An edit voids what came before it: the lines moved.
    No journal means "cannot tell", which allows, as every journal check here.
    """
    journaled = hookkit.journal_entries(chat)
    if journaled is None:
        return True
    located = False
    for tool, detail in journaled:
        seen = resolved(detail) if detail else None
        if tool in EDITING and seen == document:
            located = False
        elif tool == "Read" and seen == document:
            located = True
        elif tool == "Grep" and (seen is None or seen == document or seen in document.parents):
            located = True
        elif tool == "Shell" and SEARCH_COMMAND.search(detail) and (document.name in detail or hookkit.DOCS in detail):
            located = True
    return located


def refuse_unlocated(document: Path, how: str) -> int:
    """A refusal (already printed) for using a document this turn has not located."""
    message = (f"{document.name} {how} with no search or read of it earlier this turn, so a line number may "
               "come from memory and the file may have moved since. Grep its heading in that file, then read "
               "from the line the search shows — or read the file from the top.")
    return hookkit.deny(message, message)


def refuse_jump(document: Path, line: int, chat: str | None) -> int | None:
    """A refusal (already printed) for a read that starts past line 1 of a document not located this turn."""
    if line <= 1 or located_this_turn(document, chat):
        return None
    return refuse_unlocated(document, f"was opened at line {line}")


def start_line(document: Path, content: str) -> int | None:
    """The line `content` starts at in `document`: 1 when it is the file's start, None when it is not in it."""
    try:
        text = document.read_text(errors="replace")
    except OSError:
        return None
    if text.startswith(content):
        return 1
    found = text.find(content)
    return None if found < 0 else text.count("\n", 0, found) + 1


# **No code is shown before the design.** The gates used to ask for the documents only at the plan write and the code
# edit, so an agent read the code, chose the cause, and opened the documents afterwards to fill in the plan. Measured
# on 2026-12-10 over every saved chat: 213 of 390 Cursor turns and 11 of 19 Qwen turns that read code read it before
# any document; `.146`'s note to the agent moved Qwen to the drawing and FLOW.md within 5 s and never to CHANGELOG.md.
# The reader: "hard rules!!!!!" — so reading, searching or printing a project's code waits for the same documents the
# code edit needs (`unopened_documents()`). Listing a project's file names (`Glob`) waits too, like `ls`; the
# documents themselves stay free.


def kit_source(project: Path) -> bool:
    """Whether `project` is the kit's own source — its drawing names `hookkit.py`, the test `install.sh` uses."""
    drawing = design_file(project)
    try:
        return drawing is not None and "hookkit.py" in drawing.read_text(errors="replace")
    except OSError:
        return False


def code_project(path: Path) -> Path | None:
    """The governed project whose code `path` (a file, or a folder to search) is, else None.

    Under `.cursor/` nothing is a project's code — the kit's files are installed, not written there — except in the
    kit's own source, where `.cursor/hooks/` is the product.
    """
    project = hookkit.owning_project(path)
    if project is None:
        return None
    inside = path.relative_to(project).parts
    if inside[:1] == (".cursor",) and not (kit_source(project) and inside[1:2] == ("hooks",)):
        return None
    if path.is_dir():
        return project
    return project if path.suffix.lower() in hookkit.CODE_SCAN_SUFFIXES else None


def refuse_code_before_design(path: Path | None, payload: dict, how: str) -> int | None:
    """A refusal (already printed) when `path` is code of a project whose documents this turn has not opened."""
    project = code_project(path) if path is not None else None
    if project is None:
        return None
    unopened = unopened_documents(payload, project, path)
    if not unopened:
        return None
    names = ", ".join(f"`{document_name(project, name)}`" for name in unopened)
    message = (f"{path.name} {how} before this turn opened {names} of {project.name}. The design comes before the "
               "code: search each document for what this task is about (the feature, the screen, the reader's word) with "
               "the document as the path, or read it whole — a read of its top lines does not count — then retry.")
    return hookkit.deny(message, message)


def code_rule_breaks(suffix: str, before: str, after: str) -> list[str]:
    """Rule 5 and rule 7 broken by turning `before` into `after` in a file with `suffix`: one sentence per rule."""
    rules: list[tuple[str, re.Pattern[str]]] = []
    if suffix == ".py":
        rules = [("rule 5 (never use `any`)", ANY_TYPE_PY), ("rule 7 (an error must be logged)", SILENT_EXCEPT)]
    elif suffix in {".ts", ".tsx"}:
        rules = [("rule 5 (never use `any`)", ANY_TYPE_TS), ("rule 7 (an error must be logged)", EMPTY_CATCH)]
    elif suffix in SCRIPT_SUFFIXES:
        rules = [("rule 7 (an error must be logged)", EMPTY_CATCH)]
    comment = "#" if suffix == ".py" else "//"

    def without_comments(text: str) -> str:
        return "\n".join(line.split(comment, 1)[0] for line in text.splitlines())

    broken = []
    for rule, pattern in rules:
        old = pattern.findall(without_comments(before))
        new = [match.group(0) for match in pattern.finditer(without_comments(after))]
        if len(new) > len(old):
            added = next((hit for hit in new if hit not in old), new[-1])
            shown = " ".join(added.split())
            broken.append(f"{rule}: `{shown}`")
    return broken


def refuse_code_rule_breaks(path: Path, before: str, after: str) -> int | None:
    """A refusal (already printed) when a write adds an `any` type or a silently swallowed error, else None."""
    broken = code_rule_breaks(path.suffix.lower(), before, after)
    if not broken:
        return None
    hookkit.record("code rule", f"{path.name}: " + "; ".join(broken))
    message = (f"This write to {path.name} breaks " + "; ".join(broken) + ". Name the real type instead of `any`; "
               "log a caught error (or let it raise) instead of ignoring it. Old lines are not judged — only what "
               "this write adds. Fix it, then retry.")
    return hookkit.deny(message, message)


def edit_texts(payload: dict, path: Path) -> tuple[str, str] | None:
    """The text an editor edit replaces and the text it writes, or None for an edit that carries neither."""
    tool_input = payload.get("tool_input")
    if not isinstance(tool_input, dict):
        return None
    content = tool_input.get("content") if isinstance(tool_input.get("content"), str) else tool_input.get("contents")
    if isinstance(content, str):
        try:
            return path.read_text(errors="replace") if path.is_file() else "", content
        except OSError:
            return "", content
    old, new = tool_input.get("old_string"), tool_input.get("new_string")
    if isinstance(old, str) and isinstance(new, str):
        return old, new
    return None


def expanded(path: Path) -> list[Path]:
    """The files a shell word names: its wildcard expanded, or the word itself.

    **A `*` in a shell word is not always a wildcard.** Measured in organization on 2026-12-11 03:23:38: a test's
    `(q.x-p.x)**2` reached `Path.glob()`, which raised `Invalid pattern: '**'`, and the gate crashed — failing
    closed, so the test never ran. A word that is no valid pattern is taken as a plain name.
    """
    if "*" not in path.name:
        return [path]
    try:
        return list(path.parent.glob(path.name))
    except ValueError:
        return [path]


def refuse_code_by_shell(command: str, payload: dict) -> int | None:
    """A refusal (already printed) for a shell part that touches a project's code before the documents, else None.

    **Every part counts, since `2026-11-25.149`** — running, testing, `svn` or `ls` in a project is work on its code
    (the reader: "when touching code … you need to search the md documents!!!!!!!!!! is a must"). Each existing path
    a part names is judged; a part naming none is judged by the folder it runs in. The documents under `.cursor/docs`
    are not code (`code_project()`), so `rg … .cursor/docs` is always the way in. A `cd` only sets that folder
    (`command_folder()`): judged as a folder, `cd <project> && rg … .cursor/docs` was refused.
    """
    base = command_folder(command, payload)
    for part in COMMAND_SEGMENT.split(command):
        if not part.strip() or part.split()[0] == "cd":
            continue
        targets = []
        for word in part.split()[1:]:
            if word.startswith("-"):
                continue
            named = base / Path(word.strip("'\"")).expanduser()
            for candidate in expanded(named):
                path = resolved(str(candidate))
                if path is not None and path.exists():
                    targets.append(path)
        if not targets:
            targets.append(base)
        for path in targets:
            refused = refuse_code_before_design(path, payload, "is touched by this shell command")
            if refused is not None:
                return refused
    return None


def judge_read(payload: dict, chat: str | None) -> int:
    """`beforeReadFile`: refuse code read before the documents, and a jump into a document not located this turn."""
    raw, content = payload.get("file_path"), payload.get("content")
    document = resolved(raw) if isinstance(raw, str) and raw else None
    if document is None or not isinstance(content, str):
        return hookkit.allow()
    refused = refuse_code_before_design(document, payload, "was opened")
    if refused is not None:
        return refused
    if not project_document(document):
        return hookkit.allow()
    line = start_line(document, content)
    if line is None:
        hookkit.record("read", f"cannot place: {document} ({len(content)} characters returned)")
        return hookkit.allow()
    refused = refuse_jump(document, line, chat)
    if refused is not None:
        return refused
    # Cursor's `postToolUse` names only the file, so the lines a read returned are known here alone.
    shown = len(content.splitlines())
    if line > 1 or shown < len(document.read_text(errors="replace").splitlines()):
        hookkit.journal_line(chat, "ReadLines", f"{line}-{line + max(shown, 1) - 1} {document}")
    return hookkit.allow()


def named_documents(text: str, base: Path) -> list[Path]:
    """The existing project documents a piece of shell text names, a wildcard expanded."""
    found: list[Path] = []
    for name in DOCUMENT_PATH.findall(text):
        path = Path(name).expanduser()
        path = path if path.is_absolute() else base / path
        for candidate in expanded(path):
            document = resolved(str(candidate))
            if document is not None and project_document(document) and document.is_file() and document not in found:
                found.append(document)
    return found


def refuse_unlocated_command(command: str, payload: dict, chat: str | None) -> int | None:
    """A refusal (already printed) for a command naming a document this turn has not located, else None.

    Each part between `&&`, `;`, `|` or a newline is judged alone, so `grep x README; awk 'NR>=9' FLOW.md` is not
    excused by its search: only a part that is itself a search may name an unlocated document.
    """
    base = command_folder(command, payload)
    for part in COMMAND_SEGMENT.split(command):
        if SEARCH_COMMAND.search(" " + part):
            continue
        for document in named_documents(part, base):
            if not located_this_turn(document, chat):
                return refuse_unlocated(document, "is named by this shell command")
    return None


def shown_from(document: Path, output_lines: list[str]) -> int | None:
    """The line a run of `SHOWN_RUN` or more of `document`'s non-blank lines in `output_lines` starts at, past 1."""
    try:
        lines = [line.rstrip() for line in document.read_text(errors="replace").splitlines()]
    except OSError:
        return None
    where: dict[str, list[int]] = {}
    for number, line in enumerate(lines):
        if line.strip():
            where.setdefault(line, []).append(number)
    for start, line in enumerate(output_lines):
        for number in where.get(line, []):
            if start > 0 and number > 0 and output_lines[start - 1] == lines[number - 1]:
                continue
            run = 0
            while (start + run < len(output_lines) and number + run < len(lines)
                   and output_lines[start + run] == lines[number + run]):
                run += 1
            matched = [text for text in output_lines[start:start + run] if text.strip()]
            if number > 0 and len(matched) >= SHOWN_RUN:
                return number + 1
    return None


def note_shown_documents(payload: dict, chat: str | None) -> None:
    """`afterShellExecution`: journal a document the output showed from mid-file, with no search or read first.

    Cursor ignores this event's answer, so the note travels through the journal: `read-journal.py` hands it to the
    agent at its next tool call, and `nudge-reply.py` sends it once as a follow-up if the agent answered first.
    """
    command, output = payload.get("command"), payload.get("output")
    if not isinstance(command, str) or not isinstance(output, str) or output.count("\n") < SHOWN_RUN - 1:
        return
    output_lines = [line.rstrip() for line in output.splitlines()]
    searched = [part for part in COMMAND_SEGMENT.split(command) if SEARCH_COMMAND.search(" " + part)]
    # **A project's chat can print a neighbour's document.** `.119` read only the open project's, so a path built in
    # code to `../sandbox/.cursor/docs/FLOW.md` went unnoticed; the projects beside it are read too.
    root = hookkit.ROOT
    neighbours = root.parent if hookkit.governed(root) else root
    projects = [root] if hookkit.governed(root) else []
    projects += [p for p in sorted(neighbours.iterdir()) if p.is_dir() and p != root and hookkit.governed(p)]
    for project in projects:
        for document in sorted(hookkit.doc(project, "").glob("*.md")):
            if any(document.name in part for part in searched):
                continue
            line = shown_from(document, output_lines)
            if line is None or located_this_turn(document, chat):
                continue
            note = (f"The last shell command printed {document.name} from line {line}, and this turn had not "
                    "searched or read it, so those lines may not be the section you meant. Grep its heading, "
                    "re-read from the line the search shows, and correct anything you took from them.")
            hookkit.journal_line(chat, "ShellShowed", note)
            hookkit.record("read", f"shell showed {document} from line {line}")


def drawing_is_template(project: Path) -> Path | None:
    """The project's facts, drawing or flow file when it still holds TODO markers, else None.

    A template loaded as fact is worse than no file, and a code edit must not land while the project still
    says "describe me later". `AGENTS.md` is checked too: it is loaded as instructions on every turn.
    Deleting a template is allowed — a project with no facts file is honest; one with a guessed file is not.

    **`FLOW.md` is checked too, and it was the gap.** `first-run.py` writes it, but this function named only
    the drawing — so a project could be code-edited with its flow file still a skeleton, and the file the
    kit had just created was never read. It is listed only when the project keeps one; a project with no
    flow file is not asked for one, which is the opt-in rule every gate here uses.
    """
    for name in (*hookkit.DESIGN_DOCS, hookkit.FACTS_FILE):
        candidate = hookkit.doc(project, name)
        # **A path that exists but is not a readable file is not a drawing that passed.** Measured: with
        # `ARCHITECTURE.md` replaced by a directory, `is_file()` was false, the name was skipped, and a code
        # edit was allowed — the blueprint existed and could not be read. Absent is different: a project that
        # keeps no drawing is not asked for one, which is the opt-in rule.
        if not candidate.exists():
            continue
        try:
            text = candidate.read_text(errors="replace")
        except OSError:
            return candidate
        if hookkit.is_template(text):
            return candidate
        # An empty document is a template that lost its markers — the same failure as an unreadable one.
        if not text.strip():
            return candidate
    return None


def unindexed_drawing(project: Path) -> Path | None:
    """The project's drawing when its `## Contents` is missing or out of date, else None (also when it has none)."""
    for name in hookkit.DRAWINGS:
        drawing = hookkit.doc(project, name)
        if drawing.is_file():
            try:
                text = drawing.read_text(errors="replace")
            except OSError:
                return None
            return drawing if hookkit.contents_problems(drawing, text) else None
    return None


def main() -> int:
    payload = hookkit.read_payload()

    # **Rule 3, refused once.** A reply that claimed a check or a read no tool call backed leaves a `HeldNote`
    # (`nudge-reply.py`); the next call that reaches this gate is refused with it. The reader never sees it (`.122`).
    if payload.get("hook_event_name") != "afterShellExecution":
        chat = hookkit.conversation(payload)
        held = hookkit.pending_reply_note(chat, "HeldNote")
        if held:
            hookkit.journal_line(chat, "HeldNoteSent", "")
            hookkit.record("held", held[:200])
            return hookkit.deny(held, held)

    # `beforeReadFile` carries the file and the text the read returned, and neither a tool name nor a command.
    if payload.get("hook_event_name") == "beforeReadFile" or ("file_path" in payload and "content" in payload):
        return judge_read(payload, hookkit.conversation(payload))
    if payload.get("hook_event_name") == "afterShellExecution":
        note_shown_documents(payload, hookkit.conversation(payload))
        return hookkit.allow()

    # **Refuse a payload it cannot judge — and this hook listens on three events.** Measured: an empty
    # payload returned `allow`, so one changed shape would switch this guard off silently. Past the read above,
    # it is on `preToolUse` *and* `beforeShellExecution`: a tool call carries `tool_name`, a shell
    # command carries `command` and no tool name at all. Requiring `tool_name` refused `grep Approved`,
    # `cat WORKFLOW.md` and `sed -i 's/yes/no/'` — every read, and every revocation.
    if not (payload.get("tool_name") or payload.get("command")):
        return hookkit.deny(
            "The understanding gate received no payload, so it could not check what was about to happen. "
            "The action was refused rather than allowed unchecked. Reload the window; if it repeats, the "
            "hook's payload shape has changed.",
            "Action refused: empty payload, with neither a `tool_name` nor a `command`. This gate is "
            "registered on `preToolUse` and `beforeShellExecution`, both of which always carry one of "
            "them, so the invocation is broken. Refusing is deliberate — a guard that cannot judge must "
            "not allow.",
        )

    chat = hookkit.conversation(payload)
    command = payload.get("command")
    if isinstance(command, str) and shell_grants_approval(command):
        return hookkit.deny(
            "`Approved: yes` is the reader's word, and a shell command may not set it either.",
            "Command refused: it would write `Approved: yes`. That line records the reader's agreement "
            "to the plan. Writing it from a command is the same act as writing it from a tool call — "
            "the agent agreeing with itself, and a command is never the way to set it. Show the plan and "
            "ask the reader to type `approve`; then set the line with an edit to the state file.",
        )
    # The field plus an inline program: it may read or write, and the text cannot tell. See `INLINE_PROGRAM`.
    if isinstance(command, str) and APPROVED_FIELD.search(command) and INLINE_PROGRAM.search(command):
        return hookkit.ask(
            "This command runs a small program and mentions the `Approved:` line. Allow it only if it "
            "reads, not if it would set the line to yes.",
            "Command put to the reader: it names the `Approved:` field and runs an inline program, so the "
            "text cannot show whether it reads or writes. If the reader declines, do not retry another way.",
        )

    if hookkit.tool_name(payload) in EDITING:
        refused = judge_edit(payload, hookkit.edited_path(payload), chat)
        return refused if refused is not None else hookkit.allow()
    if hookkit.tool_name(payload) in ("Grep", "Glob"):
        tool_input = payload.get("tool_input") if isinstance(payload.get("tool_input"), dict) else {}
        # Cursor's `preToolUse` names the place as `file_path` (probe, 2026-12-10 23:05); Qwen's adapter as `path`.
        raw = tool_input.get("path") or tool_input.get("file_path")
        searched = resolved(raw) if isinstance(raw, str) and raw else hookkit.ROOT
        refused = refuse_code_before_design(searched, payload, "was searched")
        return refused if refused is not None else hookkit.allow()

    # **A shell command that writes code passes the same chain as an editor edit.** The start time goes into the
    # turn journal first, so `read-journal.py` can measure afterwards what the command really changed — the
    # part of a write that its text hides.
    if isinstance(command, str):
        refused = refuse_code_by_shell(command, payload)
        if refused is not None:
            return refused
        refused = refuse_unlocated_command(command, payload, chat)
        if refused is not None:
            return refused
        refused = refuse_plan_by_shell(command, payload)
        if refused is not None:
            return refused
        hookkit.journal_line(chat, "ShellStart", f"{time.time():.3f}")
        for written in shell_code_targets(command, payload):
            refused = judge_edit(payload, str(written), chat, command)
            if refused is not None:
                return refused
    return hookkit.allow()


def judge_edit(payload: dict, target: str, chat: str | None, command: str | None = None) -> int | None:
    """The plan gate for one written file: a refusal (already printed), or None when the write may go ahead.

    `command` is the shell command writing it, when there is one: its text carries the code a heredoc or an inline
    program writes, so it is what rules 5 and 7 judge.

    **An editor edit and a shell write are one decision.** Measured in organization release 215: 30 code
    changes went through `python3 - <<PY … write_text` and 3 through the editor, and only the 3 were judged —
    this chain ran for edit tools alone.
    """

    # **A path this gate cannot resolve must be refused, not allowed.** Measured: a `tool_input.path`
    # containing a null byte made `Path(target).resolve()` raise, the hook printed a traceback and no
    # decision, and Cursor applied `failClosed: false` — so an unapproved code edit went through. A guard
    # whose own crash is the way past it is not a guard. Resolved once, here, so every use below shares
    # one verdict and there is no second place to add the same `try`.
    try:
        gated = Path(target).resolve() if target else None
    except (OSError, ValueError):
        gated = None
    if gated is None:
        return hookkit.deny(
            "That edit names a path this gate cannot read, so it cannot judge it.",
            "Edit refused: the path in this call is malformed (it cannot be resolved). Correct the path "
            "and retry. This gate refuses a path it cannot judge rather than letting an unchecked write "
            "through — a missing decision would be treated as approval.",
        )

    # **The approval line is the reader's, so check it before the exemption.** The state file has to
    # stay writable or the note can never be written, which is why it is exempt below — but that
    # exemption is exactly what let an agent approve itself. Measured: `Approved: no` became `yes` in a
    # tool call, and the code that followed was gated on a flag the agent had just set.
    project_of_edit = hookkit.project_of_path(target)
    if hookkit.governed(project_of_edit) and gated.name == hookkit.STATE_FILE:
        if approved_by_this_edit(project_of_edit, payload, gated):
            # **The approval waits for the documents, since `2026-11-25.149`.** Measured in organization's Qwen chat
            # 05c95bb7: a plan written by another chat was shown for `approve` after one read of WORKFLOW.md. The
            # approve turn keeps the plan turn's reads, so a plan made from the documents passes at once.
            unopened = unopened_documents(payload, project_of_edit, gated)
            if unopened:
                listed = ", ".join(f"`{document_name(project_of_edit, name)}`" for name in unopened)
                return hookkit.deny(
                    f"Your approval is recorded once the AI has opened {listed} and checked the plan against them.",
                    f"Edit blocked: `Approved: yes` waits until this chat has opened {listed} — the plan you showed "
                    "was not checked against them. Grep `## Contents` with each as the path (or read it), check the "
                    "plan against what they say, then retry. If the plan must change, show it and ask for `approve` "
                    "again.",
                )
            if reader_said_approved(chat):
                after = text_after_edit(gated, payload)
                spend_approval(project_of_edit, plan_fingerprint(after) if after is not None else None, chat)
            else:
                return hookkit.deny(
                    "`Approved: yes` is the reader's word, not the agent's. Ask them to reply "
                    "`approved` in the chat, then carry on.",
                    "Edit refused: this write would set `Approved: yes` itself. That line records the "
                    "reader's agreement to the plan, and an agent that sets it has only agreed with "
                    "itself. Show the plan and ask the reader to reply `approved`; then set the line and "
                    "continue. The word is spent when used, so one approval cannot cover a second task.",
                )

    # **Another project's code is changed from that project's own window.** Measured in `firewall`: the chat
    # traced a slow port to `organization`'s calendar code and offered to fix it there, and every hook allowed
    # the edit — that project's plan, approval and documents were never consulted. A workspace that holds
    # several projects still judges each one below, because they sit inside `ROOT`. Notes stay free.
    owner = hookkit.owning_project(gated)
    if owner is not None and owner != hookkit.ROOT and hookkit.ROOT not in owner.parents \
            and gated.suffix.lower() not in {".md", ".txt", ".rst"}:
        return hookkit.deny(
            f"`{gated}` belongs to the project `{owner.name}`, not to this window. Open `{owner}` in its own "
            "Cursor window to change it.",
            f"Edit refused: `{gated}` belongs to `{owner}`, a different project from this workspace "
            f"(`{hookkit.ROOT}`). Its plan, approval and documents live there. Report what you found — the "
            f"project, the file and the cause — and tell the reader to open `{owner}` in its own Cursor "
            "window. Do not offer to change it from here.",
        )

    # Before the note exemptions below, which let every `.md` through.
    if hookkit.governed(project_of_edit) and gated == hookkit.state_path(project_of_edit).resolve() \
            and writes_plan_lines(gated, payload):
        refused = refuse_plan_before_documents(payload, project_of_edit, gated)
        if refused is not None:
            return refused

    # **The state file is exempt again, but only after the approval guard has looked at it.** Measured:
    # leaving it out of the exemption made a `Write` carrying a real restatement fail, because the file
    # on disk had none yet — the gate could never be satisfied, which is the trap this kit exists to
    # avoid. The guard above is what stops self-approval; the exemption below is what keeps the note
    # writable.
    # **A document is not product code — but a filled document is not a blank sheet either.** Measured: the
    # suffix check exempted every `.md`, so the blueprint and the flow file could be rewritten with no
    # restatement and no `Read:` claim, while the code that depends on them was gated. A project must be able
    # to *create* its documents — `first-run.py` writes templates full of `TODO`s, and gating that would lock
    # the door before the key exists. So the exemption follows the content, not the extension: a design
    # document still holding `<!-- TODO:` is allowed; one that has been filled in is gated like the code that
    # reads it. Other `.md` files (a README, a note) stay free — they cannot ship behaviour and a project must
    # be able to write them.
    design_names = {*hookkit.DESIGN_DOCS, "AGENTS.md"}
    if gated.name in design_names:
        try:
            filled = not hookkit.is_template(gated.read_text(errors="replace"))
        except OSError:
            filled = False
        # **`Generate Architecture` is a document step, not a plan.** While install-mustdo STEP 2 or 3 is undone,
        # writing the design documents *is* the setup the reader asked for with that phrase, so it needs no
        # restatement or `approve`. Code stays refused below until the step is done.
        document_step = hookkit.governed(project_of_edit) and any(
            line.startswith(("STEP 2", "STEP 3"))
            for line in hookkit.mustdo_problems(project_of_edit, with_svn=False))
        if filled and not document_step:
            # Fall through to the restatement checks below, exactly as a code file does.
            pass
        else:
            return None
    # **A page under `templates/` is product code.** Measured on 2026-12-06: it was exempt here with no test and
    # no reason in any document, so `templates/page.html` was written with `Approved: no`. The Release page is
    # written during a release, while the plan is approved.
    elif gated.suffix.lower() in {".md", ".txt", ".rst"} or "tests" in gated.parts:
        return None

    if exempt(target):
        return None
    if project_of_edit is not None and gated.name == hookkit.STATE_FILE:
        return None
    # **The SVN login is setup, not code.** The agent writes it from what the reader gives in chat (install-mustdo
    # STEP 4); gating it behind a plan would stop the one step the reader cannot finish without the agent.
    if project_of_edit is not None and gated == (project_of_edit / ".cursor" / "svn.conf").resolve():
        return None

    project = project_of_edit
    # Not governed — either no project owns the path, or the project did not enrol.
    if not hookkit.governed(project):
        return None

    # **No documents, no code.** The reader: "prompt not set up → cannot proceed". A missing design document was
    # skipped by every check here, while `install.sh --check` showed bot with no FLOW.md and diagram and newbot with
    # no ARCHITECTURE.md or FLOW.md (2026-12-02). The line is `mustdo_problems()`'s own, so the warning, `install.sh`
    # and this agree.
    missing = [line for line in hookkit.mustdo_problems(project, with_svn=False) if line.startswith("STEP 2")]
    if missing:
        return hookkit.deny(
            f"This project's design documents are not all written, so code waits. Type `{hookkit.GENERATE}` and "
            "the AI writes them.",
            f"Edit blocked: install-mustdo {missing[0]} Do not start the task. Ask the reader to type "
            f"`{hookkit.GENERATE}`; on that phrase follow PROMPT A (the project has code) or B (it is empty) in "
            f"`{hookkit.DOCS}/install-mustdo.txt` — writing the documents needs no `approve` while this is undone.",
        )

    # **No index, no code.** The reader: "Warning and cannot proceed". A drawing without a complete `## Contents`
    # is read by searching words, and a rule under a heading nobody searched for is missed — measured in firewall.
    unindexed = unindexed_drawing(project)
    if unindexed is not None:
        where = f"{project.name}/{hookkit.DOCS}/{unindexed.name}"
        return hookkit.deny(
            f"`{where}` has no complete `## Contents` index, so code waits. Type `{hookkit.GENERATE}` and the AI "
            "writes it.",
            f"Edit blocked: `{where}` has no complete `{hookkit.CONTENTS}` index (install-mustdo STEP 3). Do not "
            f"start the task. Ask the reader to type `{hookkit.GENERATE}`; on that word follow PROMPT C in "
            f"`{hookkit.DOCS}/install-mustdo.txt` — editing the drawing needs no `approve` while this is undone.",
        )

    if not hookkit.understood(project):
        where = f"{project.name}/{hookkit.DOCS}/{hookkit.STATE_FILE}"
        return hookkit.deny(
            f"Fill in `## What I understood` in `{where}` first. Paste these lines and change the "
            "words after each colon:\n"
            "    Asked: what the reader wants, in plain words\n"
            "    Reused: <the file and function that already does it>, or New because: <why nothing fits>\n"
            "    Security: <what the change exposes and how it is handled>, or Security: none because <reason>\n"
            "    Cause: <why the fault happens> — shown by <the log line or command>, or Cause: none because <not a fault>\n"
            "    Edge: `<a risky case>` → <what must happen>, one line each, or Edge: none because <reason>\n"
            "    Depends: `<name>` → used by <places>; still ok because <why>, or Depends: none because <reason>\n"
            "    Read: ARCHITECTURE.md — <the sections you used>; FLOW.md — <the traces you used>\n"
            "    Searched: `<the words this change touches>` → <every file holding them>, or → nothing else\n"
            "    Docs: <the document this change writes>, or Docs unchanged because: <reason>\n"
            "    Traces: <the FLOW.md trace numbers this change touches>, or Traces: none because <reason>",
            f"Edit blocked: the 'What I understood' section of {where} is missing, empty or still the "
            "placeholder. It needs `Asked:`, `Reused:` or `New because:`, `Security:`, `Cause:`, `Edge:`, `Depends:` "
            "(who else uses this and why they still work), `Read:` naming a section of each design document, "
            "`Searched:` naming the words you searched for, and "
            "`Docs:` saying what you wrote there (or "
            "`Docs unchanged because: <reason>`). Write them, then retry. Their English may be uncertain "
            "and a wrong guess costs a whole turn. **Before writing anything new, read the file map** — "
            "`AGENTS.md` names what owns what, and `ARCHITECTURE.md` holds the rules; a helper that "
            "already exists must be found, not re-invented.",
        )

    # **"I looked" must be written down.** Principles 8 and 9 say search first and follow the existing
    # design, and both were prose. Measured: this repository has `el` in 9 files and `showError` in 8,
    # and five copies were missed when one was fixed. The gate cannot judge the reasoning; it can require
    # that a claim exists for the reader to contradict.
    # **The drawing comes first.** Measured: a code edit was allowed while `ARCHITECTURE.md` still held
    # TODO markers, so the first-run hook's drawing could be ignored for ever. This is the step that makes
    # the drawing the first job rather than an optional note.
    template = drawing_is_template(project)
    if template is not None:
        where = f"{project.name}/{hookkit.DOCS}/{template.name}"
        kind, answers = {
            hookkit.FACTS_FILE: ("facts file", "where the truth lives, how a change is released and tested, "
                                               "which file owns what, and what has already broken twice."),
            "FLOW.md": ("flow document", "where a click goes, file by file, and the traces that matter."),
        }.get(template.name, ("drawing", "layout, data, invariants, logging, and the traps already recorded."))
        return hookkit.deny(
            f"`{where}` is still a template. Read the code and fill it in — {answers}"
            " Code changes once it holds real answers.",
            f"Edit blocked: {where} still contains `<!-- TODO:` markers, so the project has no {kind} "
            "to check a change against. This is the first job in a project: read enough of the code to "
            "answer its headings, then delete each marker. Delete any heading you cannot answer from "
            "evidence rather than guessing — a wrong heading is loaded as fact on every turn.",
        )

    # **What was read, not just what was concluded.** Measured: a real session read 104 of 3,231 lines of
    # its design file and never opened its flow file. A `Read:` line naming the sections used is a claim a
    # reader can falsify quickly; an agent skimming cannot produce one by accident.
    #
    # **Every missing plan line is named in one refusal.** Measured on 2026-12-06 across every saved chat: each
    # check below refused alone, so a plan missing three lines cost three refusals — 66 code edits took 3 to 7
    # tries, and 115 of the 121 edits retried after a refusal were byte-identical. Each check keeps its test;
    # `problems` collects their (reader, agent) sentences and the refusal after `Traces:` carries them all.
    where = f"{project.name}/{hookkit.DOCS}/{hookkit.STATE_FILE}"
    problems: list[tuple[str, str]] = []
    claim_text = read_claim(project)
    needed = needs_documents(project, Path(target))
    missing = [name for name in needed if name not in claim_text]
    if missing:
        listed = ", ".join(f"`{name}`" for name in missing)
        problems.append((
            f"`{where}` does not say what you read from {listed}. Add a line naming the sections, e.g. "
            "`Read: ARCHITECTURE.md — invariants 2, 15; logging`.",
            f"Edit blocked: the restatement in {where} has no `Read:` line for {listed}. The project "
            "keeps those documents so a change can be checked against them, and a section named in the "
            "restatement is something the reader can verify in seconds. Write what you took from each "
            "file — invariant numbers, section names, trace numbers — not just that you opened it.",
        ))

    # **Naming the file is not reading it.** Measured: `Read: ARCHITECTURE.md and FLOW.md` was accepted,
    # so the claim cost one line and said nothing about what either document contains. The line must say
    # what was taken from it — a section, an invariant number, a trace. A document with no claim at all is
    # named by the refusal above, not this one.
    unnamed = [name for name in needed
               if name not in missing
               and (not SECTION_CLAIM.search(claim_for_document(claim_text, name))
                    # The skeleton's `<the sections you used>` is a placeholder, not a claim. Measured: the
                    # hint line in every new WORKFLOW.md satisfied the section test by containing a separator.
                    or hookkit.is_skeleton(claim_for_document(claim_text, name)))]
    if unnamed:
        listed = ", ".join(f"`{name}`" for name in unnamed)
        problems.append((
            f"`{where}` names {listed} but not what you read in it. Say the section, e.g. "
            "`Read: ARCHITECTURE.md — invariants 2, 15; logging`.",
            f"Edit blocked: the `Read:` line for {listed} names the file and nothing in it. A document "
            "exists so a change can be checked against what it says; naming it proves only that the name "
            "was typed. Write the sections, invariant numbers or traces you actually used.",
        ))

    # **A claim is checked against what the turn actually did.** Measured in a real session: both design
    # documents were written and then never opened again — zero `Read` calls — while the hooks kept being
    # edited, and every check passed. The restatement said what was read; nothing asked whether it was opened.
    # This does: every document this edit requires must appear in this turn's `Read` (or `Grep`/`Glob`) calls,
    # as recorded by `read-journal.py`.
    # `AGENTS.md` is exempt, because the IDE injects it with no `Read` at all — measured, a session quoted it
    # word for word with zero reads, so requiring one would refuse correct work.
    #
    # `needs_documents()` returns lower-cased *names* (`architecture.md`), while the journal holds full
    # paths — measured: comparing the two refused an edit whose journal plainly held both reads. The
    # name is mapped back to its file here, once.
    #
    unopened = unopened_documents(payload, project, gated)
    if unopened:
        listed = ", ".join(f"`{name}`" for name in unopened)
        problems.append((
            f"Open {listed} in this turn before editing code — nothing in this session shows it was opened.",
            f"Edit blocked: this turn's record holds no `Read` of {listed}, which the `Read:` line in {where} "
            "must name. Read the file (or `Grep` it for the sections you need), then retry. A "
            "restatement copied from memory is exactly the drift those documents exist to prevent — and "
            "this is the check that makes the claim mean something.",
        ))

    opened = [name for name in needed if name not in missing and name not in unnamed and name not in unopened]
    unreached = unreached_sections(project, opened, claim_text, chat)
    if unreached:
        listed = "; ".join(unreached)
        problems.append((
            f"The plan says what it took from these sections, and this turn has not opened them: {listed}.",
            f"Edit blocked: the `Read:` line in {where} names sections this turn has not reached — {listed}. "
            "Grep each heading in its file (or read from the line the search shows), then retry. Reading the "
            "first lines of a document shows its contents, not the section the plan relies on.",
        ))

    # **Rule 8, checked.** After the documents, because a search is aimed by what the design says owns the thing.
    searched = search_claim_problem(project, chat)
    if searched:
        problems.append((
            f"`{where}` {searched}",
            f"Edit blocked: the restatement in {where} {searched} A helper that exists must be found, not "
            "re-invented, and every copy of a rule changes together — measured: a change shipped with two "
            "copies of its instructions unedited, and a search for its own words would have found both.",
        ))

    depends_search = search_claim_problem(project, chat, "depends", allow_none_because=True)
    if depends_search:
        problems.append((
            f"`{where}` {depends_search}",
            f"Edit blocked: the restatement in {where} {depends_search} A change that ignores other callers "
            "breaks or loses behaviour elsewhere — search the name, list who uses it, say why they still work.",
        ))

    # **The document must be updated, not only read.** Measured: with the restatement filled and the work
    # approved, a code edit was allowed and `ARCHITECTURE.md` was never touched — so the drawing kept
    # describing the behaviour that had just changed. A document written to be understood before a change
    # has to hold the change afterwards, or it is a lie nobody notices for months.
    #
    # **Editing the document itself satisfies this.** Measured: once a filled design document became gated,
    # rewriting its `## Modules` section was refused for having no `Docs:` line — but the edit *is* the
    # documentation. The claim exists to prove a document moved with the code; when the edit is to the
    # document, it has moved by definition.
    if gated.name not in design_names and updated_claim(project) == "missing":
        problems.append((
            f"`{where}` does not say what this change writes into the design documents. Add one line: "
            "`Docs: ARCHITECTURE.md — the Chat section, the new rule`, or "
            "`Docs unchanged because: <why nothing there is now wrong>`.",
            f"Edit blocked: the restatement in {where} says what you read but not what you changed in a "
            "document. A design document that keeps describing the old behaviour is worse than none: the "
            "next reader trusts it. Add `Docs: <file> — <what changed>` in this same change, or "
            "`Docs unchanged because: <reason>` when nothing in it is now wrong.",
        ))

    if reused_or_new(project) == "missing":
        problems.append((
            f"`{where}` does not say what already does this job. Add one line to the restatement: "
            "`Reused: <file> `function`` when something exists, or `New because: <why nothing fits>`.",
            f"Edit blocked: the restatement in {where} names no existing code. Before adding anything, "
            "find what already does it — `AGENTS.md` says which file owns what, `ARCHITECTURE.md` holds "
            "the rules. Then write either `Reused: <path> ``<name>``` or `New because: <reason>`. A "
            "second copy of a helper drifts from the first: five of eight `showError` copies were "
            "missed when the other three were fixed.",
        ))

    if not plan_line_stated(project, "security"):
        problems.append((
            f"`{where}` does not say what this change risks. The AI must add a `Security:` line to the plan "
            "and show it to you before you approve.",
            f"Edit blocked: the restatement in {where} has no `Security:` line. Add one that names what the "
            "change exposes and how it is handled — input checked, permission enforced, no secret in code — "
            "or `Security: none because <reason>`. Show the reader the updated plan; a changed plan needs "
            "their `approve` again.",
        ))

    # **A fix names its cause and what showed it.** The reader picked "cause first": a fix guessed from the code
    # passed every other line of the plan. Read with `state_fields`, not `plan_line_stated`, whose substring test
    # finds `cause:` inside `New because:`. Only `shown by` is checked — whether the evidence is right is the
    # reader's to judge; `gate-release.py` then wants a test that failed before the fix.
    causes = [claim for claim in hookkit.state_fields(project, "cause") if not hookkit.is_skeleton(claim)]
    unshown = [claim for claim in causes
               if not claim.lower().startswith("none because") and "shown by" not in claim.lower()]
    if not causes:
        problems.append((
            f"`{where}` does not say what causes the fault. The AI must add a `Cause:` line to the plan and "
            "show it to you before you approve.",
            f"Edit blocked: the restatement in {where} has no `Cause:` line. Add "
            "`Cause: <why the fault happens> — shown by <the log line or command that showed it>`, or "
            "`Cause: none because <this is not a fault — e.g. a new feature>`. Show the reader the updated "
            "plan; a changed plan needs their `approve` again.",
        ))
    elif unshown:
        problems.append((
            f"`{where}` names a cause but not what showed it.",
            f"Edit blocked: `Cause: {unshown[0]}` has no `shown by`. Reproduce the fault, then write "
            "`Cause: <why> — shown by <the log line or command>`. A cause nobody has seen is a guess.",
        ))

    # **The plan names its risky cases, and `gate-release.py` holds the restart until each is tested.**
    # Measured in organization release 211: its AI noted "a re-rendered form after an error may not show
    # Outsider as selected", tested 20 paths where the save works and none where it fails, and the first real
    # save that failed stored a staff record with no login.
    if not plan_line_stated(project, "edge"):
        problems.append((
            f"`{where}` does not name the risky cases this change must survive. The AI must add `Edge:` lines "
            "to the plan and show them to you before you approve.",
            f"Edit blocked: the restatement in {where} has no `Edge:` line. Add one per risky case, the case in "
            "backticks — `Edge: `save fails` → the form keeps what was typed` — thinking of a save that fails, "
            "an empty input, a refused user, the second run; or `Edge: none because <reason>`. A restart waits "
            "until each backticked case appears in a `Tested:` line. Show the reader the updated plan; a changed "
            "plan needs their `approve` again.",
        ))

    # **The plan names who else uses what changes — or says nobody does.** Measured as a reader rule: a
    # change can break or lose behaviour in callers the agent never listed. `Searched:` finds copies of
    # words; `Depends:` forces the side-effect claim. Presence here; backtick names need a Search above.
    if not plan_line_stated(project, "depends"):
        problems.append((
            f"`{where}` does not say what else this change could break or lose. The AI must add a `Depends:` "
            "line to the plan and show it to you before you approve.",
            f"Edit blocked: the restatement in {where} has no `Depends:` line. Add "
            "`Depends: `<name>` → used by <places>; still ok because <why>`, or "
            "`Depends: none because <reason>`. Show the reader the updated plan; a changed plan needs "
            "their `approve` again.",
        ))

    # **The plan names its features, and `gate-release.py` checks their file lists.** A project without FLOW.md
    # never gets here: the "design documents are not all written" refusal above comes first.
    if hookkit.plan_traces(project) is None:
        problems.append((
            f"`{where}` does not say which FLOW.md traces this change touches. The AI must add a `Traces:` line "
            "to the plan and show it to you before you approve.",
            f"Edit blocked: the restatement in {where} has no `Traces:` line. Add `Traces: <the FLOW.md trace "
            "numbers this change touches>` (e.g. `Traces: 1, 16b`), or `Traces: none because <reason>`. A restart "
            "waits until every changed code file is in the `Involved:` line of a named trace. Show the reader the "
            "updated plan; a changed plan needs their `approve` again.",
        ))

    if problems:
        return hookkit.deny("\n\n".join(reader for reader, _ in problems),
                            "\n\n".join(agent for _, agent in problems))

    # **Approval before code, at the edit and not only at the deploy.** Measured: fifteen edits went into
    # one project's file while its state said `Phase: PLAN`, `Approved: no`, because only
    # `gate-release.py` looked at that line and it guards restarts. A document is not code — writing the
    # restatement or the release page is how a plan gets agreed, so those stay free.
    if Path(target).suffix.lower() not in CODE_SUFFIXES:
        return None
    where = f"{project.name}/{hookkit.DOCS}/{hookkit.STATE_FILE}"
    # **No line, or a blank one, is not approval.** Measured on 2026-12-06: a missing or empty `Approved:` line
    # skipped every approval check, and the state file is free to edit — so deleting the line let code through
    # with no `approve`. `first-run.py` writes the line into every state file it creates.
    if approved_value(project) != "yes":
        return hookkit.deny(
            f"{where} does not say `Approved: yes`. Read the plan in it; if you agree, type `approve` in the chat "
            "and the AI will carry on.",
            f"Edit blocked: {where} does not record approval — its `Approved:` line says something else, is "
            "blank, or is missing. Rule 4 says stop for the reader's word before writing code. Show the plan and "
            "ask the reader to type `approve`; after they do, set `Approved: yes` in that file yourself and "
            "retry. Never ask the reader to edit the file.",
        )

    # **The line is the agent's; the record behind it is the hooks'.** The approval this gate trusts is the plan
    # fingerprint and chat that `spend_approval()` kept when the reader's word was used. A plan changed after it
    # is a plan the reader has not seen. **With a chat ID, no fingerprint kept is no approval:** "stop" or
    # "cancel" withdrew it (`remember-prompt.py`), or the line was set without the word. Without a chat ID (an
    # older Cursor) none can be kept per chat, so it still means "cannot tell".
    kept = approved_plan(project)
    try:
        current = plan_fingerprint(hookkit.state_path(project).read_text(errors="replace"))
    except OSError:
        current = kept
    if current != kept and (kept or chat):
        if reader_said_approved(chat):
            spend_approval(project, current, chat)
        elif kept:
            return hookkit.deny(
                f"The plan in {where} changed after you approved it. The AI must show you what changed "
                "and wait for `approve` again.",
                f"Edit blocked: the restatement in {where} is not the one the reader approved (plan "
                f"{kept}, now {current}). Show the reader what changed in the plan, in plain words, and "
                "ask them to type `approve`; then retry. Filling in `Read:`, `Searched:`, `Docs:`, "
                "`Tested:` or `Log:` does not count as a change.",
            )
        else:
            hookkit.record("approval", f"none on record: {project.name}, edit from chat {chat}")
            return hookkit.deny(
                f"No approval is on record for the plan in {where} — none was given in this chat, or you took it "
                "back. The AI must show you the plan and wait for `approve`.",
                f"Edit blocked: `Approved: yes` in {where} has no approval behind it — the reader's word was never "
                "used on this plan in this chat, or they withdrew it with `stop`, `cancel` or `not approved`. Show "
                "the reader the plan in plain words and ask them to type `approve`; then retry.",
            )

    # **An approval covers the chat it was typed in.** Measured in `firewall`: it releases without a
    # restart, so nothing reset `Approved: yes`, and a new chat three days later could edit code on the
    # old plan. An approval kept before this check has no chat, so it no longer counts either. A payload
    # with no chat (an older Cursor) cannot be compared and passes, as before.
    kept_chat = approved_chat(project)
    if chat and kept_chat != chat:
        if reader_said_approved(chat):
            spend_approval(project, current, chat)
        else:
            hookkit.record("approval", f"other chat: {project.name} approved in chat "
                                       f"{kept_chat or '(none kept)'}, edit from chat {chat}")
            return hookkit.deny(
                f"The approval in {where} was given in another chat. The AI must show you the plan here "
                "and wait for `approve` again.",
                f"Edit blocked: `Approved: yes` in {where} was given in another chat, and an approval "
                "covers only the chat the reader typed it in. Show the reader the plan in "
                "`## What I understood`, in plain words — rewrite it first if this is a new task — and ask "
                "them to type `approve`; then retry. Never ask the reader to edit the file.",
            )

    # A shell write's `\n` inside a string is a line break in the file it writes, so it is judged as one: written
    # as two characters, `except …:\n    pass` slipped past rule 7 (a copy of airouter, 2026-12-11).
    texts = ("", command.replace("\\n", "\n")) if command is not None else edit_texts(payload, gated)
    return refuse_code_rule_breaks(gated, *texts) if texts is not None else None


if __name__ == "__main__":
    sys.exit(main())
