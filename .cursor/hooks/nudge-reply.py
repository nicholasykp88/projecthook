#!/usr/bin/env python3
"""Nudge the agent when a reply breaks the replying rules.

**What this can and cannot do.** `stop` receives the finished reply and nothing else, so this is a
nudge after the fact — the reply has already been shown. It asks for a correction in the same
breath, which is better than the reader having to point it out.

The rules it enforces, all from `.cursor/rules/rules.mdc`:

1. **TLDR first** — the reply must start with TLDR. While setup is unfinished (`hookkit.setup_warning`), the
   reply opens with the `⚠ SETUP NOT FINISHED:` lines instead, and the TLDR follows them.
2. **Short** — over `MAX_LINES` and it is a wall of text, which is the reader's standing complaint.
3. **No unverified claim** — a reply that says it verified something, in a turn that ran no command.
4. **English** — a reply whose prose is mostly Chinese (`CHINESE_SHARE`).

**Two checks were deleted in `2026-11-25.44`, and this is why.** The ambiguous-prompt check fired on 89 of a
reader's 169 prompts, was silenced to the log, and then decided nothing; the non-English check fired 4 times
in every saved session, because it called **one** Chinese character a violation — a Word Wise gloss, a quoted
log. A check that is wrong most of the time, or almost never fires, costs more than it catches. The English
check of `2026-11-25.71` judges the share, not the presence, for that reason.
"""

from __future__ import annotations

import json
import os
import re
import sys

import hookkit

MAX_LINES = 70
# **Why 70 and not 45, measured on 52 real replies from one project.** At 45, ten replies were refused —
# 19% — and four of those were 46 to 50 lines, answers that had to show a fix, a test result and a caveat.
# At 70, six are refused (11%) and every one is genuinely long: 78, 81, 83, 99, 137, 339 lines. The 45
# figure was enforcing tidiness rather than readability, and the cost was two turns per false refusal — the
# complaint, then a rewrite that was also 50 lines.
# How far back to look in the transcript for the reply: start at 64 KB and grow. A turn's final
# reply is at the end of the file, and the hook must not load 34 MB to find it.
TAIL_START = 64 * 1024
TAIL_MAX = 4 * 1024 * 1024

# **The journal check is gone, and this note is why.** It fired whenever a reply held a time phrase ("an hour
# ago", "just now") near a fault word. Measured on 417 real replies across two projects: it fired 24 times,
# and eight of the nine remaining after the word list was tightened were the agent describing its own work —
# `I measured two gaps just now`, `every bug yesterday was caught by you`. It never once fired on a real bug
# report, because a reader describes a symptom ("it turned orange", "the keyboard slides down") rather than a
# clock. A rule that cannot tell the reader's fault from the agent's analysis costs a turn every time and
# teaches people to ignore the nudge. Principle 7 still says to read the log; what was wrong was guessing
# from a time word that the log mattered.


# **A reply is English unless Chinese is a real share of its prose.** Measured on 11,488 saved replies: 141 had
# Chinese as 20% or more of the letters outside code, and all were Chinese replies; English replies carrying a
# Word Wise gloss stay under 2%. Code — fenced or in backticks — is left out, since quoted logs may be Chinese.
CHINESE = re.compile(r"[\u4e00-\u9fff]")
LETTER = re.compile(r"[A-Za-z\u4e00-\u9fff]")
CODE = re.compile(r"```.*?```|`[^`\n]*`", re.S)
CHINESE_SHARE = 0.20


def mostly_chinese(text: str) -> bool:
    prose = CODE.sub("", text)
    letters = len(LETTER.findall(prose))
    return letters > 0 and len(CHINESE.findall(prose)) / letters >= CHINESE_SHARE


def reply_text(payload: dict) -> str:
    """The finished reply, whatever the payload calls it."""
    for key in ("response", "text", "message", "content", "output", "agent_response"):
        value = payload.get(key)
        if isinstance(value, str) and value.strip():
            return value
    for holder in ("final_message", "last_message", "data"):
        value = payload.get(holder)
        if isinstance(value, dict):
            found = reply_text(value)
            if found:
                return found
    return ""


CLAIM_VERIFIED = re.compile(
    r"(\b\d+\s+passed\b|\b0\s+failed\b|\b0\s+(?:mismatches|failures|drift)\b|\ball\s+pass(?:ed)?\b"
    r"|\bi\s+(?:verified|confirmed|measured|checked)\b"
    r"|\bverified\s+(?:it|that|the|all|everything)\b"
    # **`confirmed the <something>` is a report, not a claim to have checked the work.** Measured on a real
    # reply: "they finished successfully and only confirmed what I already reported: the transcript stayed at
    # 84 records" was nudged. The subject of `confirmed` there is a background job, and the sentence reports
    # its output — the opposite of claiming a check. `confirmed it` and `confirmed that` still fire, because
    # those point back at the work itself; a determiner does not.
    r"|\bconfirmed\s+(?:it|that)\b"
    r"|\bno\s+(?:failures|mismatches|drift)\b)",
    re.I,
)

