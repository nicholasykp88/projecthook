#!/usr/bin/env python3
"""Nudge the agent when a reply breaks the replying rules.

**What this can and cannot do.** `stop` receives the finished reply and nothing else, so this is a
nudge after the fact — the reply has already been shown. It asks for a correction in the same
breath, which is better than the reader having to point it out.

The rules it enforces, all from `.cursor/rules/rules.mdc`:

1. **TLDR first** — the reply must start with TLDR. While setup is unfinished (`hookkit.setup_warning`), the
   reply opens with the `⚠ SETUP NOT FINISHED:` lines instead, and the TLDR follows them; once setup is finished,
   a reply that still opens with them is told to drop them.
2. **Short** — over `MAX_LINES` and it is a wall of text, which is the reader's standing complaint; over
   `MAX_WORDS + WORD_MARGIN` and it reads like a report, not like a person talking (a plan asking for `approve`
   has its own line, `PLAN_MAX_WORDS`).
3. **No unverified claim** — a reply that says it verified something, in a turn that ran no command.
4. **English** — a reply whose prose is mostly Chinese (`CHINESE_SHARE`).
5. **Ledger docs for history / wiring / blueprint asks** — when the reader asks what changed or what shipped,
   this turn must have opened `CHANGELOG.md`; when they ask how something works, where a click goes, or why
   something doesn't / never works, `FLOW.md`; when they ask why / root cause / what went wrong / what the kit
   is or must not break, `ARCHITECTURE.md`. Matches the AGENTS.md table. `WORKFLOW.md` is current-task state,
   not history. Measured: organization agents answered from chat memory and forgot the last edit and deploy;
   projectHook answered "why sandbox doesnt checkout svn" from hooks with no doc open. When the reader's
   message is just `update projecthook`, this turn must have run `install.sh --force` (`hookkit.REINSTALL`),
   not just talked about it; when it is just `Update Architecture`, `check-drift.py` (the gap list PROMPT D
   works through). Only the reader's words inside `<user_query>` count: a chat summary is a user record too,
   and it quotes old asks. `.112` also asked every reply for a document opened that turn; it was deleted in
   `.113`, because the note reached the AI only at a tool call (sandbox: 5 fires, no change) and `first-run.py`
   now puts `AGENTS.md` and the section lists in an always-loaded rule instead.
6. **Example right under TLDR** — after the TLDR line, the next content line must start with `Example:`
   (same fixed-place idea as TLDR). Its wording is not judged: since `.87` a plain sentence with no "when" or
   arrow passes — measured, organization's clear "the next release that changes `notes.py` will pass the gate,
   because trace 10 lists it" was refused. Short hi/acks exempt. Lettered `A.`/`B.` still
   need when→what each, and a reply with choices names the one it recommends (`My pick: B`). Measured: `.80`
   let agents bury Example labels inside a quiz; the reader still saw no clean picture.
7. **Shell-written code is named** — a code file a shell command changed while the plan was not approved
   (`ShellWrote` in the journal, measured by `read-journal.py`) must be named in the reply.
8. **A proposal fits the reader's limits** — a reply with options, or asking for `approve`, needs a `Limits:`
   line under `## What I understood` and `WORKFLOW.md` opened this turn. Measured in sandbox: about 45 of 97
   reader messages went on one ask, because limits given one at a time were never written down.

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
from pathlib import Path

import hookkit

MAX_LINES = 70
TAIL_START = 64 * 1024
TAIL_MAX = 4 * 1024 * 1024

# **The old time-phrase fault nudge is gone, and this note is why.** It fired whenever a reply held a time
# phrase ("an hour ago", "just now") near a fault word. Measured on 417 real replies across two projects: it
# fired 24 times, and eight of the nine remaining after the word list was tightened were the agent describing
# its own work. Principle 7 still says to read the log; what was wrong was guessing from a time word.

CHINESE = re.compile(r"[\u4e00-\u9fff]")
LETTER = re.compile(r"[A-Za-z\u4e00-\u9fff]")
CODE = re.compile(r"```.*?```|`[^`\n]*`", re.S)
CHINESE_SHARE = 0.20

USER_ASK = re.compile(r"<user_query>\s*(.*?)\s*</user_query>", re.S | re.I)

HISTORY_ASK = re.compile(
    r"(?:"
    r"what\s+(?:has\s+been|was|have\s+we|did\s+we)\s+done"
    r"|what\s+(?:changed|shipped|was\s+released|was\s+deployed)"
    r"|last\s+(?:release|deploy|deployment|edit|change|ship)"
    r"|previous\s+release"
    r"|changelog"
    r"|release\s+history"
    r"|what\s+was\s+(?:the\s+)?last"
    r"|check\s+(?:the\s+)?(?:org(?:anization)?|project)\s+(?:last\s+)?(?:conversation|chat)"
    r"|上次|改了什么|发布了什么|上个版本|最近发布"
    r")",
    re.I,
)

FLOW_ASK = re.compile(
    r"(?:"
    r"how\s+(?:does|do|is)\s+.+\s+work"
    r"|where\s+does\s+.+\s+go"
    r"|who\s+calls\s+whom"
    r"|flow\s+of\b"
    r"|event\s+order"
    r"|where\s+does\s+a\s+click"
    r"|why\s+.+\s+(?:doesn'?t|does\s+not|never)\b"
    r"|怎么走|谁调用谁|流程"
    r")",
    re.I,
)

# Blueprint / why asks → ARCHITECTURE.md (AGENTS table: what the kit is, what must not break).
# Measured: "why sandbox doesnt checkout svn", "check bug", "why this happen" matched neither HISTORY nor FLOW.
ARCHITECTURE_ASK = re.compile(
    r"(?:"
    r"why\s+(?:this\s+)?happen"
    r"|why\s+(?:does|did|is|do)\b"
    r"|root\s+cause"
    r"|what\s+went\s+wrong"
    r"|check\s+(?:the\s+)?bug"
    r"|what\s+must\s+not\s+break"
    r"|what\s+is\s+the\s+(?:kit|rule|process|standard)"
    r"|industrial\s+standard"
    r"|discussion\s+without"
    r"|为什么|根因|出了什么问题"
    r")",
    re.I,
)

# **A doc ask is judged on the reader's opening words, not on what they paste.** Measured on 11,135 real
# messages: searching the whole message, 6 history/architecture hits were pastes — server logs, a curl session,
# a long text to convert — whose "root cause" or "why … never" sat deep inside. Every real ask had its question
# in the first 300 characters.
ASK_HEAD = 300
# The redo's opening words; `remember-prompt.py` `HOOK_NUDGE` skips a prompt that starts with them.
REDO_OPENING = "Your last reply broke the replying rules:"

# **The whole message is the command, not a sentence that mentions it.** Measured: "organization run update
# projecthook., you check whether is correct" demanded a curl install over the kit source, and the nudge — which
# quotes the phrase — then matched itself on every turn after.
UPDATE_ASK = re.compile(r"^\s*update\s+projecthook\s*[.!]*\s*$", re.I)
ARCH_UPDATE_ASK = re.compile(r"^\s*update\s+architecture\s*[.!]*\s*$", re.I)


def mostly_chinese(text: str) -> bool:
    prose = CODE.sub("", text)
    letters = len(LETTER.findall(prose))
    return letters > 0 and len(CHINESE.findall(prose)) / letters >= CHINESE_SHARE


def reply_text(payload: dict) -> str:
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


# **Two kinds of claim, two kinds of evidence.** A test result needs a command that ran; "I checked" is also
# backed by a search or a file read. Measured in projectHook on 2026-12-04: a finding made with the search tool
# was nudged twice as unverified, 9 seconds apart, because only `Shell` rows counted.
CLAIM_TEST_RESULT = re.compile(
    r"(\b\d+\s+passed\b|\b0\s+failed\b|\b0\s+(?:mismatches|failures|drift)\b|\ball\s+pass(?:ed)?\b"
    r"|\bno\s+(?:failures|mismatches|drift)\b)",
    re.I,
)
CLAIM_INSPECTED = re.compile(
    r"(\bi\s+(?:verified|confirmed|measured|checked)\b"
    r"|\bverified\s+(?:it|that|the|all|everything)\b"
    r"|\bconfirmed\s+(?:it|that)\b)",
    re.I,
)
INSPECTING_TOOLS = {"Shell", "Read", "Grep", "Glob"}

# **A reply may claim it read a document, and nothing checked that.** Measured in organization on 2026-12-09:
# Qwen answered "did you read the md files?" with "Yes, I read them" in a turn that opened nothing, and
# `CLAIM_INSPECTED` holds only checked/verified/confirmed/measured — importing the installed hook on the three
# real sentences returned no match, while "I checked it." matched. The same fault, one word wider.
CLAIM_READ = re.compile(
    r"\bi\s+(?:have\s+)?(?:now\s+)?read\s+(?P<object>[^.!\n;]{0,80})"
    r"|\bi've\s+read\s+(?P<object2>[^.!\n;]{0,80})"
    r"|\bi\s+opened\s+(?P<object3>[^.!\n;]{0,80})",
    re.I,
)
# **Only a claim about a document counts.** Measured: a real reply says "I read that from the code; I did not
# measure it in a browser" — true, and about code, so a note there would be noise. `it` is left out for that
# reason: "I read it from the code" is a real sentence, and a document is named or counted instead.
DOCUMENT_OBJECT = re.compile(
    r"\b(?:them|those|these|the\s+(?:\w+\s+)?(?:files|documents|docs)|all\s+of\s+them|both"
    r"|in\s+full|the\s+whole|architecture\.md|flow\.md|changelog\.md|agents\.md|agent_memory\.md"
    r"|workflow\.md)\b",
    re.I,
)
# A sentence about what the kit does is not a claim about this turn: "when you type Generate Architecture, I read
# the code" describes the process. Measured: that sentence is in the setup warning's own words, and it opens a reply
# after the `TLDR:` label — so the label is skipped before the test.
PROCESS_TALK = re.compile(r"^\W*(?:TLDR:?\**)?\W*(?:when|if|after|once)\b", re.I)


def opened_in_turn(doc: str, journaled: list[tuple[str, str]]) -> bool:
    """Whether this turn's record shows the document read — by a file tool, or by a search or command naming it."""
    return any(doc.lower() in detail.lower() for tool, detail in journaled
               if tool in ("Read", "Grep", "Glob", "Shell"))


