"""Shared helpers for the workspace hooks.

**Why this file exists.** Every hook here was once written for one project and hard-coded that
project's name into its paths. That made the ritual useless to every other project in the workspace
and, worse, actively harmful: an edit inside one project was **denied** because a *different*
project's `WORKFLOW.md` happened to hold a placeholder. A guardrail that blocks work it does not
understand is a guardrail people switch off.

So the rules are the same for every project, and the *project* is derived from the work itself:

- an **edit** belongs to the project its path sits in;
- a **service restart** belongs to the project whose directory name matches the unit, else the one holding the
  unit's file or the folders it runs from.

**A project is governed only if it carries a `WORKFLOW.md`.** That is the whole opt-in: drop the file
in and the ritual applies; do not, and nothing is blocked. No configuration to keep in step, and no
project is jailed by another project's state.

**Nothing in here may raise into a hook.** A guardrail that crashes must fail the way its hook is
configured — not by taking the hook down with an exception. Every helper is total.
"""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime
from pathlib import Path

# The folder a copy governs is derived from where the copy sits; nothing here names a path.
ROOT = Path(__file__).resolve().parents[2]

# Where a project's documents live: the state file, the drawing, the flow file, the facts file, the changelog.
# **Not beside the code.** A project whose folder is a web root — `/var/www/html/<site>` — serves every file at
# its top level, so an `ARCHITECTURE.md` there is a download. Inside `.cursor/` they sit with the hooks, behind
# the one web-server rule `install.sh` asks for (`location ~ /\. { deny all; }`).
DOCS = ".cursor/docs"

# The file that opts a project in.
STATE_FILE = "WORKFLOW.md"

# The project's facts file: what an agent must know before touching the code. Cursor loads an `AGENTS.md` by
# itself only at the root, so `rules.mdc` — always loaded — sends every session to this one.
FACTS_FILE = "AGENTS.md"

# The names a project's drawing goes by, in the order they are looked for — `bot` keeps `AGENT_MEMORY.md` —
# and the design documents, which are the drawing and the flow file. Every hook and tool reads the names
# from here: a list kept beside the code that uses it drifts from the others.
DRAWINGS = ("ARCHITECTURE.md", "AGENT_MEMORY.md")
DESIGN_DOCS = (*DRAWINGS, "FLOW.md")

# The one command that puts a missing kit file back, for `{project}`. Measured: `git checkout` of a branch that
# did not track `.cursor/hooks/svn.py` deleted it, and the release gate died on `import svn` with a traceback.
# **The check is part of the line.** Measured in organization: run as a second, parallel call it read the folder
# while the install was still replacing it. `;`, not `&&`: install exits 1 for an undone setup step, and the check
# should still print.
REINSTALL = ("rm -rf /tmp/projecthook-main && curl -sL "
             "https://github.com/nicholasykp88/projecthook/archive/refs/heads/main.tar.gz | tar xz -C /tmp && "
             "bash /tmp/projecthook-main/.cursor/hooks/install.sh --force {project}; "
             "bash /tmp/projecthook-main/.cursor/hooks/install.sh --check {project}")

# Where a kit bug is reported. An installed copy is overwritten by the next `install.sh --force`, so a local fix
# is lost; the bug has to reach the source.
REPORT_BUG = "https://github.com/nicholasykp88/projecthook/issues"


def doc(project: Path, name: str) -> Path:
    """Where the document `name` of `project` lives. The one place that knows the folder."""
    return project / DOCS / name


# The installer's "not written yet" marker: a document holding one is a template, not a document.
# **Only a bare marker counts.** A document that describes the rule quotes the marker in backticks — the kit's
# own drawing and changelog do — and a plain substring search judged both to be templates. Measured: every code
# edit in the kit was refused as "still a template", and its changelog was never required in `Read:`. A real
# marker is an HTML comment and is never quoted.
TEMPLATE_MARKER = re.compile(r"(?<!`)<!-- TODO:")


def is_template(text: str) -> bool:
    """Whether a document still holds the installer's marker, ignoring a mention quoted in backticks."""
    return TEMPLATE_MARKER.search(text) is not None