# **A denial is not a claim.** Measured on 2026-11-28: "these numbers are my rough feeling, not something I
# measured" was nudged as a claim of verification, and so was the correction, because Cursor stores the
# agent's reasoning inside the same record as the reply. Only the three words before a claim, within its own
# clause, are read: "I did not see the log, but I verified it" is still a claim.
DENIAL = re.compile(r"\b(?:not|no|never|nothing|without)\b|n['’]t\b", re.I)


def denied(text: str, start: int) -> bool:
    """Whether the claim starting at `start` is negated by one of the three words before it in its clause."""
    clause = re.split(r"[.,;:!?\n]", text[:start])[-1]
    return bool(DENIAL.search(" ".join(clause.split()[-3:])))


def claims_unverified_check(text: str, payload: dict) -> bool:
    """Whether the reply claims a verification this turn never performed.

    **Why this exists, in the agent's own record.** In one session: "0 mismatches" was reported before the
    prose line counts had ever been compared; a changelog was described as written before it existed; five
    hook files changed and "232 passed" was reported while the blueprint describing them was left stale. Each
    was a claim about *what had been done*, and the transcript records what was done — a `Shell` call, a
    `Read`, a `Write` — so the claim is checkable.

    **Deliberately narrow, because a false accusation is worse than a missed one.** It fires only when the
    reply makes an explicit claim of verification — `verified`, `confirmed`, `measured`, `N passed`,
    `0 failed`, `all pass`, `checked and clean` — and the turn contains **no** `Shell` call at all. A turn
    that ran anything can have run the check; one that ran nothing cannot have verified anything.

    It cannot judge whether the command that ran was the right one. That is the honest limit: it catches the
    reply written from memory, which is the failure that actually happened.
    """
    if not text:
        return False
    claim = next((found for found in CLAIM_VERIFIED.finditer(text) if not denied(text, found.start())), None)
    if not claim:
        return False
    path = payload.get("transcript_path")
    ran = ran_any_command(path if isinstance(path, str) else "")
    if ran is None:
        return False  # cannot tell — never accuse on a transcript we could not read
    return not ran


# **A claim of verification, not a use of the word.** Measured: matching `verified` alone fired on
# "the gate verifies the read" — a description, not a claim. These forms all say *what this turn did*:
# a number that passed, or a past-tense first person that measured something.
def ran_any_command(path: str) -> bool | None:
    """Whether this turn ran a `Shell` command. `None` when that cannot be told.

    **The journal answers this, and the transcript cannot.** Measured: the transcript is written when a turn
    ends, so during the turn it does not yet hold that turn's `Shell` calls — this hook could accuse a reply of
    claiming a check while the command it had just run was simply not yet on disk. `read-journal.py` writes as
    each call completes, so it knows. `path` is kept for the callers that still pass one; nothing here reads it.
    """
    journaled = hookkit.journal_entries()
    if journaled is None:
        return None
    return any(tool == "Shell" for tool, _ in journaled)


