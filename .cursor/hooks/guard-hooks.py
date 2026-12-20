#!/usr/bin/env python3
"""Refuse edits to the guardrails themselves.

**Why this exists.** Every hook in this folder can be edited by the agent it governs. That is a
guardrail with a door in it: the cheapest way past an inconvenient rule is to change the rule. The
Cursor hooks documentation recommends exactly this guard, and it is the one nobody adds until it
matters.

**What is protected.** The hook scripts, `hooks.json`, and this file — so a deny cannot be undone by
weakening the thing that denies. The **whole `hooks/` folder** is protected rather than a list of
filenames, because a new guard would otherwise be unprotected on the day it was added.

**The rules folder is protected too, and it was measured open.** A `StrReplace` of `.cursor/rules/
rules.mdc` was allowed while the hooks were refused, because the suffix check named only `.py` — so an
agent could rewrite the instructions it is told to follow. `.mdc` is protected now, on the tool path and
the shell path alike.

**What is not.** A project's `WORKFLOW.md`, its `AGENTS.md`, and its own `.md` files: those are the
reader's notes, and the state file is where an approval is recorded. The gate that fills them must never
be able to jail the writer.

**This hook fails closed.** If it crashes, the edit is refused: a guard whose failure opens the door
is not a guard. That is the one place in this kit where that trade is right.

**It also runs on shell commands.** A tool-call guard alone was measured to be open: `Write` to
`gate-release.py` was refused, while the same file written by a shell redirection was allowed, because
this hook was registered on `preToolUse` only and a `Shell` call is not one of those tools. So it is
registered on `beforeShellExecution` too. **There it asks rather than refuses:** a command that appears to write
into `.cursor/` is put to the reader with the command shown, because the reader asked to approve kit changes
instead of pasting them. A command that writes a file the gates trust is still refused outright.

**It also asks before a command runs `sudo` or `svnadmin`.** Those act beyond the project — root on this
machine, or the repositories every project shares. Measured in `organization` on 2026-11-26: after "you do",
the agent ran `sudo` with a colleague's password on the company SVN server, then created a repository there
with `svnadmin`, and no hook saw either — the decision log has no line for them. Asked, not refused: the reader
may well want it done, but they must see the command first.

**What that cannot do.** A command's effect cannot be read reliably from its text. Measured, all
allowed: `patch -p1 < file` and `git apply` (the target paths are inside the patch file, not the
command), `python3 -c` writing whatever it likes, a path built from a variable. A `patch` or `git apply`
that also mentions `.cursor` is now asked; one run from a folder the command never names is not. This closes the
ordinary routes — a redirection, `cp`, `mv`, `rm`, `install`, `tee`, `sed -i` naming a `.cursor` path —
and states the gap rather than pretending it is shut.

**The gap that remains is a permissions problem, not a regex problem.** If an agent must not write
`.cursor/`, the file mode is what enforces it: `chattr +i` on the hooks folder, or ownership by a
user the agent does not run as. A guard that reads command text catches the careless case, which is
the one that actually happens; it cannot stop a determined one, and saying so is the point.
"""

from __future__ import annotations

import re
import shlex
import sys
from pathlib import Path

import hookkit

try:
    import svn
except ImportError:
    svn = None

HOOKS = Path(__file__).resolve().parent
QWEN_SETTINGS = HOOKS.parent.parent / ".qwen" / "settings.json"

# Only writes are gated. Reading the guardrails is not a risk.
EDITING = {"Write", "StrReplace", "Edit", "Delete", "EditNotebook", "NotebookEdit"}

# **The state a gate reads, which an agent therefore must not write.** Each of these decides something the
# reader was asked for — the approval word, the record of what this turn did — or records what the gates
# decided. Measured: without this list an agent wrote `.approval.json`
# itself, set `Approved: yes`, and edited code — a complete bypass of the approval gate, demonstrated end to end.
PROTECTED_STATE = {
    ".approval.json",
    "reads.log",
    "decisions.log",
    ".last-reply.json",
    ".reload-alarm",
}