def project_of_path(raw: str) -> Path | None:
    """The project a path belongs to: its first folder under the workspace root.

    `.../<project>/sub/x.py` -> `.../<project>`. A path at the workspace root itself, or outside it,
    belongs to no project and returns None — so a stray edit is never blamed on a neighbour.
    """
    if not raw:
        return None
    try:
        path = Path(raw).resolve()
    except (OSError, ValueError):
        return None
    try:
        relative = path.relative_to(ROOT)
    except ValueError:
        return None
    # **When the root is a project, everything beneath it is that project.** Measured in a real one:
    # `project_of_path('/scripts/organization/tests/test_presence.py')` returned the folder `tests`,
    # which carries no `WORKFLOW.md`, so `governed()` was False and every gate answered `allow`. An
    # agent could write code in any subfolder of a governed project and the approval rule never saw it.
    # The first-folder rule is right only for a workspace of projects.
    if doc(ROOT, STATE_FILE).is_file():
        return ROOT
    if len(relative.parts) < 2:
        return None
    return ROOT / relative.parts[0]


def project_of_unit(unit: str) -> Path | None:
    """The project a systemd unit belongs to.

    **The rule is a shape, not a list.** A unit is named after a folder, sometimes with a suffix:
    `<name>_<suffix>`, `<name>-<suffix>` and `<name>.service` all point at the folder `<name>`. The
    literal name is tried first, then the leading part, longest first — so a folder `alpha-worker`
    wins over a sibling `alpha`, and `beta_two` finds `beta`.
    """
    name = unit.strip()
    if not name:
        return None
    # **The literal name first.** Splitting on `_ - .` and rejoining with `_` looks for `my_proj` when
    # the folder is `my-proj`, and for `a_b` when it is `a.b`. Measured: a restart of a hyphenated
    # project matched no folder, so `project_of_unit` returned None and the release gate answered
    # `allow` to every deploy of it.
    if (ROOT / name).is_dir():
        return ROOT / name
    # **Cut at the separators the unit already has, longest prefix first.** The old loop split the name
    # and rejoined it with `_`, so `alpha-worker_x` looked for `alpha_worker` — a folder that does not
    # exist — and fell through to `alpha`: the wrong project. Removing separators instead broke
    # `alpha_worker`, which means "instance `worker` of `alpha`" and must not match `alpha-worker`.
    # Cutting the original string keeps both readings and invents no name.
    for cut in reversed([match.start() for match in re.finditer(r"[_\-.]", name)]):
        prefix = name[:cut]
        if prefix and (ROOT / prefix).is_dir():
            return ROOT / prefix
    # **A unit named for nothing here is found by where it lives and runs.** Measured in airouter on 2026-12-04:
    # `openapi` and `ai-watcher` are named for no folder, so nine restarts of airouter's code were asked as
    # "no enrolled project owns this" and never checked. Their unit files are links into `/scripts/airouter`.
    for folder in UNIT_DIRS:
        for candidate in (name, f"{name}.service"):
            owner = unit_owner(folder / candidate) if (folder / candidate).is_file() else None
            if owner is not None:
                return owner
    # **A workspace whose root is itself the project does not know about other projects.** When this
    # folder is opened on its own, there are no subfolders to match, so a naive fallback claims every
    # unit — and that is a guard blocking a neighbour's work, the exact failure this kit was built to
    # stop. Measured: from inside one project, restarting a *different* project's unit was **denied**
    # because this project's phase was PLAN.
    #
    # A unit belongs to a project only if it is named for it or for a folder in it. `alpha_two` and
    # `alpha-worker` still resolve inside a workspace of projects, where those folders exist.
    if not doc(ROOT, STATE_FILE).is_file():
        return None
    # **The root claims a unit only when the unit is named for the root**, compared with separators and
    # case removed — a folder `my-app` and a unit `my_app.service` are one project written two ways.
    # Measured: comparing the bare leading word instead broke `my-app`, because splitting on `-` gives
    # `my`; the project stopped claiming its own unit and its deploys were allowed. `beta` is still
    # refused for a project called `alpha`.
    if _plain(ROOT.name) and _plain(name).startswith(_plain(ROOT.name)):
        return ROOT
    return None