def read_claim_problem(text: str, chat: str | None) -> bool:
    """Whether the reply claims it read a document this turn, and the turn's record does not show that read."""
    journaled = hookkit.journal_entries(chat)
    if journaled is None:
        return False
    # **A quoted claim is not a claim.** Measured in projectHook on 2026-12-10: the only hit in 587 real turns was
    # a reply saying the reply claiming "yes, I read them" went unchecked — it quotes the words. `QUOTED` is the
    # kit's existing span pattern, used by `asks_for_approve()` for the same reason.
    for sentence in re.split(r"(?<=[.!?])\s+|\n", QUOTED.sub(" ", text)):
        if PROCESS_TALK.match(sentence):
            continue
        for found in CLAIM_READ.finditer(sentence):
            if denied(sentence, found.start()):
                continue
            said = next((group for group in found.groups() if group), "")
            named = [doc for doc in (*hookkit.DESIGN_DOCS, "AGENTS.md", "CHANGELOG.md")
                     if doc.lower() in said.lower() or doc.lower() in sentence.lower()]
            if named:
                if not all(opened_in_turn(doc, journaled) for doc in named):
                    return True
            elif DOCUMENT_OBJECT.search(said) and not any(
                    opened_in_turn(doc, journaled)
                    for doc in (*hookkit.DESIGN_DOCS, "AGENTS.md", "CHANGELOG.md")):
                # "I read them" / "the files": no document was opened this turn at all.
                return True
    return False

