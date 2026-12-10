#!/usr/bin/env python3
"""Run this kit's Cursor hooks for Qwen Code, so either agent meets the same gates.

**Why this exists.** The kit is a set of Cursor hooks, and Qwen Code runs none of them. Measured on 2026-12-09:
a top-level `QWEN.md` let Qwen read the documents, and nothing refused it a code edit without an approved plan.
Qwen Code 0.29.7 has hooks of its own, but its events, tool names and answers differ from Cursor's. This one
script is the only hook Qwen runs: it turns each Qwen event into the Cursor event the kit already reads, runs
exactly the entries `.cursor/hooks.json` lists for that event, and answers in Qwen's form. Every other hook stays
as it is, and `hooks.json` stays the one list of what runs when.

**What Qwen sends, measured with a recording hook in /tmp:** `session_id`, `cwd`, `hook_event_name`, and for a
tool `tool_name` with `tool_input` — `run_shell_command` {command}, `edit` {file_path, old_string, new_string},
`write_file` {file_path, content}, `read_file` {file_path, offset, limit}, `grep_search` {pattern, path}. A shell
command that exits non-zero still arrives as `PostToolUse`; a command a hook refused arrives as nothing at all.
`read_file`'s `offset` counts from 0: offset 5, limit 3 returned lines 6–8. `Stop` carries the reply as
`last_assistant_message`.

**What Qwen obeys, measured:** `hookSpecificOutput.permissionDecision` `deny` blocks the tool and the agent quotes
the reason. `allow` is never sent: it would skip Qwen's own permission prompt, which the kit has no business
overriding. `ask` in a `qwen -p` run came back as a refusal.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import hookkit

# Qwen's tool names, as Cursor calls the same tool. A tool not listed keeps its own name, so no kit entry matches it.
TOOL_NAMES = {
    "run_shell_command": "Shell",
    "write_file": "Write",
    "edit": "StrReplace",
    "read_file": "Read",
    "grep_search": "Grep",
    "glob": "Glob",
}
SHELL_EVENTS = {"beforeShellExecution", "afterShellExecution"}
CONFIG = hookkit.ROOT / ".cursor" / "hooks.json"


def number(value: object) -> int | None:
    """A whole number Qwen sent as a number or as text, else None.

    Measured in organization's chat 0a005996 on 2026-12-11: `read_file` arrived with `"offset": "884"`, and a
    text offset read as none — the read was judged from line 1.
    """
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.strip().isdigit():
        return int(value.strip())
    return None


def read_slice(file_path: str, offset: object, limit: object) -> str | None:
    """The text `read_file` returns for these arguments, which Cursor hands `beforeReadFile` as `content`."""
    try:
        lines = Path(file_path).read_text(errors="replace").splitlines(keepends=True)
    except (OSError, ValueError):
        return None
    start = max(number(offset) or 0, 0)
    count = number(limit)
    end = start + count if count is not None and count > 0 else len(lines)
    return "".join(lines[start:end])


def cursor_read_input(tool_input: dict) -> dict:
    """`read_file`'s input with Cursor's line numbering: Qwen's `offset` counts from 0, Cursor's from 1."""
    offset, limit = number(tool_input.get("offset")), number(tool_input.get("limit"))
    converted = {key: value for key, value in tool_input.items() if key not in ("offset", "limit")}
    if offset is not None:
        converted["offset"] = offset + 1
    if limit is not None:
        converted["limit"] = limit
    return converted


def reader_words(transcript_path: object) -> str:
    """The reader's last message in Qwen's chat record — the nudge's `reader_words`, since it cannot read this format."""
    if not isinstance(transcript_path, str) or not transcript_path:
        return ""
    words = ""
    try:
        with open(transcript_path, errors="replace") as handle:
            for line in handle:
                try:
                    record = json.loads(line)
                except ValueError:
                    continue
                if record.get("type") != "user" or record.get("provenance") != "real_user":
                    continue
                parts = (record.get("message") or {}).get("parts") or []
                words = "\n".join(part.get("text", "") for part in parts if isinstance(part, dict))
    except OSError:
        return ""
    return words