# Where systemd keeps unit files. On a computer without systemd (a Mac) neither exists, so no project has a service.
UNIT_DIRS = (Path("/etc/systemd/system"), Path("/lib/systemd/system"))
UNIT_PATH_LINE = re.compile(r"^\s*(?:WorkingDirectory|ExecStart)\s*=\s*[-@+!:]*(.*)$", re.M)


def unit_owner(unit_file: Path) -> Path | None:
    """The governed project in this workspace that owns a unit file, or None.

    The file's real place first (`openapi.service` is a link into `/scripts/airouter`), then each absolute path on
    its `WorkingDirectory=` and `ExecStart=` lines. A project outside the workspace is not this window's to judge.
    """
    try:
        places = [unit_file.resolve()]
        text = unit_file.read_text(errors="replace")
    except (OSError, ValueError):
        return None
    for line in UNIT_PATH_LINE.findall(text):
        places += [Path(word) for word in line.split() if word.startswith("/")]
    for place in places:
        project = owning_project(place)
        if governed(project) and (project == ROOT or ROOT in project.parents):
            return project
    return None


def _plain(text: str) -> str:
    """A name with separators and case removed, so folders and units compare as people write them."""
    return "".join(ch for ch in text.lower() if ch.isalnum())


def state_path(project: Path) -> Path:
    return doc(project, STATE_FILE)


def governed(project: Path | None) -> bool:
    """Whether this project has opted in by carrying a state file."""
    return project is not None and state_path(project).is_file()


def owning_project(path: Path) -> Path | None:
    """The nearest folder above `path` that carries a state file, or None when no project owns it.

    **`project_of_path` sees only the workspace.** Outside `ROOT` it returns None by design, so a file in a
    sibling project looked like a file in no project. Measured in `firewall`: an edit of
    `/scripts/organization/routers/calendar.py` was allowed by every hook, with no plan and no log line.

    The path itself is tried first, because a unit's `WorkingDirectory=` is the project folder.
    """
    for folder in (path, *path.parents):
        if state_path(folder).is_file():
            return folder
    return None


def field_pairs(text: str) -> list[tuple[str, str]]:
    """Every `Field: value` line in `text`, as (lower-cased name, value), in order.

    **This is the one place a field is parsed, and it exists because there were five.** Measured: `docs_commands`,
    `tested_result`, `log_pattern` (in two files) and `read_claim` each re-read the state file and stripped
    `-*+ ` by hand. When that parse was found wrong the same bug was fixed in some of them and left in others —
    the comment *"`read_claim` had exactly this bug and was fixed there; this parser kept it"* is that drift in
    the kit's own words.

    The bullet is not part of the name: the skeleton this kit hands out writes these fields as list items
    (`- Tested: …`), so the documented shape was the one that failed to parse.
    """
    pairs: list[tuple[str, str]] = []
    for line in text.splitlines():
        bulleted = line.strip().lstrip("-*+ ").strip()
        match = re.match(r"^([A-Za-z][A-Za-z ]*?)\s*:\s*(.*?)\s*$", bulleted)
        if match:
            pairs.append((match.group(1).strip().lower(), match.group(2)))
    return pairs


def field_lines(text: str, name: str) -> list[str]:
    """Every non-empty value for one field in `text`, in order.

    A field may repeat on purpose — `Docs:` is one command per line — so this returns a list rather than a
    single value.
    """
    wanted = name.lower().rstrip(":")
    return [value for field, value in field_pairs(text) if field == wanted and value]


def state_fields(project: Path, name: str) -> list[str]:
    """Every value for one field of a project's state file, in order.

    **A field may repeat, so a dict cannot carry it.** `Docs:` is one command per line; `read_state()` keeps
    the last value, which is right for `Phase` and wrong for `Docs`.
    """
    try:
        text = state_path(project).read_text(errors="replace")
    except OSError:
        return []
    return field_lines(text, name)