# A shell command that writes into `.cursor/`.
#
# **The destination decides, not the mention.** `cp .cursor/hooks/x.py /tmp/backup/` is a backup and
# must pass; `cp /tmp/x.py .cursor/hooks/x.py` is a write and must not. So the two families are
# matched differently: `rm`, `sed -i`, `truncate` and `chmod` act on their own argument, while `cp`,
# `mv` and `install` are judged by their **last** argument. Measured before this split: backing a hook
# up to `/tmp` was refused, which would have taught the next reader to stop taking backups.
# `[^|&;\n]` and not `[^|&;]`: a character class that matches newline let the verb on one line pair
# with a `.cursor` path three lines later, inside a heredoc of Python. Measured: a script whose *text*
# mentioned a hooks path was refused because an earlier line held `cp`. One line per segment, or the
# guard argues with prose. `>` followed by `=` is a comparison, not a redirect — measured: a read-only
# `awk '$1 >= "2026-11-28"' decisions.log` was refused as a write to the record.
# Of `.qwen/`, only `settings.json` governs the session (it lists the hooks); `.qwen/tmp` is Qwen's scratch.
# A path into another plain name under `.qwen/` does not match; `.qwen`, `.qwen/`, a wildcard like `.qwen/*` and a
# `..` back out still do, because they can reach the settings. Measured: organization's `rm -rf .qwen/tmp` was put
# to the reader.
QWEN_GUARDED = r"\.qwen(?!/(?!settings\.json|\.\.)[\w.-]+(?:[\s'\"]|$|/(?![^\s'\"]*\.\.)))"
SHELL_WRITE_ANYWHERE = re.compile(
    r"(?:>>?(?!=)|\btee\b|\brm\b|\bsed\s+-i|\bperl\s+-pi|\btruncate\b|\bdd\b|\bchmod\b|\bchown\b)"
    rf"[^|&;\n]*(?:\.cursor\b|{QWEN_GUARDED})",
    re.I,
)
# The last word of a `cp`/`mv`/`install` command, which is its destination — up to the next `|`, `&`, `;` or line
# break, so `cp x .cursor/hooks/y.py; echo done` is judged by `.cursor/hooks/y.py`.
LAST_ARG = re.compile(r"\b(?:cp|mv|install|ln)\b([^|&;\n]*)", re.I)

# A shell write that names a file the gates trust. Never put to the reader: an `allow` clicked in passing would
# forge their approval or this turn's record of reads. Matched by name, without `.cursor`, because
# `cd .cursor/hooks && echo x > reads.log` names the folder before the verb.
SHELL_WRITE_STATE = re.compile(
    r"(?:>>?(?!=)|\btee\b|\brm\b|\bsed\s+-i|\bperl\s+-pi|\btruncate\b|\bdd\b)[^|&;\n]*"
    r"(?:" + "|".join(re.escape(name) for name in sorted(PROTECTED_STATE)) + r")",
    re.I,
)

# `patch` or `git apply` as a command. The files it writes are inside the patch, not on the command line, so a
# command that also mentions `.cursor` is put to the reader. Measured: `cd .cursor && patch -p1 < x.patch` was
# allowed with no question.
APPLIES_PATCH = re.compile(r"(?:^|[\s;&|(])(?:patch|git\s+apply)\s")

# `sudo` or `svnadmin` as a word of the command, also inside quotes — `ssh host 'sudo …'` and a Python list
# `["ssh", host, "sudo", "-S", …]` both run it, and inside `python3 -c "…"` that list's quotes are `\"`.
ADMIN_COMMAND = re.compile(r"(?:^|[\s;&|(`'\"])(?:sudo|svnadmin)(?=[\s'\",)\\]|$)")


# **What SVN cannot undo is asked; what it can is not.** The reader, 2026-12-11: "we have svn, why we so affraid to
# not let ai to do things?" — so Qwen runs in `yolo` and this guard asks only before a command or an edit that
# reaches what SVN does not keep: a name the project ignores (organization: `data`, `config.yaml`, `certs`) or a
# path outside the project. Measured in Qwen 0.29.7: a hook's `ask` is shown to the reader in `yolo` too.
# Programs that only read what they are named: a part run by one of these writes nothing but its `>` target.
READS_ONLY = {"grep", "egrep", "rg", "wc", "cat", "head", "tail", "ls", "stat", "diff", "file", "du", "echo",
              "printf", "cd", "test", "md5sum", "sha256sum", "svn", "svnversion", "true"}