def cursor_calls(payload: dict) -> list[tuple[str, dict]]:
    """The Cursor events, each with its payload, that one Qwen event stands for."""
    event = payload.get("hook_event_name")
    cwd = payload.get("cwd") if isinstance(payload.get("cwd"), str) else str(hookkit.ROOT)
    base = {
        "conversation_id": payload.get("session_id"),
        "generation_id": payload.get("prompt_id"),
        "workspace_roots": [cwd],
        "cwd": cwd,
    }
    # **The host's approval mode travels with every call.** Measured in organization on 2026-12-09: Qwen answered
    # its own restart question in 9 seconds (21:47:41 -> 21:47:50) and again in 16 (01:34:16 -> 01:34:32), with no
    # message from the reader, because its `auto` mode reviews a tool permission itself. Qwen sends
    # `permission_mode` on every event; Cursor sends none, so only a Qwen call carries it and the release gate can
    # tell a question a person will see from one the host answers.
    if isinstance(payload.get("permission_mode"), str):
        base["permission_mode"] = payload["permission_mode"]
    tool = TOOL_NAMES.get(str(payload.get("tool_name")), str(payload.get("tool_name")))
    tool_input = payload.get("tool_input") if isinstance(payload.get("tool_input"), dict) else {}
    command = tool_input.get("command")

    if event == "SessionStart":
        return [("sessionStart", base)]
    if event == "UserPromptSubmit":
        return [("beforeSubmitPrompt", {**base, "prompt": payload.get("prompt")})]
    if event == "PreToolUse" and tool == "Shell":
        return [("beforeShellExecution", {**base, "command": command})]
    if event == "PreToolUse" and tool == "Read":
        path = tool_input.get("file_path")
        content = read_slice(path, tool_input.get("offset"), tool_input.get("limit")) if isinstance(path, str) else None
        if content is None:
            return []
        return [("beforeReadFile", {**base, "tool_name": tool, "file_path": path, "content": content})]
    if event == "PreToolUse":
        return [("preToolUse", {**base, "tool_name": tool, "tool_input": tool_input})]
    if event == "PostToolUse":
        journaled = cursor_read_input(tool_input) if tool == "Read" else tool_input
        calls = [("postToolUse", {**base, "tool_name": tool, "tool_input": journaled})]
        if tool == "Shell":
            output = str(payload.get("tool_response", ""))
            calls.append(("afterShellExecution", {**base, "command": command, "output": output}))
        return calls
    if event == "PostToolUseFailure":
        return [("postToolUseFailure", {**base, "tool_name": tool, "tool_input": tool_input, "failure_type": "error"})]
    if event == "Stop":
        text = payload.get("last_assistant_message") or ""
        return [("afterAgentResponse", {**base, "text": text}),
                ("stop", {**base, "text": text, "reader_words": reader_words(payload.get("transcript_path"))})]
    return []


def entries_for(event: str, call: dict) -> list[dict]:
    """The `hooks.json` entries Cursor would run for this call: a shell event matches its command, a tool event
    its tool name; an unreadable matcher matches, as in Cursor."""
    try:
        config = json.loads(CONFIG.read_text())
    except (OSError, ValueError):
        return []
    subject = str(call.get("command") if event in SHELL_EVENTS else call.get("tool_name") or "")
    found: list[dict] = []
    for entry in config.get("hooks", {}).get(event, []):
        if not isinstance(entry, dict) or not isinstance(entry.get("command"), str):
            continue
        matcher = entry.get("matcher") or "*"
        try:
            matches = matcher == "*" or re.search(matcher, subject) is not None
        except re.error:
            matches = True
        if matches:
            found.append(entry)
    return found


def run(entry: dict, event: str, call: dict) -> dict:
    """One hook's answer. A crash, a timeout or garbage is a refusal when the entry fails closed, else nothing."""
    command = entry["command"]
    timeout = int(entry.get("timeout", 10))
    # **Why it failed is written down.** Measured in organization on 2026-12-11 03:23:38: the log said only
    # "failed", and the cause — a crash on `**` in the command text — took a replay to find. The last line of the
    # hook's error output names it; the payload is never logged.
    try:
        done = subprocess.run(command, shell=True, cwd=hookkit.ROOT, input=json.dumps({**call, "hook_event_name": event}),
                              capture_output=True, text=True, timeout=timeout)
        lines = [line for line in done.stdout.splitlines() if line.strip()]
        answer = json.loads(lines[-1]) if lines else {}
        if done.returncode == 0 and isinstance(answer, dict):
            return answer
        errors = [line.strip() for line in done.stderr.splitlines() if line.strip()]
        reason = f"exit {done.returncode}: {errors[-1] if errors else 'no error output'}"
    except subprocess.TimeoutExpired:
        reason = f"no answer within {timeout} s"
    except ValueError as error:
        reason = f"unreadable answer: {error}"
    except OSError as error:
        reason = f"could not start: {error}"
    hookkit.record("failed", f"{command} on {event} under Qwen — {reason[:300]}")
    if entry.get("failClosed"):
        return {"permission": "deny", "user_message": f"The guard {command} failed, so the action was refused.",
                "agent_message": f"Refused: the guard {command} failed under Qwen, and it fails closed."}
    return {}


def qwen_answer(event: str, answers: list[dict]) -> dict:
    """The answers of every hook run, in Qwen's form: a refusal beats a question, and notes are joined."""
    denied = next((a for a in answers if a.get("permission") == "deny"), None)
    asked = next((a for a in answers if a.get("permission") == "ask"), None)
    notes = [a["additional_context"] for a in answers if isinstance(a.get("additional_context"), str)]
    specific: dict[str, str] = {"hookEventName": event}
    if event == "PreToolUse" and denied:
        specific["permissionDecision"] = "deny"
        specific["permissionDecisionReason"] = str(denied.get("agent_message") or denied.get("user_message"))
    elif event == "PreToolUse" and asked:
        specific["permissionDecision"] = "ask"
        specific["permissionDecisionReason"] = str(asked.get("user_message") or asked.get("agent_message"))
    if event == "UserPromptSubmit" and any(a.get("continue") is False for a in answers):
        return {"decision": "block", "reason": "The kit refused this message."}
    if notes and event in ("SessionStart", "UserPromptSubmit", "PostToolUse"):
        specific["additionalContext"] = "\n\n".join(notes)
    return {"hookSpecificOutput": specific} if len(specific) > 1 else {}


def main() -> int:
    payload = hookkit.read_payload()
    event = str(payload.get("hook_event_name"))
    answers = [run(entry, cursor_event, call)
               for cursor_event, call in cursor_calls(payload)
               for entry in entries_for(cursor_event, call)]
    print(json.dumps(qwen_answer(event, answers)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