def read_state(project: Path) -> dict[str, str]:
    """The header fields of a project's state file, as a flat lower-cased map.

    `Phase: VERIFY` becomes `{"phase": "VERIFY"}`. A missing or unreadable file gives {} — the
    caller decides what that means, rather than this function guessing.

    **A field may be written as a markdown list item, and this function used to miss every one.**
    Measured on a real project: `- Tested: …` and `- Log: …` both came back `None`, while `Phase:` — written
    without a bullet — worked. The skeleton this kit hands out *shows* those fields as list items, so the
    documented shape was the one that did not parse. Four callers then grew their own scanner to work around
    it (`tested_result`, `log_pattern` in two files, `read_claim`), each with the same `lstrip("-*+ ")` line
    and each fixed separately when it broke — the duplication this kit's own rule 8 exists to prevent.

    Stripping the bullet here is the one place it belongs. `- `, `* `, `+ ` and nested `  - ` are all the
    same field to a reader, so they are the same field here.
    """
    try:
        text = state_path(project).read_text(errors="replace")
    except OSError:
        return {}
    # One parse, in `field_pairs`. A repeated field keeps its **last** value here, which is right for `Phase`
    # and `Approved`; a field that repeats on purpose (`Docs:`) is read with `state_fields` instead.
    return dict(field_pairs(text))


def section(text: str, heading: str) -> str:
    """The body under a `## heading` line, up to the next `## `, stripped.

    **The heading must start a line.** Measured on a real state file: it mentioned `## What I understood`
    inside its opening prose, and `text.find(heading)` matched that mention — so the gate read 486
    characters of explanation instead of the 1,415-character restatement below the real heading, and
    reported *"the restatement names no existing code"* for a file whose restatement was fine. A lookup
    fault described as a content fault is the worst kind: it blames the reader's work for the script's
    mistake.

    **The rest of the heading line is still skipped.** A heading reads
    `## What I understood  (agent: what you think was asked…)`, and taking everything after the phrase
    captured that parenthetical as if it were the body — measured: the placeholder test passed on a file
    that still held `- (not written yet)`, so the gate allowed every edit.
    """
    marker = -1
    offset = 0
    for line in text.splitlines(keepends=True):
        if line.startswith(heading):
            marker = offset
            break
        offset += len(line)
    if marker < 0:
        return ""
    body = text[marker + len(heading):]
    newline = body.find("\n")
    if newline >= 0:
        body = body[newline + 1:]
    end = body.find("\n## ")
    if end >= 0:
        body = body[:end]
    return body.strip()


# **The plan names the FLOW.md traces it touches.** Measured in organization: a release was accepted when a
# changed file was in *any* trace's `Involved:` line, so the chat files sat under trace 16b and trace 1 "Send a
# chat message" never got a list (4 of 20 traces had one). `Traces: 1, 16b` ties the change to its features.
TRACES_LINE = re.compile(r"^\W*traces:(.*)$", re.I | re.M)
TRACE_ID = re.compile(r"\b\d+[a-z]?\b")


def plan_traces(project: Path) -> list[str] | None:
    """The trace ids the plan's `Traces:` line names; [] for `Traces: none because …`; None when it has none.

    A placeholder (`<…>`) is no line, and words in brackets are not ids: `Traces: 1 (chat), 16b (support)`.
    """
    try:
        text = state_path(project).read_text(errors="replace")
    except OSError:
        return None
    found = TRACES_LINE.search(section(text, "## What I understood"))
    if found is None or is_skeleton(found.group(1)):
        return None
    value = found.group(1)
    if "none because" in value.lower():
        return []
    return TRACE_ID.findall(re.sub(r"\([^)]*\)", "", value)) or None


# **The drawing opens with an index of its own headings.** Measured: no design file had one — `organization`'s is
# 3,669 lines with 116 headings — and the firewall chat opened 15 of its drawing's 177 lines, never reaching the
# section that held the secrets rule it then broke. An entry is `- <heading>` or `- <heading> — <what it covers>`;
# the heading's own words come first because a heading may itself contain ` — `. Here, not in `check-drift.py`,
# because the setup warning asks the same question and two copies of one rule drift.
CONTENTS = "## Contents"
HEADING = re.compile(r"^#{2,3} (?P<title>.+?)\s*$")
CONTENTS_ENTRY = re.compile(r"^\s*[-*] (?P<text>.+?)\s*$")


