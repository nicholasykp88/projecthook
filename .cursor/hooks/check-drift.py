#!/usr/bin/env python3
"""Check what a design document claims against the code it names.

**Why this exists.** A drawing that is wrong is worse than no drawing: the next reader — or the next
agent — trusts it and builds on a stale rule. Measured on this kit's own projects: `organization`'s
`ARCHITECTURE.md` cited `base.html:24` while the file is `templates/base.html`, and 28 rows of a file map
stated line counts that only `doclines.py --check` could confirm — a script that existed, whose docstring
said "for `Docs:` in WORKFLOW.md", and that **nothing ever ran**. Rule 6 says document in the same change;
this is the only part of it a script can actually verify.

**What is checked, and what is not.** Two claims are provable from a file on disk:

- a **file map row** — `| `db.py` | 1709 | what it owns |` — where the stated count must match the file;
- a **citation** — `db.py:230` — where the file must exist and have that many lines;
- the drawing's **`## Contents`** — every `##` and `###` heading listed, and no entry for a heading that is gone.

And one omission, printed without `--check` and never failing it: every source file, `README.md` and project note
the documents never mention, one line per folder they do not name — the list `Update Architecture` (PROMPT D in
`install-mustdo.txt`) works through. Measured on 2026-12-04: the documents left out 20 places in diagram, 11 in
newbot and 19 in organization, among them organization's `static/events.js` and two page templates.

Nothing here can judge whether a sentence is still *true*. A function can change behaviour and keep its
length, and a rule can be rewritten wrong in prose no tool will catch. Those are named in `README.md` as
the limit; a check that pretended to cover them would be the worse failure.

**It only reports what it can prove.** A citation naming a file that does not exist *anywhere* is
reported; one naming a file this project does not carry is skipped, because a document may legitimately
describe another folder. A project whose documents make no such claims passes, and is told so.

    python3 check-drift.py <project>            print every stale claim and what the documents leave out, exit 0
    python3 check-drift.py --check <project>    exit 1 if any, for `Docs:` in WORKFLOW.md
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import hookkit

# `| `db.py` | 1709 | what it owns |` — the file, then a bare number, then the description.
MAP_ROW = re.compile(r"^\|\s*`(?P<file>[^`]+)`\s*\|\s*(?P<lines>\d+)\s*\|")

# `db.py:230`, `routers/chat.py:3061`. A bare filename counts; a path with a folder counts. Text that
# merely looks like one (`localhost:8000`) does not, because the part before the colon must end in a
# known source suffix.
CITATION = re.compile(r"(?<![\w/.-])(?P<file>[\w./-]+\.(?:py|js|ts|jsx|tsx|html|sql|css)):(?P<line>\d+)")

# **A function name cited *together with the file that should hold it*.** `draft_footer_has_ok()` in
# `.cursor/hooks/gate-release.py` is a claim a reader can check: either that file defines the function or it
# does not. Measured in `organization`: no such function existed in the project or the kit, and the sentence
# around it said *"prose did not stop it; a check does"* — a fabricated guard, in the document everything is
# told to trust, with nothing able to notice.
#
# **The path is part of the pattern on purpose.** A bare `name()` in prose is not this claim: `info()` and
# `warning()` appear in that same drawing describing logger *methods*, and demanding a `def info` would report
# false faults on every project — measured, my first scan flagged `info`, `load` and `chosen` for reasons that
# had nothing to do with the sentence. With the path required, the check can only fire on a sentence that
# names a file, so its answer is provable either way.
NAMED_FUNCTION = re.compile(
    r"`(?P<name>[A-Za-z_][A-Za-z0-9_]*)\(\)`[^`\n]{0,80}?`(?P<file>[\w./-]+\.(?:py|js|ts))`"
)

# A citation whose file is not beside the project may be describing another folder, so it is skipped
# rather than reported. These are the folders worth looking in before deciding that.
SKIP_PARTS = {"__pycache__", "node_modules", ".git", ".venv", "venv"}
SOURCE_SUFFIXES = {".py", ".js", ".ts", ".jsx", ".tsx", ".html", ".sql", ".css"}
# A folder named by a date or a number only — `20261128`, `2026-11-28`, `11` — made by a job, not a programmer.
DATED_FOLDER = re.compile(r"^\d[\d_.-]*$")
# The kit's own documents in `.cursor/docs/`; any other `.md` there is the project's own note.
KIT_DOCUMENTS = {hookkit.STATE_FILE, hookkit.FACTS_FILE, "CHANGELOG.md", *hookkit.DESIGN_DOCS}


def documents(project: Path) -> list[Path]:
    """The design documents this project keeps, in the order they are read."""
    return [hookkit.doc(project, name) for name in hookkit.DESIGN_DOCS if hookkit.doc(project, name).is_file()]


def source_files(project: Path) -> tuple[dict[str, Path], set[str]]:
    """Every source file under the project, keyed by the shortest name that identifies it, and the names
    that match more than one file.

    A document may cite `db.py` or `routers/chat.py` or `templates/base.html`. The keys allow all three
    to resolve, and a name that matches more than one file is set aside: a citation that could mean two
    files cannot be checked, and guessing which one was meant is how a checker teaches the reader to
    ignore it. **Set aside, not forgotten.** Measured: with a second `hookkit.py` in the project, a correct
    `hookkit.py:5` was reported as naming "a file that does not exist" — the dropped name read as missing.
    """
    found: dict[str, list[Path]] = {}
    for path in project.rglob("*"):
        if not path.is_file() or any(part in SKIP_PARTS for part in path.parts):
            continue
        if path.suffix.lower() not in SOURCE_SUFFIXES:
            continue
        relative = path.relative_to(project)
        for key in {path.name, relative.as_posix()}:
            found.setdefault(key, []).append(path)
    unique = {key: paths[0] for key, paths in found.items() if len(paths) == 1}
    ambiguous = {key for key, paths in found.items() if len(paths) > 1}
    return unique, ambiguous


def line_count(path: Path) -> int:
    try:
        return len(path.read_text(errors="replace").splitlines())
    except OSError:
        return 0


def defines(path: Path, name: str) -> bool:
    """Whether `path` defines a function called `name`, in Python or JavaScript.

    **Both languages, because the drawing cites both.** Measured: my first attempt scanned only `.py` and
    reported `paint()`, `pane()`, `load()` and `chosen()` as invented — every one of them a real function in
    `static/*.js`. A checker that reports honest work as a fault is worse than no checker, because it teaches
    the reader to ignore the output.
    """
    try:
        text = path.read_text(errors="replace")
    except OSError:
        return False
    if path.suffix == ".py":
        return re.search(r"(?m)^\s*(?:async\s+)?def\s+" + re.escape(name) + r"\s*\(", text) is not None
    # JS: a declaration, an assigned function, or a method shorthand. A plain `let info = await …` is a
    # variable, not a function, so it must not count.
    patterns = (
        r"\bfunction\s+" + re.escape(name) + r"\s*\(",
        r"\b(?:const|let|var)\s+" + re.escape(name) + r"\s*=\s*(?:async\s*)?(?:function\b|\()",
        r"\b" + re.escape(name) + r"\s*[:=]\s*(?:async\s*)?function\b",
    )
    return any(re.search(pattern, text) for pattern in patterns)


def invented_functions(project: Path, doc: Path, text: str, sources: dict[str, Path]) -> list[str]:
    """One sentence per function cited with a file that does not define it.

    Only claims that name the file are judged, for the reason `NAMED_FUNCTION` gives: a bare `name()` in prose
    may describe a method or a concept, and this check must never guess.
    """
    problems: list[str] = []
    for number, line in enumerate(text.splitlines(), 1):
        for found in NAMED_FUNCTION.finditer(line):
            name, cited = found.group("name"), found.group("file")
            target = sources.get(cited) or (project / cited if (project / cited).is_file() else None)
            if target is None:
                # The cited file is not in this project. A document may legitimately describe another folder,
                # so nothing is claimed — the same rule `stale_claims` uses for citations.
                continue
            if not defines(target, name):
                problems.append(
                    f"{doc.name}:{number}: `{name}()` is said to be in `{cited}`, which does not define it"
                )
    return problems


def stale_claims(project: Path) -> list[str]:
    """One sentence per claim the code contradicts."""
    sources, ambiguous = source_files(project)
    problems: list[str] = []
    for doc in documents(project):
        try:
            text = doc.read_text(errors="replace")
        except OSError:
            continue
        for number, line in enumerate(text.splitlines(), 1):
            row = MAP_ROW.match(line.strip())
            if row:
                target = project / row.group("file")
                if target.is_file():
                    actual = line_count(target)
                    claimed = int(row.group("lines"))
                    if actual != claimed:
                        problems.append(
                            f"{doc.name}:{number}: `{row.group('file')}` is {actual} lines, "
                            f"the document says {claimed}"
                        )
                continue
            for cited in CITATION.finditer(line):
                cited_file = cited.group("file")
                target = sources.get(cited_file)
                if target is None:
                    # **A bare filename that exists nowhere is a fault; a path is not.** The docstring above
                    # has promised this check since the file was written — measured, the code skipped both
                    # cases with a bare `continue`, so `nothing.py:1` passed while the document said it would
                    # be reported. A document may legitimately describe a folder this project does not carry
                    # (`organization/ARCHITECTURE.md` cites `.cursor/hooks/gate-release.py`, which belongs to
                    # the kit), and that is a path. A name with no folder claims a file in *this* code and
                    # must exist in it.
                    if "/" not in cited_file and cited_file not in ambiguous:
                        problems.append(
                            f"{doc.name}:{number}: `{cited_file}:{cited.group('line')}` names a file that "
                            "does not exist in this project"
                        )
                    continue
                actual = line_count(target)
                claimed = int(cited.group("line"))
                if claimed > actual:
                    noun = "line" if actual == 1 else "lines"
                    problems.append(
                        f"{doc.name}:{number}: `{cited.group('file')}:{claimed}` does not exist — "
                        f"the file has {actual} {noun}"
                    )
        problems.extend(invented_functions(project, doc, text, sources))
        problems.extend(hookkit.contents_problems(doc, text))
    return problems


def undocumented(project: Path) -> list[str]:
    """One line per place the design documents never mention: a source file, a `README.md`, or a note of the
    project's own in `.cursor/docs/`.

    **Grouped at the first folder the documents do not name**, so a bundled library is one line, not 54, and one
    sentence naming the folder answers it. A file counts as mentioned by its path, or a source file by its name
    alone; a `README.md` only by its path, because the bare name appears in almost every document.
    """
    text = "\n".join(doc.read_text(errors="replace") for doc in documents(project))
    if not text:
        return []
    gaps: dict[str, int] = {}
    for path in sorted(project.rglob("*")):
        relative = path.relative_to(project)
        if not path.is_file() or any(part in SKIP_PARTS or part == ".cursor" for part in relative.parts):
            continue
        is_readme = path.name == "README.md"
        if not is_readme and path.suffix.lower() not in SOURCE_SUFFIXES:
            continue
        if relative.as_posix() in text or (not is_readme and path.name in text):
            continue
        place = relative.as_posix()
        for depth in range(1, len(relative.parts)):
            folder = "/".join(relative.parts[:depth])
            if f"{folder}/" not in text and f"`{folder}`" not in text:
                place = f"{folder}/"
                break
        # **A dated folder belongs to the folder above it.** Measured in organization: `data/backups/uploads/` was
        # named, and each night's `20261128/` … `20261204/` was listed again, so the list could never be finished.
        if place.endswith("/") and "/" in place[:-1] and DATED_FOLDER.match(place[:-1].rsplit("/", 1)[1]):
            continue
        gaps[place] = gaps.get(place, 0) + 1
    notes = hookkit.doc(project, hookkit.STATE_FILE).parent
    for note in sorted(notes.glob("*.md")):
        if note.name not in KIT_DOCUMENTS and note.name not in text:
            gaps[f"{hookkit.DOCS}/{note.name}"] = 1
    return [f"`{place}` ({count} files)" if count > 1 else f"`{place}`" for place, count in gaps.items()]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", nargs="?", help="the project folder; defaults to the one above the hooks")
    parser.add_argument("--check", action="store_true", help="exit 1 when any claim is stale")
    args = parser.parse_args()

    project = Path(args.project).resolve() if args.project else Path(__file__).resolve().parents[2]
    if not project.is_dir():
        print(f"no such folder: {project}")
        return 2

    problems = stale_claims(project)
    for problem in problems:
        print(problem)
    if args.check:
        if problems:
            print()
            print("Update the document in the same change as the code, or delete the claim it can no longer support.")
        return 1 if problems else 0
    if not problems:
        checked = ", ".join(doc.name for doc in documents(project)) or "no design document"
        print(f"no stale claim found in {checked}")
    gaps = undocumented(project)
    if gaps:
        print()
        print("Not in the documents — describe each, or name it once as not ours (data, backups, a bundled library):")
        for gap in gaps:
            print(f"  {gap}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