# Outside a project, these hold nothing a project needs back: scratch copies, devices, the hosts' own notes.
SCRATCH = (Path("/tmp"), Path("/dev"), Path.home() / ".qwen", Path.home() / ".cursor",
           Path.home() / ".local" / "state" / "cursor")
SEPARATORS = {"&&", "||", ";", "|", "&", "(", ")", "\n"}
REDIRECTS = {">", ">>", "&>", ">|"}


def names_ignored(word: str, names: set[str]) -> bool:
    """Whether `word` names one of `names`: the whole word, or inside it after a quote, `/`, `=` or `(` and before
    `/`, a quote or `)` — `connect('data/app.db')`. A name followed by a space is prose: `-m "fix data export"`."""
    for name in names:
        if word.strip("'\"") == name or word.startswith(f"{name}/") or word.startswith(f"./{name}"):
            return True
        if re.search(rf"(?<![^\s'\"/=(]){re.escape(name)}(?![^/'\")])", word):
            return True
    return False


def outside(word: str, project: Path) -> bool:
    """Whether `word` is an absolute path outside `project` and outside `SCRATCH`."""
    word = word.strip("'\"")
    if not word.startswith(("/", "~")):
        return False
    try:
        path = Path(word).expanduser().resolve()
    except (OSError, ValueError):
        return True
    return not any(path.is_relative_to(root) for root in (project, *SCRATCH))


def in_scratch(word: str, base: Path, project: Path) -> bool:
    """Whether `word`, resolved from `base`, lies under `SCRATCH` or the project's `.qwen/tmp` — Qwen's own scratch.

    Measured in organization 18:04–18:11: it ignores `.qwen` in SVN, so a `.qwen` inside any word matched as an
    ignored name — a temp page under `.qwen/tmp` and a `find` in Qwen's memory folder were asked as "cannot be
    undone". A `..` or a link out resolves elsewhere and is judged as before. Inside the project only `.qwen/tmp`
    counts: a project may itself live under `/tmp`."""
    try:
        path = (base / Path(word.strip("'\"")).expanduser()).resolve()
    except (OSError, ValueError):
        return False
    if path.is_relative_to(project.resolve()):
        return path.is_relative_to((project / ".qwen" / "tmp").resolve())
    return any(path.is_relative_to(root) for root in SCRATCH)


def not_undoable(command: str, cwd: Path) -> str:
    """What in a shell command SVN could not undo, or "" — an ignored name or an outside path that a writing part
    names, a `>` target of either, or any writing part after a `cd` into one."""
    project = hookkit.owning_project(cwd) or hookkit.ROOT
    names = svn.ignored_names(project) if svn is not None else set()
    try:
        # A line break ends a command as `;` does; inside quotes the `;` stays part of the word.
        lexer = shlex.shlex(command.replace("\n", " ; "), posix=True, punctuation_chars=True)
        lexer.whitespace_split = True
        words = list(lexer)
    except ValueError:
        # A heredoc or an open quote: judged as one writing part, word by word.
        words = ["sh", *command.split()]

    def reached(word: str) -> bool:
        if in_scratch(word, cwd, project):
            return False
        return names_ignored(word, names) or outside(word, project)

    parts: list[list[str]] = [[]]
    for word in words:
        if word in SEPARATORS:
            parts.append([])
        else:
            parts[-1].append(word)
    inside_untracked = False
    for part in parts:
        if not part:
            continue
        for index, word in enumerate(part[:-1]):
            if word in REDIRECTS and reached(part[index + 1]):
                return part[index + 1]
        program = Path(part[0]).name
        if program == "cd":
            inside_untracked = inside_untracked or any(reached(word) for word in part[1:])
            continue
        if program in READS_ONLY:
            continue
        if inside_untracked:
            return " ".join(part)[:80]
        # A copy is judged by its destination: `cp data/app.db /tmp/t.db` takes a scratch copy.
        arguments = part[-1:] if program == "cp" else part[1:]
        # An owner change loses no content and another `chown` reverses it, so an ignored name is not asked; a
        # path outside the project still is. Measured: `gate-release.py` refused organization's restart at 17:05
        # saying "`chown`, then restart", and this guard then asked twice for that `chown`.
        owner_only = program in ("chown", "chgrp")
        for word in arguments:
            if outside(word, project) if owner_only else reached(word):
                return word[:80]
    return ""