DENIAL = re.compile(r"\b(?:not|no|never|nothing|without)\b|n['’]t\b", re.I)


def denied(text: str, start: int) -> bool:
    clause = re.split(r"[.,;:!?\n]", text[:start])[-1]
    return bool(DENIAL.search(" ".join(clause.split()[-3:])))


def claims_unverified_check(text: str, payload: dict) -> bool:
    if not text:
        return False

    def claims(pattern: re.Pattern[str]) -> bool:
        return any(not denied(text, found.start()) for found in pattern.finditer(text))

    tools = tools_used(hookkit.conversation(payload))
    if tools is None:
        return False
    if claims(CLAIM_TEST_RESULT) and "Shell" not in tools:
        return True
    if read_claim_problem(text, hookkit.conversation(payload)):
        return True
    return claims(CLAIM_INSPECTED) and not tools & INSPECTING_TOOLS


def tools_used(chat: str | None) -> set[str] | None:
    """The tools this chat's journal recorded this turn, or None when there is no journal."""
    journaled = hookkit.journal_entries(chat)
    if journaled is None:
        return None
    return {tool for tool, _ in journaled}


def named_doc_opened(filename: str, chat: str | None) -> bool | None:
    journaled = hookkit.journal_entries(chat)
    if journaled is None:
        return None
    wanted = filename.lower()
    for tool, detail in journaled:
        if tool not in ("Read", "Grep", "Glob"):
            continue
        try:
            if Path(detail).name.lower() == wanted:
                return True
        except (OSError, ValueError, TypeError):
            continue
    return False


def asks_about_history(text: str) -> bool:
    return bool(text and HISTORY_ASK.search(text))


def asks_about_flow(text: str) -> bool:
    return bool(text and FLOW_ASK.search(text))


def asks_about_architecture(text: str) -> bool:
    return bool(text and ARCHITECTURE_ASK.search(text))


def ran_command(needle: str, chat: str | None) -> bool | None:
    journaled = hookkit.journal_entries(chat)
    if journaled is None:
        return None
    return any(tool == "Shell" and needle in detail for tool, detail in journaled)


def _user_record_text(record: dict) -> str:
    content = (record.get("message") or {}).get("content")
    if isinstance(content, str):
        raw = content
    elif isinstance(content, list):
        raw = "\n".join(
            block.get("text", "")
            for block in content
            if isinstance(block, dict) and block.get("type") == "text"
        )
    else:
        raw = ""
    found = USER_ASK.search(raw)
    return found.group(1).strip() if found else ""


def reader_words_from_transcript(path: str) -> str:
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
        if start > 0:
            lines = lines[1:]
        ended = False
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
                text = _user_record_text(record)
                if ended or text:
                    return text
                return ""
        if start == 0:
            return ""
        window *= 4
    return ""


def reader_words(payload: dict) -> str:
    path = payload.get("transcript_path")
    ask = reader_words_from_transcript(path if isinstance(path, str) else "")
    if not ask:
        injected = payload.get("reader_words")
        if isinstance(injected, str):
            ask = injected.strip()
    # The redo message arrives as a prompt, and it is the hook's words, not a question from the reader.
    return "" if ask.lower().startswith(REDO_OPENING.lower()) else ask


