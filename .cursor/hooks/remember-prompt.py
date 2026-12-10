#!/usr/bin/env python3
"""Record the reader's approval, and mark where a turn begins.

This runs on `beforeSubmitPrompt`, the one event that sees what the reader typed. Two things depend on it:
the word `approve` sets `.approval.json`, which lets the agent write `Approved: yes` once; and any other real
prompt empties the read journal, which is how the gates know where this turn began.

**A hook's own complaint is not the reader's prompt.** Measured in a real project: the reader typed
`approved`; the reply before it ended with a nudge; Cursor injected the nudge as if the reader had written
it, and the approval was lost before the gate could see it. A message that starts with the hook's own
complaint text is skipped.

**It never blocks a message.** Refusing what the reader typed would be this tool overriding the
person it is supposed to serve. It records, and allows.
"""

from __future__ import annotations

import json
import re
import sys

import hookkit

# **The approval lives on its own, because the last prompt is the wrong place for it.** Measured: a reader
# typed `approved`, then `thanks`, and the approval was gone before the agent could use it — so the gate
# refused and sent them to the editor, which is the friction this mechanism exists to remove. The word now
# sets a flag (`hookkit.APPROVAL`) that survives later chatter and is cleared only when it is used, or when
# the reader refuses.

# **The nudge's own opening words.** `nudge-reply.py` emits one fixed sentence, and Cursor delivers it
# through the same channel as a typed prompt. Matching that prefix is the only signal available — the
# payload carries no "this came from a hook" flag.
HOOK_NUDGE = "your last reply broke the replying rules"

# **A message typed while Qwen runs a tool is part of the turn it interrupts.** Qwen delivers it as a new prompt
# that starts with this marker. Measured in organization on 2026-12-11 03:22:21: the reader's "yes. it works",
# typed mid-build, emptied the turn's reads and the next 7 edits and searches were refused for documents opened a
# minute earlier.
QWEN_MID_TURN = "[user message received during tool execution]"

# **Every way a person says yes, and nothing that only looks like it.** Measured: the reader typed `approve`
# and nothing happened, because the pattern accepted only `approved` — so the tool demanded one conjugation
# and the friction it exists to remove came straight back. `approve`, `approved`, `approves` and
# `I approve` all count. Still excluded: `approval` (a noun in "the approval process"), `unapproved`,
# and `yes`/`ok`/`go`, which appear in ordinary sentences.
APPROVED_WORD = re.compile(r"(?<![\w-])approv(?:e|ed|es)(?![\w-])", re.I)
NEGATION_BEFORE = re.compile(
    r"(?:\b(?:not|never|no|isn't|isnt|aren't|arent|wasn't|wasnt|don't|dont)\s*)$", re.I
)


# **Revoking is its own phrase, not a negation test.** `approved` sets the flag; `not approved`, `stop` and
# `cancel` clear it. Written as a separate pattern because `NEGATION_BEFORE` only looks at the words
# immediately before `approved`, which is the right test for reading a single message and the wrong one
# for asking "is this message a refusal?".
# **Exactly the words `rules.mdc` names.** Measured on 2026-12-06: the pattern also held `don't`, `do not`, `hold on`
# and `unapproved`, so "I don't understand step 2" cleared an approve the reader had not seen used; firewall's two
# clears were both `do not`.
REVOKE = re.compile(r"\b(?:not\s+approved|stop|cancel)\b", re.I)

# **A yes or a no is a short message.** Measured in `organization`: the reader typed `approve`, then Cursor delivered
# its 14,364-character subagent list as a user record — it says "do NOT substitute a different model" — and the
# approval was gone when the agent set the line, so the reader had to type it twice. Instructions written by a
# program are long; "stop" or "not approved" from a person is not.
#
# **The same limit now guards the approval itself.** Measured in `organization` on 2026-12-09: vega pasted the five
# questions the bot had asked her — one saying "an approved work order release" — and the 924-character message set
# the approval at 05:04:32, so the agent built on a plan she had not agreed to. A yes is typed, not pasted: four
# projects hold five such messages (924, 1,078 ×3, 2,018 characters), and every real approval on record is 23 to 174.
SHORT_MESSAGE_MAX_CHARS = 300