def contents_problems(document: Path, text: str) -> list[str]:
    """One sentence per way the drawing's `## Contents` disagrees with its headings.

    Only the drawing is judged: `FLOW.md` already opens with its file map. A drawing still holding the
    starter marker, or with no headings, is skipped — there is nothing yet to index.
    """
    if document.name not in DRAWINGS or is_template(text):
        return []
    headings: list[str] = []
    in_fence = False
    for line in text.splitlines():
        if line.startswith("```"):
            in_fence = not in_fence
            continue
        found = HEADING.match(line)
        if found and not in_fence and line.strip() != CONTENTS:
            headings.append(found.group("title"))
    if not headings:
        return []
    index = section(text, CONTENTS)
    entries = [found.group("text") for found in map(CONTENTS_ENTRY.match, index.splitlines()) if found]
    problems: list[str] = []
    if not index:
        problems.append(f"{document.name}: has no `{CONTENTS}` — add it under the title, one line per heading "
                        "below: `- <heading> — <what it covers>`")

    def lists(entry: str, heading: str) -> bool:
        return entry == heading or entry.startswith(heading + " — ")

    problems += [f"{document.name}: `{CONTENTS}` does not list the heading `{heading}`"
                 for heading in headings if not any(lists(entry, heading) for entry in entries)]
    problems += [f"{document.name}: `{CONTENTS}` lists `{entry}`, which is no heading in the file"
                 for entry in entries if not any(lists(entry, heading) for heading in headings)]
    return problems


# **The reader types one phrase; the agent does the document step.** The reader: "you already have install-mustdo.txt
# and you found out user not set up prompt. Warning and cannot proceed. ask user … type Generate Architecture". The
# prompts stay in `install-mustdo.txt`; the agent reads the right one instead of the reader pasting it.
GENERATE = "Generate Architecture"
# SVN needs what only the reader knows, so the agent asks for it and writes the file. Said only in the hooks' lines:
# `install.sh` prints `svn.py check` to a terminal, where nobody is listening.
SVN_BY_CHAT = " Or give the AI the url, username and password or pem path in chat; it writes them."


def mustdo_problems(project: Path, with_svn: bool) -> list[str]:
    """One line per `install-mustdo.txt` step a file shows is not done, each naming the step and its fix.

    **One list, read by the installer and by the hooks.** `install.sh` printed these from its own copy; the
    setup warning in every reply asks the same question, and two copies of a list drift. `with_svn` adds STEP 4
    from `svn.problems()` and the checkout — files only, never the server, because a hook runs on every reply.
    `install.sh` passes False: its `svn.py check` also tries the server.
    """
    present = [name for name in DRAWINGS if doc(project, name).is_file()]
    drawing = present[0] if present else DRAWINGS[0]
    wanted = [STATE_FILE, drawing, "FLOW.md", FACTS_FILE]
    missing = [name for name in wanted if not doc(project, name).is_file()]
    problems: list[str] = []
    if missing:
        problems.append(f"STEP 2 — {', '.join(missing)} not in .cursor/docs/. Open the project itself in Cursor "
                        f"(File > New Window) and type `{GENERATE}` in its chat; the AI writes them (PROMPT A or B).")
    for name in wanted[1:]:
        if name in missing:
            continue
        try:
            text = doc(project, name).read_text(errors="replace")
        except OSError:
            continue
        if is_template(text):
            problems.append(f"STEP 3 — .cursor/docs/{name} is still a template (it holds TODO markers). Type "
                            f"`{GENERATE}` in the project's chat; the AI fills it from the code (PROMPT A or B).")
        elif contents_problems(doc(project, name), text):
            problems.append(f"STEP 3 — .cursor/docs/{name} has no complete `{CONTENTS}` index. Type `{GENERATE}` "
                            "in the project's chat; the AI writes it (PROMPT C).")
    try:
        state = state_path(project).read_text(errors="replace")
    except OSError:
        state = ""
    if state and not re.search(r"^Docs:.*check-drift\.py --check", state, re.M):
        problems.append("STEP 1 — WORKFLOW.md has no `Docs: python3 .cursor/hooks/check-drift.py --check .` line. "
                        "Run install.sh again; it writes the line.")
    if with_svn:
        try:
            import svn
        except ImportError:
            problems.append("STEP 1 — .cursor/hooks/svn.py is missing. Run install.sh again.")
        else:
            found = svn.problems(project)
            problems += [f"STEP 4 (SVN) — {line}{SVN_BY_CHAT}" for line in found]
            if not found and not svn.is_working_copy(project):
                problems.append("STEP 4 (SVN) — the project is not checked out yet — run: "
                                "python3 .cursor/hooks/svn.py checkout")
    return problems