def ledger_gaps(payload: dict) -> list[str]:
    ask = reader_words(payload)
    if not ask:
        return []
    gaps: list[str] = []
    project = hookkit.ROOT
    chat = hookkit.conversation(payload)
    head = ask[:ASK_HEAD]
    if asks_about_history(head) and hookkit.doc(project, "CHANGELOG.md").is_file():
        opened = named_doc_opened("CHANGELOG.md", chat)
        if opened is False:
            gaps.append(
                "the reader asked what changed / what shipped, and CHANGELOG.md was not opened this turn — "
                "open it and answer from the newest entries (WORKFLOW.md is not history)"
            )
    if asks_about_flow(head) and hookkit.doc(project, "FLOW.md").is_file():
        opened = named_doc_opened("FLOW.md", chat)
        if opened is False:
            gaps.append(
                "the reader asked how something works / where a click goes / why it doesn't, and FLOW.md "
                "was not opened this turn — open it and answer from the traces"
            )
    if asks_about_architecture(head) and hookkit.doc(project, "ARCHITECTURE.md").is_file():
        opened = named_doc_opened("ARCHITECTURE.md", chat)
        if opened is False:
            gaps.append(
                "the reader asked why / root cause / what the kit is or must not break, and "
                "ARCHITECTURE.md was not opened this turn — open it and answer from the blueprint and traps"
            )
    if UPDATE_ASK.search(ask) and ran_command("install.sh --force", chat) is False:
        gaps.append(
            "the reader typed `update projecthook` and the update did not run — run "
            f"`{hookkit.REINSTALL.format(project=project)}` as one command, and report old → new VERSION"
        )
    if ARCH_UPDATE_ASK.search(ask) and ran_command("check-drift.py", chat) is False:
        gaps.append(
            "the reader typed `Update Architecture` and the gap list did not run — run "
            "`python3 .cursor/hooks/check-drift.py .` and follow PROMPT D in `.cursor/docs/install-mustdo.txt`"
        )
    return gaps


def reply_from_transcript(path: str) -> str:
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
        if start > 0:
            lines = lines[1:]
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
                return fallback
            if record.get("role") != "assistant":
                continue
            content = (record.get("message") or {}).get("content")
            if not isinstance(content, list):
                continue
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
            if not fallback:
                fallback = text
        if ended:
            return ""
        if fallback:
            return fallback
        if start == 0:
            return ""
        window *= 4
    return ""


# **Letter options must say what happens.** Numbered step lists are not choices (1. do X). Only `A.`/`B.`…
# lines. Measured: organization offered defaults without "when you pick → what happens" and the reader
# approved while confused.
# **`A)`, `D1)` and a list dash are options too.** Measured on 1,512 real replies: 84 offered choices, and the
# `A.`-only pattern saw 47 — sandbox's `- **N1)**` menus were never checked, nor their empty `My pick:`.
OPTION_LINE = re.compile(r"^[ \t]*(?:[-*][ \t]+)?(?:\*\*|__)?([A-Z][0-9]?)[.)](?:\*\*|__)?\s+(\S.+)$", re.M)
SCENARIO_SHAPE = re.compile(r"\bwhen\b|\bif you\b|\bpick when\b|\bpick for\b|→|->", re.I)
# **A name plus one plain sentence is a scenario too.** Measured in organization: after "simple explanation
# please", `A. Same groups. Mina and John are both in cust123_sourcing.` was the clearest reply of the session,
# and requiring the words "when" or "→" refused it and forced "When you pick it → … What happens next: …" back.
OPTION_SENTENCE = re.compile(r"[.:!?](?:\*\*|__)?\s+\S+\s+\S+")
# **The pick names an option.** Measured in sandbox: "My pick: then type approve" five times, with no option —
# the words passed, the reader still had to choose alone.
RECOMMENDATION = re.compile(r"\b(?:my pick|recommend\w*)\b[^\n]{0,40}", re.I)
EXAMPLE_LINE = re.compile(r"examples?\b", re.I)

# **A reader who says they are lost gets a short reply in their own words.** Measured in organization: 7
# messages said "dont understand", "simple", "give me the example" and the like; 6 of the replies after them ran
# 17–73 lines or named code (`_room_identity()`, `routers/chat.py`, `static/chat.js:2479`).
LOST_ASK = re.compile(
    r"\b(?:don'?t|do not|still not|not) understand|\bconfus|\blayman|\bsimple\b|\bexplain|"
    r"\bgive me (?:an? |the )?example|\bwhat (?:do you|does (?:it|this|that)) mean",
    re.I,
)
LOST_MAX_LINES = 15
FENCE = re.compile(r"```.*?```", re.S)
# A single backticked word — `awk`, `afterShellExecution`. A backticked label with spaces (`cust123 · Mina`) is a
# name the reader sees on screen, and passes.
TICKED = re.compile(r"`[^`\s]+`")
# **A reply says it the way a person would, out loud.** The reader: "explaination need to be like human oral
# language. now too wordy." Measured in organization: median reply 236 words; 248 of 327 ordinary replies were over
# 150.
MAX_WORDS = 150
# **A plan is held too.** `.100` let a plan asking for `approve` run to the 70-line cap. Measured on 2026-12-07
# across 8 projects: 326 plan replies, median 214 words, 130 over 250, the longest 914. The whole plan is already
# in `WORKFLOW.md` (rule 4), so the reply shows one line each for the ask, the change and the edge cases.
PLAN_MAX_WORDS = 250
# **The aim is 150; a few words over cost no turn.** The AI cannot count its words while writing, so it follows the
# shape in `rules.mdc` instead. Measured after `.101` made the count honest: the misses were 165, 175, 181 and 214
# words — each sent back for a whole turn. Only a reply past the margin is.
WORD_MARGIN = 30
REPLY_SHAPE = ("copy the model reply under \"The shape\" in the reply rules — TLDR in 2 sentences, Example in 1–2, "
               f"at most 4 short lines, then what to do next; aim for {MAX_WORDS} words outside code blocks")