def reply_from_transcript(path: str) -> str:
    """The last reply text from the session transcript, or "" when it cannot be read.

    **This is the only way the rules ever see a real reply.** The `stop` payload carries no text —
    its keys are ids, token counts and a `transcript_path` — so `reply_text()` returns "" for every
    genuine payload and the script used to exit before checking anything. Measured on this machine:
    323 of 349 logged payloads yielded no text, and only the 26 synthetic ones ever reached a rule.

    The transcript is newline-delimited JSON, one record per line, as:
    ``{"role": "assistant", "message": {"content": [{"type": "text", "text": "…"}, …]}}``.
    A turn ends with ``{"type": "turn_ended", "status": "success"}``, and **the reply is the
    assistant record immediately before that marker** — not simply the last assistant line.

    That distinction is not academic. An assistant record holds the words written *before* its tool
    calls as well as the final answer, so taking the last assistant line picks up working notes:
    measured, it returned "Let me look at the hooks before answering…" instead of the reply. Reading
    from `turn_ended` is what makes this the answer the reader actually saw.

    Read from the end, never the whole file: this transcript is 34 MB and the hook runs on every
    stop. The window grows from `TAIL_START` to `TAIL_MAX` and then gives up — a reply far enough
    back is not the reply that was just shown.
    """
    if not path:
        return ""
    window = TAIL_START
    while window <= TAIL_MAX:
        try:
            with open(path, "rb") as handle:
                handle.seek(0, os.SEEK_END)
                size = handle.tell()
                start = max(0, size - window)
                handle.seek(start)
                chunk = handle.read()
        except OSError:
            return ""
        lines = chunk.split(b"\n")
        # The first line is almost always a fragment of a longer line; dropping it keeps a partial
        # JSON object from being parsed as a broken message.
        if start > 0:
            lines = lines[1:]
        # Only look once a `turn_ended` has been passed, so a reply from an earlier turn cannot be
        # mistaken for this one. Track that separately, because a transcript whose marker is not
        # written yet would otherwise look empty and leave the rules unenforced again.
        ended = False
        fallback = ""
        for raw in reversed(lines):
            if not raw.strip():
                continue
            try:
                record = json.loads(raw)
            except ValueError:
                continue
            if not isinstance(record, dict):
                continue
            if record.get("type") == "turn_ended":
                ended = True
                continue
            if record.get("role") == "user":
                # A user record starts the current turn. Once the scan reaches it without a
                # `turn_ended`, the assistant text collected so far belongs to THIS turn and the
                # ones beyond it are an earlier turn's — measured: without this, a clean reply was
                # nudged for the Chinese reply of the turn before it.
                return fallback
            if record.get("role") != "assistant":
                continue
            content = (record.get("message") or {}).get("content")
            if not isinstance(content, list):
                continue
            # **A record holding a tool call is working notes, never the reply.** Measured on a real
            # transcript: the final answer is a text-only record, while the record before it holds the
            # agent's reasoning *and* a `Shell` call. Taking the first text found returned the reasoning —
            # so the hook judged a private thought, found "just now" and "fails" inside it, and nudged a
            # reply the reader had already read. The reasoning then *described* the nudge, which read as a
            # fresh fault report, so it nudged itself on every turn after that.
            if any(isinstance(block, dict) and block.get("type") == "tool_use" for block in content):
                continue
            text = "\n".join(
                block.get("text", "")
                for block in content
                if isinstance(block, dict) and block.get("type") == "text"
            )
            if not text.strip():
                continue
            if ended:
                return text
            # No marker anywhere in this window: the turn may still be being written. Keep the
            # first assistant text seen (the last in the file) and use it only if the whole window
            # is read without finding a marker. A working note read as the reply costs one extra
            # turn; returning nothing costs the rule entirely, which is the bug this fixes.
            if not fallback:
                fallback = text
        if ended:
            # A turn that ended with no text-only assistant record: there is no reply in this window.
            # Returning "" is honest — the rules then say nothing, rather than judging private reasoning,
            # which is what the older code did and why it nudged itself.
            return ""
        if fallback:
            return fallback
        if start == 0:
            # The whole file has been read and holds no assistant text.
            return ""
        window *= 4
    return ""


def main() -> int:
    raw = sys.stdin.read()
    try:
        payload = json.loads(raw) if raw.strip() else {}
    except ValueError:
        return 0

    if not isinstance(payload, dict):
        return 0
    text = reply_text(payload)
    if not text:
        # The real `stop` payload has no reply in it — see `reply_from_transcript`. This is the
        # branch that used to return silently and leave every rule unenforced.
        path = payload.get("transcript_path")
        text = reply_from_transcript(path if isinstance(path, str) else "")
    if not text:
        # Still nothing: say so once in the log, so a hook that has stopped working is visible
        # rather than looking like a session where every reply happened to be fine.
        hookkit.record("no reply found", "transcript " + str(payload.get("transcript_path"))[:200])
        return 0

    problems: list[str] = []
    # **Markdown must not hide the TLDR.** Every reply here opens `**TLDR:** …`, which starts with
    # an asterisk, not a letter — so the plain test failed every correctly-formatted reply and
    # would have nudged on all of them. The leading emphasis and any heading marks are stripped
    # before the check, never the words.
    #
    # **The setup warning comes before the TLDR.** While `install-mustdo.txt` has a step a file shows is undone,
    # the reply opens with those lines; the TLDR is judged on the first line after them.
    warning = hookkit.setup_warning(hookkit.ROOT)
    lines = [line.lstrip("*_# \t") for line in text.strip().splitlines()]
    warned = 0
    while warned < len(lines) and (lines[warned].startswith("⚠") or (warned and not lines[warned].strip())):
        warned += 1
    opening = next((line for line in lines[warned:] if line.strip()), "")
    if warning and not warned:
        problems.append("it does not open with the setup warning")
    if not opening.lower().startswith("tldr"):
        problems.append("it does not start with TLDR" + (" after the setup warning" if warning else ""))
    if text.count("\n") + 1 > MAX_LINES:
        problems.append(f"it is longer than {MAX_LINES} lines")
    if mostly_chinese(text):
        problems.append("it is not in English")
    if claims_unverified_check(text, payload):
        # **The failure this kit exists for, committed by the agent that built it.** Measured in one
        # session: "0 mismatches" reported before a prose count was ever compared; a changelog described
        # as written before it existed; five hooks changed and "232 passed" reported while the blueprint
        # that describes them was never touched. A claim of verification is a fact about the turn, and the
        # transcript records whether the command ran — so the claim can be checked instead of believed.
        problems.append(
            "it claims a check was run or a result was verified, and no tool call in this turn supports it"
        )

    if not problems:
        return 0

    hookkit.record("nudge", "; ".join(problems))
    message = (
        "Your last reply broke the replying rules: " + "; ".join(problems) + ". "
        "Correct it now in a short reply, in English, starting with TLDR — the reader found "
        "that one hard to read."
    )
    if warning:
        message += "\nOpen it with these lines, then the TLDR:\n" + "\n".join(warning)
    print(json.dumps({"followup_message": message}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