# **The warning opens every reply while setup is unfinished.** The reader: "user might not setup SVN or PROMPT …
# we need to INFORM user like the TLDR, a warning style every time". Measured on 2026-12-02: bot, diagram and newbot
# each had STEP 2 and STEP 4 undone, visible only to whoever ran `install.sh --check`.
SETUP_WARNING = "⚠ SETUP NOT FINISHED:"


def setup_warning(project: Path) -> list[str]:
    """The lines a reply in `project` must open with, or [] when every step a file can prove is done."""
    if not governed(project):
        return []
    return [f"{SETUP_WARNING} {line}" for line in mustdo_problems(project, with_svn=True)]


PLACEHOLDER = "- (not written yet)"

# **A skeleton hint is a value that opens with `<…>`** — `Reused: <file>`, `Read: ARCHITECTURE.md — <the sections>`,
# ``Edge: `<a case` ``. A `<` inside a real sentence is not one. Measured in organization: a `Read:` line quoting
# `<img>` was refused six times as "names architecture.md but not what you read in it", the wrong reason.
SKELETON_HINT = re.compile(r"(?:^|[—–\-:§])\s*`?<")

# The blocks the release reset writes above the placeholder: history, not the next task's answer.
RELEASE_BLOCK = re.compile(r"^### (?:Last|Earlier) release\b.*?(?:\n\s*\n|\Z)", re.M | re.S)


def is_skeleton(value: str) -> bool:
    """Whether a plan value is still the template's hint rather than something written."""
    return SKELETON_HINT.search(value.strip()) is not None


def understood(project: Path) -> bool:
    """Whether the project's "What I understood" section holds a real answer.

    A project with no state file is not governed, so nothing is demanded of it.

    **The placeholder line is skipped, not fatal.** Measured in organization: after a release the reset leaves the
    placeholder under `### Last release`, and plan lines written above it were refused as an empty section.
    The release blocks and the template's hint lines do not count as an answer either.
    """
    if not governed(project):
        return True
    try:
        text = state_path(project).read_text(errors="replace")
    except OSError:
        return True
    body = RELEASE_BLOCK.sub("", section(text, "## What I understood"))
    written = [line for line in body.splitlines()
               if line.strip() and line.strip() != PLACEHOLDER and not is_skeleton(line.strip().lstrip("-*+ "))]
    return bool(written)


def tool_name(payload: dict) -> str:
    """The tool being called, whatever the payload calls it.

    The exact field name is not settled across versions, so every plausible one is tried rather than
    assuming. An empty answer means "could not tell".
    """
    for key in ("tool_name", "toolName", "tool", "name"):
        value = payload.get(key)
        if isinstance(value, str) and value:
            return value
    tool = payload.get("tool")
    if isinstance(tool, dict):
        for key in ("name", "toolName"):
            value = tool.get(key)
            if isinstance(value, str) and value:
                return value
    return ""


def edited_path(payload: dict) -> str:
    """The file this call writes, from whichever field the payload uses."""
    tool_input = payload.get("tool_input")
    if not isinstance(tool_input, dict):
        return ""
    for key in ("path", "file_path", "target_file", "notebook_path"):
        raw = tool_input.get(key)
        if isinstance(raw, str) and raw:
            return raw
    return ""

def log_line(log: Path, text: str, cap: int = 2000) -> None:
    """Append one line, trimming the file to its last `cap` lines first.

    Nothing else trims these logs. Measured before the cap existed, while they still held whole payloads:
    9.6 MB in 8,988 lines, growing for as long as the project lived. The trim is to one **below** the cap,
    because the line being written lands on top of it; trimming to the cap first left every file one line
    over (2,001 against 2,000).

    A log is evidence, never a reason to block work, so every failure is swallowed.
    """
    try:
        if log.is_file():
            lines = log.read_text(errors="replace").splitlines()
            if len(lines) >= cap:
                log.write_text("\n".join(lines[-(cap - 1):]) + "\n")
        with log.open("a") as handle:
            handle.write(text + "\n")
    except OSError:
        pass