# **A sentence about the word is not a request for it.** Measured on 2026-12-09: the release report "two kinds of
# change that used to make you type `approve` again no longer do" was judged a plan — a limits note for a reply that
# proposed nothing, and its 216 words escaped the 180 line. Of 574 saved replies holding the phrase, 29 hold it only
# right after one of these words, and all 29 describe it ("you had to type approve twice"); a request tells the
# reader to type it ("- type approve", "Then type approve", "Type approve and I'll build it").
DESCRIBED_BY = ("you", "to", "they", "user", "reader", "can", "had")
PLAN_REPLY = re.compile("".join(rf"(?<!\b{word}\s)" for word in DESCRIBED_BY) + r"\btype\s+[`*]*approve\b", re.I)
# **A quoted ask is not an ask.** Measured: two replies that described the `.110` fix quoted "My pick: then type
# approve" and were judged plans — a Limits note for a reply that proposed nothing. Of 374 real replies holding
# the phrase, dropping quoted spans changed only those two; 90 real asks sit outside "What you do next".
QUOTED = re.compile(r"\"[^\"\n]*\"|“[^”\n]*”")


def asks_for_approve(text: str) -> bool:
    """Whether the reply asks the reader to type `approve`, outside code fences and quoted spans."""
    return bool(PLAN_REPLY.search(QUOTED.sub("", FENCE.sub("", text))))

# **A code name, not a name the reader sees.** A call, an absolute path, a file, or a private `_name`. A plain
# `cust123_sourcing` is a group the reader sees on screen, so an underscore alone is not code. Measured: counting
# it nudged 83 of 447 organization replies; the Risk line with this shape, 8 of 447.
CODE_NAME = re.compile(
    r"\b\w+\([^)\n]*\)|(?<![\w./])_[a-z]\w*|(?<![\w:])/[\w.-]+/[\w./-]*|"
    r"\b[\w-]+\.(?:py|js|html|css|yaml|json|sh|md)\b"
)


def stripped_content_lines(text: str) -> list[str]:
    """Reply lines with leading markdown emphasis stripped — same as the TLDR opening check."""
    return [line.lstrip("*_# \t") for line in text.strip().splitlines()]


def after_setup(lines: list[str]) -> list[str]:
    """Drop leading setup-warning lines so TLDR/Example are judged on the real opening."""
    warned = 0
    while warned < len(lines) and (lines[warned].startswith("⚠") or (warned and not lines[warned].strip())):
        warned += 1
    return lines[warned:]


def choice_scenario_gaps(text: str) -> list[str]:
    """Lettered A./B. choices where an option does not say what happens, or none is recommended."""
    prose = CODE.sub("", text)
    letters = {m.group(1) for m in OPTION_LINE.finditer(prose)}
    if len(letters) < 2:
        return []
    options = [m.group(2).strip() for m in OPTION_LINE.finditer(prose)]
    gaps: list[str] = []
    if any(not (SCENARIO_SHAPE.search(o) or OPTION_SENTENCE.search(o)) for o in options):
        gaps.append(
            "an option does not say what happens — give each option a short name and one plain sentence "
            "of what happens (e.g. A. Same groups. Mina and John both see the Sourcing chat.)"
        )
    if not names_a_pick(prose, letters, options):
        gaps.append("it offers lettered choices without naming the one you recommend — add `My pick: <letter>, because …`")
    return gaps


def names_a_pick(prose: str, letters: set[str], options: list[str]) -> bool:
    """An option line says "recommended", or a `My pick` / "recommend" phrase names one of the offered letters."""
    if any("recommend" in option.lower() for option in options):
        return True
    for found in RECOMMENDATION.finditer(prose):
        for letter in letters:
            if re.search(rf"(?<![A-Za-z0-9]){letter}(?![A-Za-z0-9])", found.group(0)):
                return True
    return False


# **A proposal is made against the reader's written limits.** Measured in sandbox: about 45 of 97 reader messages
# went on "only my page talks to the websocket" — no cookie, no login, no Turnstile, no parent, each given once,
# none written down — and each reply answered the newest message and broke an earlier limit. Every
# understanding check fired on a code edit; a discussion had none.
LIMITS_LINE = re.compile(r"^\W*limits:(.*)$", re.I | re.M)
# **One thing to type is a proposal too.** Measured in firewall on 2026-12-07: the reader said "just save the
# list" at 17:28, and three replies after it still ended "say `remove byteplus`" — one offer, no letters, no
# `approve`, so nothing asked for the limits. Of 1,045 December replies, 119 ended with such an offer, 79 of them
# with WORKFLOW.md not opened that turn.
TYPED_OFFER = re.compile(r"\b(?:say|type)\s+\**[`\"“]([^`\"”\n]+)[`\"”]", re.I)
NOT_AN_OFFER = re.compile(r"[A-Z][0-9]?|approve\w*", re.I)
TURNED_DOWN = "; an option the reader turned down is a limit — write it, and do not offer it again"


def offers_a_phrase(text: str) -> bool:
    """Whether `What you do next:` offers a phrase to say or type, other than one letter or `approve`."""
    steps = re.split(r"what you do next", FENCE.sub("", text), flags=re.I)
    if len(steps) < 2:
        return False
    own_words = QUOTED.sub(lambda m: "" if TYPED_OFFER.search(m.group(0)) else m.group(0), steps[-1])
    return any(not NOT_AN_OFFER.fullmatch(m.group(1).strip()) for m in TYPED_OFFER.finditer(own_words))