# **The reader's words in FLOW.md are removed only with the reader's click.** A `Reader said (N): "…"` line is what
# the next change to that feature is held to; an AI that disagreed with it could otherwise delete it.
SHELL_WRITE_FLOW = re.compile(
    r"(?:>>?(?!=)|\btee\b|\brm\b|\bsed\s+-i|\bperl\s+-pi|\btruncate\b|\bdd\b|\bcp\b|\bmv\b)[^|&;\n]*\bFLOW\.md\b")


def reader_words(text: str) -> list[str]:
    """The `Reader said (N): …` lines of a FLOW.md text, stripped."""
    return [line.strip() for line in text.splitlines()
            if (found := hookkit.BEHAVIOUR_LINE.match(line)) and found.group("kind") == "Reader said"]


def lost_reader_words(path: Path, payload: dict) -> list[str]:
    """The `Reader said` lines of FLOW.md at `path` that this edit removes or rewords."""
    try:
        before = path.read_text(errors="replace")
    except OSError:
        return []
    after = "" if hookkit.tool_name(payload) == "Delete" else hookkit.text_after_edit(path, payload)
    if after is None:
        return []
    kept = set(reader_words(after))
    return [line for line in reader_words(before) if line not in kept]


def writes_into_hooks(command: str) -> bool:
    """Whether a shell command appears to write into `.cursor/`.

    Judged from the text, which is all a `beforeShellExecution` hook is given. A path assembled from
    a variable, or written by an interpreter one-liner, is out of reach — see the docstring. The point
    is to remove the ordinary route, so that "I only edited it from a tool call" stops being a
    distinction the guard cannot see.
    """
    if not command:
        return False
    if SHELL_WRITE_ANYWHERE.search(command):
        return True
    # `cp a b`, `mv a b`, `install -m 755 a b`: only the destination can be a write. A copy into a throwaway
    # kit under `/tmp` is not this project's guardrail — its hooks run only in a window opened on that folder —
    # so it is not asked; the resolved path decides, so `/tmp/../` or a link out of `/tmp` still is.
    for segment in command.split("&&"):
        for line in segment.splitlines():
            for found in LAST_ARG.finditer(line):
                words = found.group(1).split()
                if not words or (".cursor" not in words[-1] and not re.search(QWEN_GUARDED, words[-1])):
                    continue
                destination = Path(words[-1].strip("'\""))
                resolved = destination.resolve()
                throwaway = (destination.is_absolute() and resolved.is_relative_to("/tmp")
                             and not resolved.is_relative_to(hookkit.ROOT))
                if not throwaway:
                    return True
    return False


def writes_state(command: str) -> bool:
    """Whether a shell command appears to write a file in `PROTECTED_STATE`.

    `cp` and `mv` are judged by their destination, as in `writes_into_hooks`: copying the log out is a backup.
    """
    if SHELL_WRITE_STATE.search(command):
        return True
    for segment in command.split("&&"):
        for line in segment.splitlines():
            for found in LAST_ARG.finditer(line):
                words = found.group(1).split()
                if words and Path(words[-1]).name in PROTECTED_STATE:
                    return True
    return False