# Every refusal, every question put to the reader, every nudge and every recorded release is one line here:
# when, which hook, what it decided, and the sentence it showed. **Never what a tool was handed or returned** —
# that carries whole files, and the logs this replaced held `config.yaml`, API key included.
DECISIONS = Path(__file__).resolve().parent / "decisions.log"


def record(decision: str, text: str) -> None:
    """Append one timestamped line to `decisions.log`: `<time> <hook> <decision> <text>`, tab-separated."""
    hook = Path(sys.argv[0]).name
    sentence = " ".join(text.split())
    log_line(DECISIONS, f"{datetime.now():%Y-%m-%d %H:%M:%S}\t{hook}\t{decision}\t{sentence}")


# **What counts as product code when a hook scans a project, and the folders it never scans.** One walker, shared:
# `gate-release.py` asks "did code change since the last deploy", `read-journal.py` asks "did this shell command
# change code". Two loops would drift on which folders they skip.
CODE_SCAN_SUFFIXES = {".py", ".js", ".ts", ".jsx", ".tsx", ".html", ".sql", ".css", ".sh"}
CODE_SCAN_SKIP = {"__pycache__", "node_modules", ".git", ".venv", "venv", ".cursor", "tests"}

# A `cd` in a shell command: the folder its later relative paths start from.
CHANGE_DIR = re.compile(r"(?:^|[;&|]\s*)\s*cd\s+['\"]?([^\s'\";&|]+)", re.M)


def code_changed_since(project: Path, when: float) -> list[Path]:
    """The product code files under `project` whose modification time is after `when` (epoch seconds)."""
    changed: list[Path] = []
    for path in project.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in CODE_SCAN_SUFFIXES:
            continue
        if any(part in CODE_SCAN_SKIP for part in path.parts):
            continue
        try:
            if path.stat().st_mtime > when:
                changed.append(path)
        except OSError:
            continue
    return changed


# **The turn journal, shared by the hooks that read it.**
#
# The transcript was the obvious place to check "what did this turn do", and it is wrong: measured on a
# live session, the file was 5,917,500 bytes and did not grow across eight samples over 24 seconds — it is
# written when the turn ends. So during the turn that matters it holds none of that turn's tool calls, and
# `gate-understanding.py` refused an edit whose `Read` had just happened. A hook's own nudge made it worse:
# the nudge arrives as a `user` record, and the turn boundary was found by the first `user` record, so one
# nudge erased the reads before it.
#
# `read-journal.py` records each tool call as it completes, and `remember-prompt.py` **empties the file** when
# the reader sends a real prompt. The turn boundary is therefore the file's contents, not a timestamp: no
# clock comparison, and a nudge — which `remember-prompt.py` already refuses to file as the reader's prompt —
# cannot clear it. That is what makes the evidence survive both failures.
JOURNAL = Path(__file__).resolve().parent / "reads.log"


def journal_entries() -> list[tuple[str, str]] | None:
    """This turn's journaled calls as (tool, detail), oldest first, or None when there is no journal.

    `None` means "cannot tell": the journal is written by a hook, so a project that has not installed this
    version has none. The caller must treat that as permission to continue, or an upgrade would refuse every
    edit until the next prompt. An **empty** list is different and is a real answer: the reader has prompted,
    so the file exists, and nothing has been done yet this turn.
    """
    try:
        text = JOURNAL.read_text(errors="replace")
    except OSError:
        return None
    found: list[tuple[str, str]] = []
    for line in text.splitlines():
        parts = line.split("\t", 1)
        if len(parts) == 2:
            found.append((parts[0], parts[1]))
    return found


def pending_reply_note() -> str:
    """The reply checker's last note that has not reached the agent yet, or "".

    A `ReplyNote` line is cancelled by a later `ReplyNoteSent`; a newer note replaces an older one. The note is
    stored as a JSON string, because it can hold line breaks and the journal is one call per line.
    """
    pending = ""
    for tool, detail in journal_entries() or []:
        if tool == "ReplyNote":
            pending = detail
        elif tool == "ReplyNoteSent":
            pending = ""
    try:
        note = json.loads(pending) if pending else ""
    except ValueError:
        return ""
    return note if isinstance(note, str) else ""