def is_hook_nudge(prompt: str) -> bool:
    """Whether this "prompt" is a hook's complaint rather than something the reader typed."""
    return prompt.strip().lower().startswith(HOOK_NUDGE)


def reader_approved(prompt: str) -> bool:
    """Whether the reader's message gives the word `approved`, and not `not approved`."""
    for found in APPROVED_WORD.finditer(prompt):
        if not NEGATION_BEFORE.search(prompt[:found.start()]):
            return True
    return False


def set_approval(given: bool, chat: str | None) -> None:
    """Give or take back the word, with the chat it was typed in.

    **Taking it back also withdraws what this chat's word already approved.** Measured on 2026-12-06: after a used
    `approve`, "stop" cleared only the unused flag, the gate still found this chat's plan and chat on record, and
    code edits went on. Every project whose approval came from this chat loses its record, so the gate refuses
    until a new `approve`. A payload with no chat names no record, and the records stay.
    """
    state = hookkit.approval_state()
    state["approved"] = given
    state["conversation"] = chat
    if not given and chat:
        chats = state.get("chats") if isinstance(state.get("chats"), dict) else {}
        plans = state.get("plans") if isinstance(state.get("plans"), dict) else {}
        for project in [name for name, kept in chats.items() if kept == chat]:
            chats.pop(project)
            plans.pop(project, None)
        state["chats"] = chats
        state["plans"] = plans
    try:
        hookkit.APPROVAL.write_text(json.dumps(state))
    except OSError:
        pass


def main() -> int:
    raw = sys.stdin.read()
    try:
        payload = json.loads(raw) if raw.strip() else {}
    except ValueError:
        return 0

    # Fail open and allow: a hook that cannot read its payload must never stop the reader typing.
    if not isinstance(payload, dict):
        print(json.dumps({"continue": True}))
        return 0

    prompt = payload.get("prompt")
    if isinstance(prompt, str) and prompt.strip():
        typed = prompt.strip()
        # **A hook's complaint must not replace the reader's words, and must not approve anything.**
        # Measured: the nudge that followed a reply was filed as the reader's prompt, wiping the `approved`
        # they had just typed. It is skipped entirely.
        if not is_hook_nudge(prompt):
            approving = reader_approved(typed)
            chat = hookkit.conversation(payload)
            # **A real prompt starts a new turn, so the record of what the last one did is emptied.** This is
            # the turn boundary the gates use. It lives here because this is the only event that sees the
            # reader's own words: a nudge is skipped above, so a nudge cannot wipe the evidence a turn has
            # already collected — which is exactly what the transcript did, measured, erasing a `Read` that
            # had just happened.
            # **`approve` continues the turn that wrote the plan.** Measured over six projects: 88 of 108
            # "not opened / not searched this turn" refusals came within five minutes of an approve, the agent
            # re-reading what it had read one message earlier. The plan's fingerprint still guards the code.
            if not approving and not typed.lower().startswith(QWEN_MID_TURN):
                hookkit.reset_journal(chat)
            # The flag outlives unrelated messages and is spent by the gate that uses it. Each change is logged
            # with the word and the length only — a prompt can hold a pasted password.
            revoke = REVOKE.search(typed)
            if approving and len(typed) <= SHORT_MESSAGE_MAX_CHARS:
                set_approval(True, chat)
                hookkit.record("approval", f"set: the reader's message ({len(typed)} characters) says approve "
                                           f"in chat {chat or '(unknown)'}")
            elif approving:
                # Logged, never acted on: a pasted question list is not a person saying yes.
                hookkit.record("approval", f"not set: `approve` in a {len(typed)}-character message is too long "
                                           "to be the reader answering")
            elif revoke and len(typed) <= SHORT_MESSAGE_MAX_CHARS:
                set_approval(False, chat)
                hookkit.record("approval", f"cleared: `{revoke.group(0)}` in a {len(typed)}-character message")
            elif revoke and hookkit.approval_state().get("approved") is True:
                hookkit.record("approval", f"kept: `{revoke.group(0)}` in a {len(typed)}-character message is "
                                           "too long to be the reader saying stop")

    # Always answered, even with nothing to record: the contract is "allow", and silence would
    # rely on some other layer's default rather than saying what this hook means.
    print(json.dumps({"continue": True}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