def main() -> int:
    payload = hookkit.read_payload()

    # **Refuse a payload it cannot judge, and this hook listens on two events.** Measured: an empty
    # payload returned `allow`, so one changed shape would switch this guard off silently. But it is
    # registered on `preToolUse` *and* `beforeShellExecution`, so requiring one field would refuse the
    # other event's perfectly good payload. It needs either a tool name or a command, and nothing else.
    if not (payload.get("tool_name") or payload.get("command")):
        return hookkit.deny(
            "The hook guard received no payload, so it could not check what was about to happen. The "
            "action was refused rather than allowed unchecked. Reload the window.",
            "Action refused: empty payload, with neither a `tool_name` nor a `command`. This guard is "
            "registered on `preToolUse` and `beforeShellExecution`, both of which always carry one of "
            "them, so the invocation is broken. Refusing is deliberate — a guard that cannot judge must "
            "not allow.",
        )

    command = payload.get("command")
    if isinstance(command, str) and writes_state(command):
        return hookkit.deny(
            "A shell command may not write the files that record your approval, this turn's reads, the "
            "gates' decisions, or the reply being judged.",
            "Command refused: it writes `.approval.json`, `reads.log`, `decisions.log` or `.last-reply.json`. The gates trust "
            "those files, so they are never put to the reader — the hook that owns each one writes it.",
        )
    # **A write into `.cursor/` is put to the reader, not refused.** Measured: refusing it meant every kit release
    # ended with the agent asking the reader to paste a command it could have run — the reader asked for the
    # question instead. Cursor shows the exact command and runs it only if they allow it, as `gate-release.py`
    # does for a restart. Self-approval through a shell write is refused by `gate-understanding.py`, which is
    # registered on this event too.
    if isinstance(command, str) and (
        writes_into_hooks(command) or (APPLIES_PATCH.search(command) and ".cursor" in command)
    ):
        return hookkit.ask(
            f"This command writes into `.cursor/` or `.qwen/` — the hooks, rules or documents that govern this session:\n"
            f"    {command.strip()[:300]}\nAllow it?",
            "Command put to the reader: it writes into `.cursor/` or `.qwen/`. Say beforehand what it changes and why; it "
            "runs only if they allow it.",
        )
    if isinstance(command, str) and SHELL_WRITE_FLOW.search(command):
        project = hookkit.owning_project(Path(str(payload.get("cwd") or hookkit.ROOT))) or hookkit.ROOT
        try:
            held = reader_words(hookkit.doc(project, "FLOW.md").read_text(errors="replace"))
        except OSError:
            held = []
        if held:
            return hookkit.ask(
                f"This command writes FLOW.md, which keeps your own words for each feature (`Reader said`):\n"
                f"    {command.strip()[:300]}\nAllow it?",
                "Command put to the reader: it writes FLOW.md, whose `Reader said` lines only the reader removes. "
                "Edit FLOW.md with the editor tools instead, or say beforehand which lines change and why.",
            )
    if isinstance(command, str):
        cwd = Path(str(payload.get("cwd") or hookkit.ROOT))
        reached = not_undoable(command, cwd)
        if reached:
            return hookkit.ask(
                f"This command reaches `{reached}`, which SVN does not keep — it cannot be undone from SVN:\n"
                f"    {command.strip()[:300]}\nAllow it?",
                f"Command put to the reader: it names `{reached}` — a name the project's SVN ignores, or a path "
                "outside the project. Say beforehand what it changes there; it runs only if they allow it.",
            )
    if isinstance(command, str) and ADMIN_COMMAND.search(command):
        return hookkit.ask(
            f"This command runs `sudo` or `svnadmin` — it acts as root, or on the SVN repositories every project "
            f"shares:\n    {command.strip()[:300]}\nAllow it?",
            "Command put to the reader: it runs `sudo` or `svnadmin`. Say beforehand which machine it acts on and "
            "why; it runs only if they allow it.",
        )

    if hookkit.tool_name(payload) not in EDITING:
        return hookkit.allow()

    target = hookkit.edited_path(payload)
    if not target:
        return hookkit.allow()

    try:
        path = Path(target).resolve()
    except (OSError, ValueError):
        return hookkit.allow()

    # **The rules folder is guarded as well as the hooks folder.** Measured: a `StrReplace` of
    # `rules.mdc` was allowed, because only `.py` and `hooks.json` were protected — so an agent could
    # rewrite the instructions it is told to follow. The rules are not a note from the reader; they are
    # the directive. `AGENTS.md`, `WORKFLOW.md` and a project's own `.md` files stay writable, because
    # those are the reader's notes and where an approval is recorded.
    rules_dir = HOOKS.parent / "rules"
    in_hooks = HOOKS == path or HOOKS in path.parents
    in_rules = rules_dir == path or rules_dir in path.parents
    # Qwen Code's hooks live in `.qwen/settings.json`: an agent that could rewrite it would switch the kit off.
    is_config = (path.name == "hooks.json" and path.parent == HOOKS.parent) or path == QWEN_SETTINGS
    if not (in_hooks or in_rules or is_config):
        if path.name == "FLOW.md":
            lost = lost_reader_words(path, payload)
            if lost:
                quoted = "\n".join(f"    {line[:300]}" for line in lost[:10])
                return hookkit.ask(
                    f"This edit removes or rewords your own words in FLOW.md:\n{quoted}\nAllow it?",
                    "Edit put to the reader: it removes or rewords a `Reader said` line. Those are the reader's "
                    "words, kept until they change them — when a behaviour changes, add a new `Reader said` line "
                    "and keep the old one.",
                )
        project = hookkit.owning_project(path.parent) or hookkit.ROOT
        names = svn.ignored_names(project) if svn is not None else set()
        try:
            parts = path.relative_to(project).parts
        except ValueError:
            parts = ()
        if in_scratch(str(path), project, project):
            return hookkit.allow()
        if any(part in names for part in parts) or outside(str(path), project):
            return hookkit.ask(
                f"This edit changes `{path}`, which SVN does not keep — it cannot be undone from SVN. Allow it?",
                "Edit put to the reader: the file is one the project's SVN ignores, or outside the project. Say "
                "beforehand what changes in it; it is written only if they allow it.",
            )
        return hookkit.allow()

    # Documentation and logs are not guardrails: a note cannot enforce anything, and refusing it
    # stops the kit explaining itself. Code a hook runs, the config, and any rule file are protected.
    protected_suffixes = {".py", ".mdc"}
    if path.suffix.lower() not in protected_suffixes and not is_config:
        # **The files the gates trust are guardrails too, and this was measured open.** With the
        # suffix test alone, `Write` to `.approval.json` was **allowed** — so an agent wrote
        # `{"approved": true}` itself, set `Approved: yes`, and edited code: **the reader's approval was
        # never needed.** Demonstrated end to end in a throwaway project before this line existed.
        # `reads.log` is the same class of file: `gate-understanding.py` now trusts it for "was this
        # document opened", so an agent that can write it can claim reads it never made.
        #
        # Named, not by suffix, because the distinction is what the file *decides*, not what it ends in:
        # `.approval.json` shares `.json` with nothing that matters, and
        # `README.md` shares `.md` with `rules.mdc`. A suffix cannot tell evidence from a note.
        if path.name in PROTECTED_STATE:
            return hookkit.deny(
                "That file records what the reader decided, and an agent may not write it. Ask the "
                "reader to approve, or let the hook that owns it record the decision.",
                "Edit refused: this file is state the gates read — an approval, the reader's prompt, the "
                "record of this turn's reads, or the log of what the gates decided. An agent writing it "
                "would be granting itself the very thing the reader is asked for, or rewriting the evidence "
                "against it. Only the hooks that own these files write them.",
            )
        return hookkit.allow()

    # **A kit bug found in an installed copy belongs upstream.** Measured on a Mac: the agent found real bugs in
    # `verify.sh` and offered to fix them locally — a fix the next `install.sh --force` would erase.
    return hookkit.deny(
        "The hooks in `.cursor/hooks/` are the guardrails, and an agent may not edit its own. "
        f"If this is a bug in the kit, report it at {hookkit.REPORT_BUG} with the failing lines — never "
        "`svn.conf`, a key, or `decisions.log`.",
        "Edit refused: `.cursor/hooks/` holds the hooks that govern this workspace, including this "
        "one. Changing them from a tool call would let the agent weaken the rules that apply to it. "
        "If you found a kit bug, do not offer to patch this copy — the next install overwrites it. Tell the "
        f"reader to report it at {hookkit.REPORT_BUG}, and give them the failing lines to paste.",
    )


if __name__ == "__main__":
    sys.exit(main())