def journal_reply_note(note: str) -> None:
    """Leave a note for the agent's next turn, in the journal's one-line form."""
    log_line(JOURNAL, "ReplyNote\t" + json.dumps(note))


def reset_journal() -> None:
    """Mark the start of a new reader turn. Called by `remember-prompt.py`, never by a nudge.

    **The reply checker's unsent note survives the reset.** It is written when a turn ends and read at the next
    turn's first tool call, so the reader's prompt falls between the two.
    """
    note = pending_reply_note()
    try:
        JOURNAL.write_text(f"ReplyNote\t{json.dumps(note)}\n" if note else "")
    except OSError:
        pass


# **The reader's approval, shared by the hook that records it and the gate that spends it.** `approved` is the
# word, given and not yet used; `conversation` is the chat it was typed in; `plans` and `chats` hold, per
# project, the fingerprint of the restatement the last spent word covered and the chat that word came from.
APPROVAL = Path(__file__).resolve().parent / ".approval.json"


def conversation(payload: dict) -> str | None:
    """The chat this hook call belongs to (Cursor's `conversation_id`), or None when the payload has none.

    **An approval belongs to the chat it was typed in.** Measured in `firewall`: a project released without a
    restart never had its state reset, so the plan approved on 2026-11-28 still matched on 2026-12-01, and a
    new chat could have edited code on it. None means an older Cursor: the gate then cannot tell chats apart.
    """
    found = payload.get("conversation_id")
    return found if isinstance(found, str) and found else None


def approval_state() -> dict:
    """The approval file's content, or an empty dict when there is none or it cannot be read."""
    try:
        data = json.loads(APPROVAL.read_text(errors="replace"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def read_payload() -> dict:
    """The hook payload on stdin, or {} when it is not JSON.

    Every hook must survive garbage here: an unparseable payload is a bug in the caller, and blocking
    work because of it would be the guardrail's fault, not the programmer's.
    """
    try:
        raw = sys.stdin.read()
    except (OSError, ValueError):
        return {}
    try:
        payload = json.loads(raw) if raw.strip() else {}
    except ValueError:
        return {}
    return payload if isinstance(payload, dict) else {}


def allow() -> int:
    print(json.dumps({"permission": "allow"}))
    return 0


def missing_payload(payload: dict, needs: str) -> int | None:
    """Refuse, or None, when a guard was handed a payload it cannot judge.

    **Measured: all four guards answered `allow` to an empty payload**, so `failClosed: true` protected a
    crash and nothing protected a *missing* event. One changed payload shape would switch the kit off and
    say nothing — the worst failure mode for a tool whose only job is to refuse.

    A guard is called by Cursor with a payload for the event it registered on: a write tool always carries
    `tool_name`, and a shell command always carries `command`. An empty payload therefore means the
    invocation is broken, not that there is nothing to do.

    Returns `None` when the payload is usable, so a caller reads as:

        refusal = hookkit.missing_payload(payload, "tool_name")
        if refusal is not None:
            return refusal
    """
    if payload.get(needs):
        return None
    return deny(
        "This guard received no payload, so it could not check what was about to happen. The action was "
        "refused rather than allowed unchecked. Restart the agent; if it repeats, the hook's payload shape "
        "has changed.",
        f"Action refused: empty payload, no {needs!r}. This hook is registered for an event that always "
        "carries it, so the invocation is broken. Refusing is deliberate — a guard that cannot judge must "
        "not allow.",
    )


def deny(user_message: str, agent_message: str) -> int:
    """Refuse the action, with a sentence for the reader and one for the agent."""
    record("deny", user_message)
    print(json.dumps({"permission": "deny", "user_message": user_message,
                      "agent_message": agent_message}))
    return 0


def ask(user_message: str, agent_message: str) -> int:
    """Put the action to the reader: Cursor shows `user_message` and runs the action only if they allow it."""
    record("ask", user_message)
    print(json.dumps({"permission": "ask", "user_message": user_message,
                      "agent_message": agent_message}))
    return 0