def proposal_gaps(text: str, chat: str | None) -> list[str]:
    """A reply with options, a phrase to type, or asking for `approve` needs `Limits:` written and WORKFLOW.md read."""
    project = hookkit.ROOT
    if not hookkit.governed(project):
        return []
    options = {m.group(1) for m in OPTION_LINE.finditer(CODE.sub("", text))}
    if len(options) < 2 and not asks_for_approve(text) and not offers_a_phrase(text):
        return []
    try:
        state = hookkit.state_path(project).read_text(errors="replace")
    except OSError:
        return []
    found = LIMITS_LINE.search(hookkit.section(state, "## What I understood"))
    if found is None or not found.group(1).strip() or hookkit.is_skeleton(found.group(1)):
        return [
            "it proposes without the reader's limits written — under `## What I understood` in WORKFLOW.md write "
            "`Asked:` (the goal, their words) and `Limits:` (each thing they required or ruled out), then make every "
            "option fit every limit, or say which limit blocks it" + TURNED_DOWN
        ]
    if named_doc_opened(hookkit.STATE_FILE, chat) is False:
        return [
            "it proposes without WORKFLOW.md opened this turn — read the `Limits:` line, add any limit the reader "
            "just gave, and check each option against it" + TURNED_DOWN
        ]
    return []


def shell_write_gaps(text: str, chat: str | None) -> list[str]:
    """Code files a shell command changed while the plan was not approved, that the reply does not name."""
    journaled = hookkit.journal_entries(chat) or []
    written = sorted({Path(detail).name for tool, detail in journaled if tool == "ShellWrote"})
    unnamed = [name for name in written if name not in text]
    if not unnamed:
        return []
    listed = ", ".join(f"`{name}`" for name in unnamed)
    return [
        f"this turn changed {listed} through a shell command while the plan is not approved — name each file "
        "to the reader, then undo it or write the plan and ask for approve"
    ]


def kit_note_gaps(text: str, chat: str | None) -> list[str]:
    """A journaled `KitNote` the reply does not pass on — newer kit on GitHub, or a reload after install."""
    journaled = hookkit.journal_entries(chat) or []
    notes = [detail for tool, detail in journaled if tool == "KitNote"]
    if not notes:
        # **The reload line is said once, in the turn that asked for it.** Measured on 2026-12-14 over every chat:
        # airouter's ended 13 of 231 replies with it and bot's 3 of 19, with no kit note in those turns — the
        # agent copied it from its own earlier reply. The turn that ran `install.sh` may still say it.
        installed = any(tool == "Shell" and "install.sh" in detail for tool, detail in journaled)
        if "reload window" in text.lower() and not installed:
            return ["the reply tells the reader to reload the window, but nothing this turn asked for it — it was "
                    "said once already; drop that line"]
        return []
    note = notes[-1]
    found = note.split(" — ")[0]
    lower = text.lower()
    # Install version bump (choice B): the reader reloads the window so the sticky rules load.
    if any(words in note.lower() for words in hookkit.RELOAD_WORDS):
        if any(words in lower for words in hookkit.RELOAD_WORDS):
            return []
        return [
            f"the install needs a reload ({found}) and the reply does not tell the reader — add under "
            f"`What you do next:` the line `- {hookkit.RELOAD_STEP}`"
        ]
    if "update projecthook" in lower:
        return []
    return [
        f"the release found a newer kit ({found}) and the reply does not tell the reader — add under "
        "`What you do next:` the line `- type update projecthook`"
    ]


def plain_reply_gaps(text: str, ask: str) -> list[str]:
    """Code names on the Risk line; over `MAX_WORDS + WORD_MARGIN` outside code blocks, or over `PLAN_MAX_WORDS`
    for a plan asking for `approve`;
    and, after the reader says they are lost, a long or code-heavy reply.

    **Only where it can be measured.** "Plain English" cannot be judged from words — `.80` tried and nudged good
    replies. What can: the reader's own "dont understand", the line count, and names shaped like code.
    """
    prose = FENCE.sub("", text)
    gaps: list[str] = []
    for line in stripped_content_lines(prose):
        if line.lower().startswith("risk"):
            names = sorted({m.group(0) for m in CODE_NAME.finditer(line)})
            if names:
                gaps.append(f"its Risk line uses code names ({', '.join(names[:3])}) — say who does what, "
                            "and what they see")
        # **The two lines everyone reads are said out loud.** Measured on 2026-12-06 with this exact test: 2,285 of
        # 7,133 saved replies with a TLDR had a code word in their TLDR or Example line.
        label = {"tldr": "TLDR", "example": "Example"}.get(line.split(":", 1)[0].strip().lower())
        if label:
            names = sorted({m.group(0) for m in CODE_NAME.finditer(line)} | set(TICKED.findall(line)))
            if names:
                gaps.append(f"its {label} line uses code words ({', '.join(names[:3])}) — say it in plain words: "
                            "who does what, and what they see")
    words = sum(len(line.split()) for line in after_setup(stripped_content_lines(prose)))
    if asks_for_approve(text):
        if words > PLAN_MAX_WORDS:
            gaps.append(f"it is a plan with {words} words — keep it under {PLAN_MAX_WORDS}: one line each for the "
                        "ask, the change and the edge cases; the whole plan is in WORKFLOW.md")
    elif words > MAX_WORDS + WORD_MARGIN:
        gaps.append(f"it has {words} words — use the shape: {REPLY_SHAPE}")
    if ask and not ask.startswith("Your last reply broke") and LOST_ASK.search(ask):
        count = sum(1 for line in prose.splitlines() if line.strip())
        names = sorted({m.group(0) for m in CODE_NAME.finditer(prose)})
        if count > LOST_MAX_LINES or names:
            found = f"{count} lines" + (f", code names {', '.join(names[:3])}" if names else "")
            gaps.append(f"the reader said they are lost and the reply has {found} — answer in at most "
                        f"{LOST_MAX_LINES} lines, in their words: who does what, and what they see")
    return gaps


