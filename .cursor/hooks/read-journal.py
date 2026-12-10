#!/usr/bin/env python3
"""Record what this turn actually did, so the gates can check a claim instead of trusting it.

**Why this exists.** `gate-understanding.py` verifies that the documents named in `Read:` were opened, and
`nudge-reply.py` verifies that a reply claiming a check actually ran a `Shell` command. Both read the
session transcript. Measured on a live session: the transcript is 5,917,500 bytes and its size did not
change across eight samples over 24 seconds — **it is written when the turn ends, not as tools run.**

So during the turn that matters, the transcript holds none of that turn's tool calls:

    read_paths_this_turn() on a live turn            -> 0 paths
    opened_this_turn(WORKFLOW.md), read twice        -> False

The gate therefore refused work whose reads were plainly in front of it, and the only way past was to
restart the session — which is the friction the kit exists to remove.

**A nudge made it worse, and that is the second reason.** A hook's own complaint is delivered as a `user`
record, and both readers stop at the first `user` record to find the turn's start. One nudge after a read
erased it:

    read, no nudge        -> {'.../ARCHITECTURE.md'}
    read, one nudge after -> set()      # the read is gone

This hook records each tool call as it completes, so the evidence survives both the flush delay and the
nudge. `postToolUse` is the event for it: it fires after every tool and is not a permission step, unlike
`beforeReadFile`, where `gate-understanding.py` allows or refuses a read that starts mid-document.

**It never blocks anything.** It runs after the tool has already succeeded, and every failure is
swallowed — a journal that cannot be written must not fail a turn that did its work.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import hookkit

# The journal sits beside the hooks, like `.last-prompt.json` and `.approval.json`, so each project's copy
# records only its own work. The path itself lives in `hookkit`, which is what reads it back.
# **The three tools whose evidence the gates ask for.** `Read`, `Grep` and `Glob` all prove a document was
# looked at, which is what `opened_this_turn` accepts; `Shell` proves a command ran, which is what the
# reply checker asks. A `Grep` also writes a `Search` line, for the `Searched:` claim. An edit is recorded
# because it moves a document's lines: the read gate stops trusting line numbers seen before it. Any other
# tool is not recorded: a journal of everything is a journal nobody reads.
RECORDED = {"Read", "Grep", "Glob", "Shell", "Write", "StrReplace", "Edit", "Delete"}


def detail(payload: dict) -> str:
    """The path or command a tool call worked on, for the reader to recognise later.

    **A `Grep` pattern is not a path, and recording it as one was a bypass.** Measured: a `Grep` whose
    *pattern* was `ARCHITECTURE.md` — no path at all — was recorded as `Grep\tARCHITECTURE.md`, and the gate
    read that as "the drawing was opened". A `Glob` pattern was the same. Only the fields that name a file
    are recorded now: `path`/`file_path` for the file tools, `command` for `Shell`.

    **The whole command, never its first 400 characters.** Measured in organization: a command that checked
    versions first put `install.sh --force` past character 400, the journal kept the cut line, and the reply
    checker said the update had not run, so the agent ran it twice. The journal is emptied at every reader
    message, so a long line lives one turn.
    """
    tool_input = payload.get("tool_input")
    if not isinstance(tool_input, dict):
        return ""
    for key in ("path", "file_path", "command"):
        value = tool_input.get(key)
        if isinstance(value, str) and value:
            return value.replace("\t", " ").replace("\n", " ")
    return ""


def main() -> int:
    payload = hookkit.read_payload()
    tool = hookkit.tool_name(payload)
    if tool not in RECORDED:
        return hookkit.allow()
    # **A command that fails still ran.** Measured on 2026-12-09: `rg` with no match exits 1, Cursor sent no
    # `postToolUse`, and nothing was journaled — so `Searched: x → nothing` could not pass, and a failing command
    # that wrote code was never measured. Cursor sends `postToolUseFailure` instead; a command a hook refused
    # (`permission_denied`) never ran, so it proves no search and wrote nothing.
    if payload.get("hook_event_name") == "postToolUseFailure" and payload.get("failure_type") == "permission_denied":
        return hookkit.allow()

    # One line per call: the chat, which tool, and what it touched. Tab-separated because a path may hold spaces
    # but not a tab, so the fields stay readable without escaping. No timestamp: the file **is** the turn, and
    # `remember-prompt.py` empties the chat's lines when the reader prompts — a clock comparison would be a
    # second, drifting notion of when a turn began.
    chat = hookkit.conversation(payload)
    hookkit.journal_line(chat, tool, detail(payload))
    # **What a `Grep` looked for gets its own line, named `Search`.** The `Searched:` claim needs the pattern,
    # and recording it as the `Grep` detail is the bypass `detail()` closed. No gate counts a `Search` line as
    # a file opened or a command run, so the pattern proves a search and nothing else.
    tool_input = payload.get("tool_input")
    pattern = tool_input.get("pattern") if isinstance(tool_input, dict) else None
    if tool == "Grep" and isinstance(pattern, str) and pattern:
        hookkit.journal_line(chat, "Search", pattern.replace("\t", " ").replace("\n", " "))
    if tool == "Shell":
        record_code_written_by_shell(chat)
    # Cursor reads no answer to `postToolUseFailure`: a note handed over here would be marked sent and never arrive.
    if payload.get("hook_event_name") == "postToolUseFailure":
        return hookkit.allow()
    told = [note for note in (reply_note_for_agent(chat), kit_note_for_agent(chat), shown_note_for_agent(chat),
                              code_first_note_for_agent(chat), release_note_for_agent(chat),
                              release_held_for_agent(chat)) if note]
    if told:
        print(json.dumps({"permission": "allow", "additional_context": "\n\n".join(told)}))
        return 0
    return hookkit.allow()


def reply_note_for_agent(chat: str | None) -> str:
    """The reply checker's note about this chat's previous reply, once; otherwise ""."""
    note = hookkit.pending_reply_note(chat)
    if note:
        hookkit.journal_line(chat, "ReplyNoteSent", "")
    return note


def kit_note_for_agent(chat: str | None) -> str:
    """Once per turn, a journaled `KitNote` worded for the agent; otherwise "".

    **Before the reply, not after it.** Measured in organization release 227: the agent heard of the note only
    from `nudge-reply.py`, after it had replied, so every such release cost the reader a correction turn.
    `postToolUse`'s `additional_context` is injected after the tool result, while the agent is still working.
    If Cursor runs this before the release's after-run writes `KitNote`, the next recorded call sends it.
    Reload alarms from `install.sh` (via `first-run.claim_reload_alarm`) use the same hand-over.
    """
    entries = hookkit.journal_entries(chat) or []
    notes = [detail_text for tool, detail_text in entries if tool == "KitNote"]
    if not notes or any(tool == "KitNoteSent" for tool, _ in entries):
        return ""
    hookkit.journal_line(chat, "KitNoteSent", "")
    note = notes[-1]
    found = note.split(" — ")[0]
    if "restart the agent" in note.lower() or "new chat" in note.lower():
        return (f"{found}. End your reply's `What you do next:` with the line "
                "`- restart the agent or open a new chat` — the open chat still holds the old rules.")
    return (f"{found}. End your reply's `What you do next:` with the line `- type update projecthook` — "
            "the reader updates the kit; do not run the update yourself.")


def release_held_for_agent(chat: str | None) -> str:
    """The newest `ReleaseHeld` from `gate-release.py` not yet handed over, worded for the agent; otherwise "".

    **The restart's own output says nothing.** Measured in organization release 288: `systemctl restart` printed
    nothing and exited 0 while the app crashed on start; the agent found it only because it chose to read the log.
    Each held restart is told once — a second failed retry is a new line, so it is told again.
    """
    entries = hookkit.journal_entries(chat) or []
    held = [index for index, (tool, _) in enumerate(entries) if tool == "ReleaseHeld"]
    sent = [index for index, (tool, _) in enumerate(entries) if tool == "ReleaseHeldSent"]
    if not held or (sent and sent[-1] > held[-1]):
        return ""
    hookkit.journal_line(chat, "ReleaseHeldSent", "")
    return (f"The restart ran, but {entries[held[-1]][1]} — the app is down and the release is NOT recorded. "
            "Read the unit's log (`journalctl -u <unit>`), fix the cause, then restart again; do not report it "
            "as released.")


EDIT_TOOLS = {"Write", "StrReplace", "Edit"}
RELEASE_NOTE = ("This approved change ends with its release in this turn: commit with "
                "`python3 .cursor/hooks/svn.py commit` and deploy, then the Released block. Do not hand the commit or "
                "the deploy to the reader. Stop early only for something only the reader can give, and say what.")


def release_note_for_agent(chat: str | None) -> str:
    """Once per turn, after a code edit in an approved project, the reminder that the turn ends with the release.

    **The release gate forces the commit, but only once a release starts.** Measured in organization on
    2026-12-07: approve at 17:57, code done, a reply with no release attempt; at 18:01, after the reader asked
    "have you deploy and release?", the gate refused once for SVN, and r160 shipped at 18:02. Said here, while the
    agent still works — a note from `nudge-reply.py` would arrive after the reader had read the reply.
    """
    entries = hookkit.journal_entries(chat) or []
    if any(tool == "ReleaseNoteSent" for tool, _ in entries):
        return ""
    for tool, detail_text in entries:
        if tool not in EDIT_TOOLS:
            continue
        path = Path(detail_text)
        if path.suffix.lower() not in hookkit.CODE_SCAN_SUFFIXES or ".cursor" in path.parts:
            continue
        project = hookkit.owning_project(path)
        if project is None:
            continue
        word = hookkit.read_state(project).get("approved", "").lower().split()
        if word and word[0] == "yes":
            hookkit.journal_line(chat, "ReleaseNoteSent", "")
            return RELEASE_NOTE
    return ""


CODE_FIRST_NOTE = ("You opened code ({name}) before the design documents of {project} this turn. Before you decide a cause "
                   "or a fix, open the design document's `## Contents` and the section for this part, its FLOW.md "
                   "trace, and for a fault the log for that time — the rules' \"Which document answers which "
                   "question\" table.")


def code_first_note_for_agent(chat: str | None) -> str:
    """Once per turn, when this chat read a project's code before its drawing or FLOW.md, the note to read them first.

    **The plan file is not the design.** `WORKFLOW.md`, `CHANGELOG.md` or `AGENTS.md` alone do not count: the reader
    asked "architechure no need to search?" — 6 of 179 Cursor turns that opened a document first opened only those.

    **The gates come too late for the reading order.** They fire at the plan write and the code edit, so documents
    opened after the cause is decided still pass. Measured on 2026-12-10 over every saved chat: of 390 Cursor turns
    that read code, 213 read it before any document (99 never opened one); Qwen 11 of 19. Organization's link bug:
    24 calls on code and the database, the fix chosen, then the documents — while its own reasoning quoted the rule.
    """
    entries = hookkit.journal_entries(chat) or []
    if any(tool == "CodeFirstNoteSent" for tool, _ in entries):
        return ""
    # One project's design does not cover another's code: a chat may work in two projects in one turn.
    designed: set[Path] = set()
    for tool, detail_text in entries:
        if tool not in {"Read", "Grep"}:
            continue
        path = Path(detail_text)
        design = path.name in hookkit.DESIGN_DOCS or (tool == "Grep" and path.name == "docs")
        if ".cursor" in path.parts and design:
            owner = hookkit.owning_project(path)
            if owner is not None:
                designed.add(owner)
            continue
        if tool != "Read" or path.suffix.lower() not in hookkit.CODE_SCAN_SUFFIXES or ".cursor" in path.parts:
            continue
        project = hookkit.owning_project(path)
        if project is None or project in designed:
            continue
        hookkit.journal_line(chat, "CodeFirstNoteSent", "")
        hookkit.record("code-first", f"{project.name}: {path} read before its design documents this turn")
        return CODE_FIRST_NOTE.format(name=path.name, project=project.name)
    return ""


def shown_note_for_agent(chat: str | None) -> str:
    """The notes `gate-understanding.py` journaled for a document a shell command printed unsearched, once; else ""."""
    entries = hookkit.journal_entries(chat) or []
    sent = max((index for index, (tool, _) in enumerate(entries) if tool == "ShellShowedSent"), default=-1)
    notes = [detail_text for tool, detail_text in entries[sent + 1:] if tool == "ShellShowed"]
    if not notes:
        return ""
    hookkit.journal_line(chat, "ShellShowedSent", "")
    return "\n".join(notes)


def record_code_written_by_shell(chat: str | None) -> None:
    """Journal each code file changed since this shell command started, in a project that is not approved.

    **Measured, not parsed.** `gate-understanding.py` reads a command's text, and a file name built from pieces
    walks past any text check. A file's modification time cannot be worded around. `nudge-reply.py` then asks
    the reply to name each `ShellWrote` file to the reader.

    **Since this command, not since the turn's first.** Measured in organization: code edited with the editor
    after `approve`, then a release that reset the plan, then one more shell call — and both edited files were
    journaled as shell writes. The latest `ShellStart` is this command's; two commands running at once can
    hide the earlier one's late write, which is the known limit.
    """
    entries = hookkit.journal_entries(chat) or []
    starts: list[float] = []
    for tool, detail_text in entries:
        if tool == "ShellStart":
            try:
                starts.append(float(detail_text))
            except ValueError:
                continue
    if not starts:
        return
    already = {detail_text for tool, detail_text in entries if tool == "ShellWrote"}
    root = hookkit.ROOT
    projects = [root] if hookkit.governed(root) else [p for p in root.iterdir() if p.is_dir() and hookkit.governed(p)]
    for project in projects:
        word = hookkit.read_state(project).get("approved", "").lower().split()
        if word and word[0] == "yes":
            continue
        for path in hookkit.code_changed_since(project, starts[-1]):
            if str(path) in already:
                continue
            hookkit.journal_line(chat, "ShellWrote", str(path))
            hookkit.record("shell-wrote", f"{path} changed by a shell command while {project.name} has no approved plan")


if __name__ == "__main__":
    sys.exit(main())