def example_opening_gaps(text: str) -> list[str]:
    """Like TLDR: the line right after TLDR must be `Example:`. The place is checked, not the wording.

    **Why fixed place.** `.80` accepted Example labels buried in a four-question quiz. TLDR works because
    it is the first content line; Example must be the second. Short hi/acks (under 3 non-empty lines after
    TLDR, and no lettered choices) stay exempt.
    """
    lines = after_setup(stripped_content_lines(text))
    body = [ln for ln in lines if ln.strip()]
    if not body or not body[0].lower().startswith("tldr"):
        return []  # missing TLDR is a separate problem
    rest = body[1:]
    if not rest:
        return []
    prose = CODE.sub("", text)
    letters = {m.group(1) for m in OPTION_LINE.finditer(prose)}
    if len(rest) < 3 and len(letters) < 2:
        return []
    if not EXAMPLE_LINE.match(rest[0]):
        return [
            "it does not put Example: on the line right after TLDR — "
            "open with TLDR then Example: one short concrete case"
        ]
    return []



# **The reply alone, as Cursor hands it over.** In a turn with no tool call Cursor stores the agent's reasoning in
# the reply's own transcript record, after the answer, with nothing marking where the answer ends. Measured in
# airouter (2026-12-04): a reply of about 120 words was nudged as 175. `afterAgentResponse` carries the assistant's
# final text by itself, so this hook saves it on that event and judges it on `stop` — only when the chat and the
# turn match, because the file is shared by every chat in the project.
LAST_REPLY = Path(__file__).resolve().parent / ".last-reply.json"


def save_reply(payload: dict) -> None:
    text = payload.get("text")
    if not isinstance(text, str):
        return
    try:
        LAST_REPLY.write_text(json.dumps({
            "conversation": payload.get("conversation_id"),
            "generation": payload.get("generation_id"),
            "text": text,
        }))
    except OSError:
        pass


def saved_reply(payload: dict) -> str:
    """The text saved on `afterAgentResponse` for this chat's current turn, or "" when there is none."""
    chat = payload.get("conversation_id")
    turn = payload.get("generation_id")
    if not chat or not turn:
        return ""
    try:
        saved = json.loads(LAST_REPLY.read_text())
    except (OSError, ValueError):
        return ""
    if not isinstance(saved, dict) or saved.get("conversation") != chat or saved.get("generation") != turn:
        return ""
    text = saved.get("text")
    return text if isinstance(text, str) else ""


def unsent_shown_notes(chat: str | None) -> list[str]:
    """The notes for a document a shell command printed unsearched that never reached the agent."""
    entries = hookkit.journal_entries(chat) or []
    sent = max((index for index, (tool, _) in enumerate(entries) if tool == "ShellShowedSent"), default=-1)
    return [detail for tool, detail in entries[sent + 1:] if tool == "ShellShowed"]


def main() -> int:
    raw = sys.stdin.read()
    try:
        payload = json.loads(raw) if raw.strip() else {}
    except ValueError:
        return 0

    if not isinstance(payload, dict):
        return 0
    if payload.get("hook_event_name") == "afterAgentResponse":
        save_reply(payload)
        return 0
    text = reply_text(payload)
    if not text:
        path = payload.get("transcript_path")
        text = reply_from_transcript(path if isinstance(path, str) else "")
        saved = saved_reply(payload)
        if saved:
            if len(saved.split()) != len(text.split()):
                hookkit.record("reply source", f"afterAgentResponse {len(saved.split())} words, transcript "
                                               f"{len(text.split())} words")
            text = saved
    if not text:
        hookkit.record("no reply found", "transcript " + str(payload.get("transcript_path"))[:200])
        return answer(payload, hookkit.conversation(payload), [], [])

    problems: list[str] = []
    warning = hookkit.setup_warning(hookkit.ROOT)
    lines = [line.lstrip("*_# \t") for line in text.strip().splitlines()]
    warned = 0
    while warned < len(lines) and (lines[warned].startswith("⚠") or (warned and not lines[warned].strip())):
        warned += 1
    opening = next((line for line in lines[warned:] if line.strip()), "")
    if warning and not warned:
        problems.append("it does not open with the setup warning")
    # **The warning a chat started with goes stale.** Measured in sandbox (2026-12-05): set up at 13:10, and at
    # 20:11 the agent still opened with all five lines, because its starting context said "until they are fixed".
    if not warning and any(line.startswith("⚠ SETUP NOT FINISHED") for line in lines[:warned]):
        problems.append("it opens with the setup warning, and setup is finished — `install.sh --check` prints no "
                        "step now; drop those lines")
    # **Quote the opening.** Measured on 2026-12-07: 17 of 23 replies with no TLDR since Dec 6 opened with a summary
    # sentence and no label; a note that only said "does not start with TLDR" was followed by another miss 6 of 19
    # times. Eight words is enough to find the line.
    if not opening.lower().startswith("tldr"):
        first_words = " ".join(opening.split()[:8])
        problems.append("it does not start with TLDR" + (" after the setup warning" if warning else "")
                        + f" — it opens with \"{first_words}…\"; put \"TLDR: \" before that sentence")
    if text.count("\n") + 1 > MAX_LINES:
        problems.append(f"it is longer than {MAX_LINES} lines")
    if mostly_chinese(text):
        problems.append("it is not in English")
    chat = hookkit.conversation(payload)
    if claims_unverified_check(text, payload):
        problems.append("it says it read a document, and no read, search or command this turn shows it — open the "
                        "file and say which part, or drop the claim"
                        if read_claim_problem(text, chat)
                        else "it claims a check was run or a result was verified, and no tool call in this turn "
                             "supports it — run the command now")
    problems.extend(design_unopened_gaps(text, chat))
    problems.extend(ledger_gaps(payload))
    problems.extend(choice_scenario_gaps(text))
    problems.extend(proposal_gaps(text, chat))
    problems.extend(example_opening_gaps(text))
    problems.extend(shell_write_gaps(text, chat))
    problems.extend(kit_note_gaps(text, chat))
    problems.extend(plain_reply_gaps(text, reader_words(payload)))


    return answer(payload, chat, problems, warning)


def unopened_design(chat: str | None) -> list[str]:
    """The open project's drawing, FLOW.md and CHANGELOG.md (each kept, not a template) this chat has not opened.

    Opened means a `Read`, `Grep` or `Glob` of that exact file this turn — another project's copy does not count.
    """
    project = hookkit.ROOT
    if not hookkit.governed(project):
        return []
    drawing = next((name for name in hookkit.DRAWINGS if hookkit.doc(project, name).is_file()), None)
    wanted: list[str] = [name for name in (drawing, "FLOW.md") if name and hookkit.doc(project, name).is_file()]
    changelog = hookkit.doc(project, "CHANGELOG.md")
    try:
        if changelog.is_file() and not hookkit.is_template(changelog.read_text(errors="replace")):
            wanted.append("CHANGELOG.md")
    except OSError:
        hookkit.record("nudge", f"cannot read {changelog}")
    journaled = hookkit.journal_entries(chat)
    if journaled is None:
        return []
    seen = set()
    for tool, detail in journaled:
        if tool in ("Read", "Grep", "Glob") and detail:
            try:
                seen.add(Path(detail).resolve())
            except (OSError, ValueError):
                continue
    return [name for name in wanted if hookkit.doc(project, name).resolve() not in seen]


def design_unopened_gaps(text: str, chat: str | None) -> list[str]:
    """A plan for `approve`, lettered choices or an answer naming code, in a turn that did not open the documents.

    **Understanding comes from the documents, since `2026-11-25.149`.** Measured in organization's Qwen chat 05c95bb7:
    one read of WORKFLOW.md, then another chat's plan shown for `approve`. The reader: "when touching code, when ask
    thing related to code … you need to search the md documents!!!!!!!!!! is a must".
    """
    prose = FENCE.sub("", text)
    kinds = []
    if asks_for_approve(text):
        kinds.append("asks the reader to approve a plan")
    if len({m.group(1) for m in OPTION_LINE.finditer(CODE.sub("", text))}) >= 2:
        kinds.append("offers the reader choices")
    if any(not name.lower().endswith((".md", ".json")) for name in CODE_NAME.findall(prose)):
        kinds.append("answers about code")
    if not kinds:
        return []
    unopened = unopened_design(chat)
    if not unopened:
        return []
    return [f"it {' and '.join(kinds)}, and this turn did not open {', '.join(unopened)} — open them, check what you "
            "said against them, and correct it in this reply"]


def answer(payload: dict, chat: str | None, problems: list[str], warning: list[str]) -> int:
    """Every broken rule and every unsent shell note is one `HeldNote` — never a chat message.

    **The reader chose hide on 2026-12-06 ("A"):** "nudge reply message error hide". `.120` / `.121` had sent a
    visible redo here; that message truncated reading. **Since `2026-11-25.149` it is a refusal, not a note** (the
    reader: "also. rules are hard gated"): `gate-understanding.py` refuses the agent's next tool call with it, once.
    `payload` stays in the signature for callers; Cursor's `loop_count` no longer chooses a chat message.
    """
    _ = payload
    shown = [note.rstrip(".") for note in unsent_shown_notes(chat)]
    if shown:
        hookkit.journal_line(chat, "ShellShowedSent", "")
    problems = problems + shown
    if not problems:
        return 0
    hookkit.record("nudge", "; ".join(problems))
    note = (
        "Refused once — your previous reply broke the replying rules: " + "; ".join(problems) + ". "
        "Follow them in this reply. The reader did not see this note, so do not mention it."
    )
    if warning:
        note += "\nOpen the reply with these lines, then the TLDR:\n" + "\n".join(warning)
    hookkit.journal_reply_note(note, chat, "HeldNote")
    return 0


if __name__ == "__main__":
    sys.exit(main())
