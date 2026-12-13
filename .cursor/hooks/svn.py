#!/usr/bin/env python3
"""Connect one project to its own SVN repository, as `<project>/.cursor/svn.conf` describes it.

    python3 .cursor/hooks/svn.py check    [project]   # is svn.conf complete, and does the server answer?
    python3 .cursor/hooks/svn.py checkout [project]   # make the project folder a working copy
    python3 .cursor/hooks/svn.py status   [project]   # what is not committed yet
    python3 .cursor/hooks/svn.py update   [project]   # bring the working copy up to the repository
    python3 .cursor/hooks/svn.py commit   [project] -m "<release>"   # add what is new, commit everything
    python3 .cursor/hooks/svn.py log      [project]   # the last 10 commits
    python3 .cursor/hooks/svn.py diff     [project] [-r N]   # what is not committed; with -r, what commit N changed
    python3 .cursor/hooks/svn.py revert   [project] -r N     # put the files back as they were in commit N

`project` defaults to the folder this copy of the kit governs.

**Each project carries its own file.** The reader: "different project from programmer will have different svn
repos and password and pem". One shared login would commit every project as one person to one server, so the
URL, the username and the secret live beside each project's hooks, and `install.sh` never copies one project's
file into another.

**A tool, not a hook.** `gate-release.py` uses only `release_problem()` and `revision()`, which run `svn status`
and `svnversion` — local commands that need no password and no network. A hook therefore never holds a secret
and never waits on a server.

**The password never reaches a command line or a log.** `ps` shows every argument of every process. For
`svn+ssh://` the password is handed to ssh through `SSH_ASKPASS`: ssh runs this same file, which prints the
password from its environment. For `svn://` and `https://` it goes in on stdin (`--password-from-stdin`). A
`pem` key is passed with `ssh -i`, and the key file itself stays wherever the config points — `/root/pem/` on the
server this was written on, outside every project, so it cannot be committed or served by a web root.
"""

from __future__ import annotations

import difflib
import fnmatch
import os
import re
import shlex
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import hookkit

HERE = Path(__file__).resolve()
CONFIG = ".cursor/svn.conf"
COMMANDS = ("check", "checkout", "status", "update", "commit", "log", "diff", "revert")
LOG_LIMIT = 10
# The command that installs svn on this machine. Measured: a Mac was told `dnf install subversion`.
if sys.platform == "darwin":
    INSTALL_SVN = "brew install subversion"
elif shutil.which("apt-get"):
    INSTALL_SVN = "apt install subversion"
else:
    INSTALL_SVN = "dnf install subversion"
SCHEMES = ("svn+ssh://", "svn://", "http://", "https://", "file://")

# **What svn must never commit:** the secrets, and the kit's runtime state, which changes on every turn — a
# release gate that refuses uncommitted files would otherwise refuse every restart for its own log. Set as
# `svn:global-ignores` on the working copy's root, which svn applies to every folder below it.
KIT_IGNORES = ("svn.conf", "*.pem", "decisions.log", "reads.log", ".approval.json", ".last-reply.json",
               ".doc-hashes", ".reload-alarm", "__pycache__", ".ruff_cache", "*.pre-upgrade",
               Path(hookkit.DOCS_RULE).name)
# The kit's own files that change on every turn, by path from the project root. `.reload-alarm` is written by an
# install and deleted by the next prompt — measured in organization on 2026-12-11: committed at 03:25:48, deleted,
# and the restart at 03:27:55 was refused for `! .cursor/hooks/.reload-alarm`.
RUNTIME_FILES = (".cursor/hooks/decisions.log", ".cursor/hooks/reads.log", ".cursor/hooks/.approval.json",
                 ".cursor/hooks/.last-reply.json", ".cursor/hooks/.doc-hashes", ".cursor/hooks/.reload-alarm",
                 hookkit.DOCS_RULE)

# A local command answers at once; the release gate itself is killed by Cursor after 10 seconds, so its own
# `svn status` must give up first. A command that talks to the server is given longer, and ssh gives up on a host
# that does not answer at all after CONNECT_TIMEOUT.
# **What a commit refuses to upload until it is ignored:** a database, a key, a certificate, a settings file
# with secrets, or a data folder. Measured in `organization`: `svn add --force .` would have sent the live
# database, `config.yaml` with its API key and the TLS certificates to the server; only the agent's own scan
# stopped it. Matched by name, because the content cannot be judged.
RISKY_NAMES = ("*.db", "*.sqlite", "*.sqlite3", "*.key", "*.crt", ".env", "config.yaml")
RISKY_FOLDERS = ("data",)
# **A secret inside a file has no risky name.** These shapes are matched on the lines a commit adds: a private
# key block, the token formats of AWS, GitHub, Slack and OpenAI, and a quoted value of 8+ characters assigned to
# password, secret, api_key or token. An unquoted YAML value is not matched, because config files are ignored
# (`RISKY_NAMES`) and code assigns strings with quotes.
SECRET_SHAPES = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----"
    r"|\bAKIA[0-9A-Z]{16}\b"
    r"|\bgh[pousr]_[A-Za-z0-9]{36,}"
    r"|\bxox[abprs]-[A-Za-z0-9-]{10,}"
    r"|\bsk-[A-Za-z0-9_-]{20,}"
    r"|(?i:\b(?:password|passwd|secret|api_?key|token)\b[\"']?\s*[:=]\s*[\"'][^\"'\s]{8,}[\"'])"
)
HUNK_START = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)")

LOCAL_TIMEOUT = 5
SERVER_TIMEOUT = 120
CONNECT_TIMEOUT = 10

# ssh runs this file as its password helper; these two variables tell it to answer, and with what.
ASKPASS_FLAG = "SVN_KIT_ASKPASS"
PASSWORD_VARIABLE = "SVN_KIT_PASSWORD"


@dataclass(frozen=True)
class SvnConfig:
    """One project's `svn.conf`. `pem` is kept as written; `pem_path()` resolves it."""

    url: str
    username: str
    password: str
    pem: str


@dataclass(frozen=True)
class Outcome:
    """What a command returned: its exit code, and its stdout and stderr together."""

    code: int
    output: str


def config_path(project: Path) -> Path:
    return project / CONFIG


def read_config(project: Path) -> SvnConfig | None:
    """The project's SVN settings, or None when it has no `svn.conf`.

    The lines are `name: value`, parsed by `hookkit.field_pairs` — the one place the kit reads a field. A line
    starting with `#` is a comment, because the parse wants a letter first.
    """
    try:
        text = config_path(project).read_text(errors="replace")
    except OSError:
        return None
    values = dict(hookkit.field_pairs(text))
    return SvnConfig(
        url=values.get("url", ""),
        username=values.get("username", ""),
        password=values.get("password", ""),
        pem=values.get("pem", ""),
    )


def configured(project: Path) -> bool:
    """Whether the project names a repository. A project that does not is reported by `install.sh`, not refused."""
    config = read_config(project)
    return config is not None and bool(config.url)


def pem_path(project: Path, config: SvnConfig) -> Path | None:
    """The key file, or None when the config names none. A path without `/` at the start is the project's."""
    if not config.pem:
        return None
    key = Path(config.pem)
    return key if key.is_absolute() else project / key


def same_name(name: str) -> str:
    """A name with case, `-` and `_` ignored: `projectHook` is the repository `projecthook`."""
    return re.sub(r"[-_]", "", name).lower()


def problems(project: Path) -> list[str]:
    """What is wrong with the project's `svn.conf`, checked without touching the server. Empty when complete."""
    config = read_config(project)
    if config is None:
        return [f"{CONFIG} is missing — run install.sh to create it, then fill in url, username, and password or pem"]
    if not config.url:
        return [f"{CONFIG} has no url — SVN is required: fill in url, username, and password or pem "
                "(install-mustdo.txt STEP 4)"]
    found: list[str] = []
    if not config.url.startswith(SCHEMES):
        found.append(f"{CONFIG}: url {config.url!r} is not an SVN address — it starts with svn+ssh://, svn://, "
                     "https:// or file://")
    # **One project, one repository, of the same name.** Measured: `organization`'s svn.conf held projectHook's
    # url, and `check` passed — a checkout and commit would have mixed the company app into the kit's repository.
    repository = config.url.rstrip("/").rsplit("/", 1)[-1]
    if same_name(repository) != same_name(project.name):
        found.append(f"{CONFIG}: url names the repository {repository!r}, but this project is {project.name!r} — "
                     "each project has its own repository of the same name (was another project's file copied?)")
    if not config.username:
        found.append(f"{CONFIG} has no username")
    if not config.password and not config.pem:
        found.append(f"{CONFIG} has neither a password nor a pem — fill in one of them")
    key = pem_path(project, config)
    if key is not None:
        if not key.is_file():
            found.append(f"pem {key} does not exist — keep keys in /root/pem/ and write the full path")
        elif key.stat().st_mode & 0o077:
            found.append(f"pem {key} can be read by other users — chmod 400 {key} (ssh refuses such a key)")
    if config.password and config_path(project).stat().st_mode & 0o077:
        found.append(f"{CONFIG} holds a password and can be read by other users — chmod 600 {config_path(project)}")
    if shutil.which("svn") is None:
        found.append(f"svn is not installed on this machine — {INSTALL_SVN}")
    return found


def connection(project: Path, config: SvnConfig) -> tuple[dict[str, str], list[str], str | None]:
    """The environment, the extra svn options and the stdin that log a command into the server.

    **`BatchMode=yes` only with a key.** It forbids every password prompt, the askpass helper included, so a
    password login with it fails before the password is asked for.
    """
    env = dict(os.environ)
    options = ["--non-interactive"]
    stdin: str | None = None
    if config.url.startswith("svn+ssh://"):
        ssh = ["ssh", "-o", f"ConnectTimeout={CONNECT_TIMEOUT}", "-o", "StrictHostKeyChecking=accept-new"]
        if config.username:
            ssh += ["-l", config.username]
        key = pem_path(project, config)
        if key is not None:
            ssh += ["-i", str(key), "-o", "IdentitiesOnly=yes", "-o", "BatchMode=yes"]
        elif config.password:
            ssh += ["-o", "NumberOfPasswordPrompts=1"]
            env.update({
                "SSH_ASKPASS": str(HERE),
                "SSH_ASKPASS_REQUIRE": "force",
                ASKPASS_FLAG: "1",
                PASSWORD_VARIABLE: config.password,
            })
        env["SVN_SSH"] = shlex.join(ssh)
    elif not config.url.startswith("file://"):
        options += ["--username", config.username, "--no-auth-cache"]
        if config.password:
            options.append("--password-from-stdin")
            stdin = config.password + "\n"
    return env, options, stdin


def run(project: Path, config: SvnConfig | None, command: list[str], server: bool, timeout: int,
        committing: bool = False) -> Outcome:
    """Run `svn <subcommand> …` (or `svnversion`) in the project, logged in when `server` is set.

    Never raises: a missing binary or a silent server is an `Outcome` with a sentence, so the caller reports it.

    **Only `commit()` commits.** Measured in organization on 2026-12-13: Qwen imported this module and called
    `run(…, ["svn", "commit", …])` three times (r262–r264), so no release, `Gone:` or secret check ran. `commit()`
    passes `committing`; any other `commit`/`ci` is refused here, before the login is used.
    """
    if len(command) > 1 and command[1] in ("commit", "ci") and not committing:
        hookkit.record("commit refused", f"{project.name}: `svn {command[1]}` called outside `svn.py commit`")
        return Outcome(1, "commit refused: a commit goes only through "
                          "`python3 .cursor/hooks/svn.py commit -m \"<the release>\"`, which runs the checks first")
    env: dict[str, str] | None = None
    stdin: str | None = None
    if server and config is not None:
        env, options, stdin = connection(project, config)
        command = [command[0], command[1], *options, *command[2:]]
    try:
        result = subprocess.run(command, cwd=project, env=env, input=stdin, capture_output=True, text=True,
                                timeout=timeout)
    except FileNotFoundError:
        return Outcome(127, f"{command[0]} is not installed on this machine — {INSTALL_SVN}")
    except subprocess.TimeoutExpired:
        return Outcome(124, f"`{command[0]} {command[1] if len(command) > 1 else ''}` gave no answer in {timeout}s")
    except OSError as failure:
        return Outcome(1, str(failure))
    output = (result.stdout + result.stderr).strip()
    # Neither svn nor ssh prints the password; this keeps it that way if one of them ever does.
    if config is not None and config.password:
        output = output.replace(config.password, "********")
    return Outcome(result.returncode, output)


def summary(output: str) -> str:
    """The lines of a failure worth reading, joined — svn's advice about its own `-q` option is not one."""
    lines = [line.strip() for line in output.splitlines()
             if line.strip() and "To better debug SSH connection problems" not in line]
    return " / ".join(lines)[:400] or "no output"


def is_working_copy(project: Path) -> bool:
    return (project / ".svn").is_dir()


def release_problem(project: Path) -> str:
    """Why a restart must wait for SVN, or "" when it need not. For `gate-release.py`; local commands only.

    A project with no `url` is not refused here — the reader chose "report only", and `install.sh` reports it.
    """
    config = read_config(project)
    if config is None or not config.url:
        return ""
    if shutil.which("svn") is None:
        return f"{CONFIG} names {config.url} but svn is not installed on this machine — {INSTALL_SVN}"
    if not is_working_copy(project):
        return (f"{CONFIG} names {config.url} but the project is not checked out — run "
                "`python3 .cursor/hooks/svn.py checkout`")
    outcome = run(project, config, ["svn", "status"], server=False, timeout=LOCAL_TIMEOUT)
    if outcome.code != 0:
        return f"`svn status` failed: {summary(outcome.output)}"
    # `M       app.py` is printed in fixed columns; one space reads better inside a sentence.
    paths = [" ".join(line.split()) for line in outcome.output.splitlines()
             if line.strip() and not line.startswith(("Performing status", "X "))]
    if not paths:
        return ""
    more = f" and {len(paths) - 3} more" if len(paths) > 3 else ""
    return (f"{len(paths)} path(s) are not committed to SVN ({'; '.join(paths[:3])}{more}) — run "
            "`python3 .cursor/hooks/svn.py commit -m \"<release>\"` first")


def pending_code(project: Path) -> list[str]:
    """The product code files `svn status` lists as not committed, new folders looked into. For `gate-release.py`.

    Product code is `is_product_code()`, so a commit of documents or of the kit's `.cursor/` files is never a
    release. [] when there is no working copy to ask.
    """
    if not configured(project) or not is_working_copy(project) or shutil.which("svn") is None:
        return []
    outcome = run(project, None, ["svn", "status"], server=False, timeout=LOCAL_TIMEOUT)
    if outcome.code != 0:
        return []
    found: list[str] = []
    for line in outcome.output.splitlines():
        if len(line) < 9 or line.startswith(("Performing status", "X ")):
            continue
        path = project / line[8:].strip()
        files = [inner for inner in path.rglob("*") if inner.is_file()] if path.is_dir() else [path]
        found += [file.relative_to(project).as_posix() for file in files if is_product_code(file.relative_to(project))]
    return found


def committed_code(project: Path) -> list[str]:
    """The product code files the newest commit in this working copy changed. Local: `svn status -v`.

    After a commit `gate-release.py` cannot see what was pending any more; each file's last-changed revision says
    which files that commit carried.
    """
    newest = revision(project)
    if not newest:
        return []
    outcome = run(project, None, ["svn", "status", "-v"], server=False, timeout=LOCAL_TIMEOUT)
    if outcome.code != 0:
        return []
    found: list[str] = []
    for line in outcome.output.splitlines():
        # `        12       11 tester       app/main.py`: flags, working revision, last change, author, path.
        words = line[9:].split(None, 3) if len(line) > 9 else []
        if len(words) == 4 and words[1] == newest and is_product_code(Path(words[3])):
            found.append(words[3])
    return found


# A named definition: Python `def`/`class`, JavaScript `function` or `const x = (…) =>`, a shell `name() {`.
DEFINITION = re.compile(
    r"^\s*(?:export\s+)?(?:async\s+)?(?:def|class|function\*?)\s+(?P<named>[A-Za-z_$][\w$]*)"
    r"|^\s*(?:export\s+)?(?:const|let|var)\s+(?P<bound>[A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?"
    r"(?:function\b|\([^)]*\)\s*=>|[A-Za-z_$][\w$]*\s*=>)"
    r"|^(?P<shell>[A-Za-z_][\w-]*)\s*\(\)\s*\{"
)


@dataclass
class Changed:
    """A definition the pending change removed or changed: its file, its name (the file's, outside any), whether
    the name is gone from the file, and the lines of the last commit that were removed or replaced."""
    file: str
    name: str
    removed: bool
    lines: list[str]


def definition_name(line: str) -> str:
    found = DEFINITION.match(line)
    return (found.group("named") or found.group("bound") or found.group("shell")) if found else ""


def changed_definitions(project: Path) -> list[Changed]:
    """Each definition in pending product code whose lines were removed or changed since the last commit.

    **The reader's fear, in their words:** "programmer affraid ai wipe off previous function or enchancement" — so
    the kit, not the AI, compares the code. The last commit's text is `svn cat`'s copy (the working copy's own, no
    server), compared line by line with the file; a line removed or replaced belongs to the definition above it — the
    `-` lines of `svn diff`. Lines only added remove nothing, and a new file has nothing to lose: both are skipped.
    """
    found: list[Changed] = []
    for relative in pending_code(project):
        old = run(project, None, ["svn", "cat", relative], server=False, timeout=LOCAL_TIMEOUT)
        if old.code != 0:
            continue
        # `run()` strips its output, so the file is stripped too, or its first and last lines read as changed.
        before = old.output.splitlines()
        try:
            after = (project / relative).read_text(errors="replace").strip().splitlines()
        except OSError:
            after = []
        names_after = {definition_name(line) for line in after} - {""}
        owner: list[str] = []
        current = relative
        for line in before:
            current = definition_name(line) or current
            owner.append(current)
        touched: dict[str, list[str]] = {}
        matcher = difflib.SequenceMatcher(None, before, after, autojunk=False)
        for tag, start, end, _, _ in matcher.get_opcodes():
            if tag in ("equal", "insert"):
                continue
            for at in range(start, end):
                touched.setdefault(owner[at], []).append(before[at])
        found += [Changed(relative, name, name != relative and name not in names_after, lines)
                  for name, lines in touched.items()]
    return found


def is_product_code(relative: Path) -> bool:
    """Product code by the walker's rule: `hookkit.CODE_SCAN_SUFFIXES`, nothing under `CODE_SCAN_SKIP`."""
    return (relative.suffix.lower() in hookkit.CODE_SCAN_SUFFIXES
            and not any(part in hookkit.CODE_SCAN_SKIP for part in relative.parts))


def revision(project: Path) -> str:
    """The newest committed revision in the working copy, or "" when there is none. Local: `svnversion -c`."""
    if not configured(project) or not is_working_copy(project):
        return ""
    outcome = run(project, None, ["svnversion", "-c", "."], server=False, timeout=LOCAL_TIMEOUT)
    found = re.search(r"(\d+)\D*$", outcome.output) if outcome.code == 0 else None
    return found.group(1) if found else ""


def ignored_names(project: Path) -> set[str]:
    """The names SVN does not keep in `project` — its `svn:ignore` and `svn:global-ignores` on the root — so a
    change to them cannot be undone from SVN. Literal names only; a pattern such as `*.pem` is left out.
    Empty when the folder is not a working copy. Local: `svn propget`."""
    if not is_working_copy(project):
        return set()
    names: set[str] = set()
    for prop in ("svn:ignore", "svn:global-ignores"):
        outcome = run(project, None, ["svn", "propget", prop, "."], server=False, timeout=LOCAL_TIMEOUT)
        if outcome.code == 0:
            names.update(name for name in outcome.output.split() if not any(c in name for c in "*?["))
    return names


def set_ignores(project: Path) -> str:
    """Add the kit's names to `svn:global-ignores` on the root, keeping any the project set itself, and stop
    versioning a kit runtime file that was added before its name was ignored."""
    current = run(project, None, ["svn", "propget", "svn:global-ignores", "."], server=False,
                  timeout=LOCAL_TIMEOUT)
    existing = current.output.split() if current.code == 0 else []
    missing = [name for name in KIT_IGNORES if name not in existing]
    if missing:
        outcome = run(project, None,
                      ["svn", "propset", "svn:global-ignores", "\n".join([*existing, *missing]), "."],
                      server=False, timeout=LOCAL_TIMEOUT)
        if outcome.code != 0:
            return f"could not set svn:global-ignores: {summary(outcome.output)}"
    # **An ignore does not untrack a file already versioned.** Measured in `organization`: `.last-reply.json` was
    # committed before it joined `KIT_IGNORES`, so every reply left it `M` and the release gate refused four
    # releases for it. `--keep-local` leaves the file on disk; the next commit removes it from the server.
    # A versioned file already gone from disk (`!`) is untracked too: that is how a deleted `.reload-alarm` looks.
    for relative in RUNTIME_FILES:
        versioned = run(project, None, ["svn", "info", relative], server=False, timeout=LOCAL_TIMEOUT)
        if versioned.code != 0:
            continue
        outcome = run(project, None, ["svn", "rm", "--keep-local", "--force", relative], server=False,
                      timeout=LOCAL_TIMEOUT)
        if outcome.code != 0:
            return f"could not stop versioning {relative}: {summary(outcome.output)}"
        print(f"no longer versioned (kept on disk): {relative}")
    return ""


def check(project: Path) -> int:
    """Print one line per problem, then try the server. Exit 1 when anything is wrong. `install.sh` reads this."""
    found = problems(project)
    config = read_config(project)
    if not found and config is not None:
        outcome = run(project, config, ["svn", "info", config.url], server=True, timeout=SERVER_TIMEOUT)
        if outcome.code != 0:
            found.append(f"the server refused {config.url}: {summary(outcome.output)}")
        elif not is_working_copy(project):
            found.append("the project is not checked out yet — run: python3 .cursor/hooks/svn.py checkout")
    for line in found:
        print(line)
    return 1 if found else 0


def checkout(project: Path, config: SvnConfig) -> int:
    if not is_working_copy(project):
        # `--force` lets the checkout land in a folder that already holds the project's files: they stay, and
        # show as unversioned until the first commit adds them.
        outcome = run(project, config, ["svn", "checkout", "--force", config.url, "."], server=True,
                      timeout=SERVER_TIMEOUT)
        if outcome.code != 0:
            print(f"checkout failed: {summary(outcome.output)}")
            return 1
        print(f"checked out {config.url} into {project}")
    else:
        print(f"{project} is already a working copy")
    failure = set_ignores(project)
    if failure:
        print(failure)
        return 1
    print("never committed here: " + " ".join(KIT_IGNORES))
    print("next: python3 .cursor/hooks/svn.py status — read the list, then commit")
    return 0


def risky_additions(status_output: str) -> list[str]:
    """The paths `svn status` shows as about to be added that look like data or secrets."""
    found: list[str] = []
    for line in status_output.splitlines():
        if not line.startswith("A"):
            continue
        path = Path(line[8:].strip())
        named = any(fnmatch.fnmatch(path.name, pattern) for pattern in RISKY_NAMES)
        in_folder = any(part in RISKY_FOLDERS for part in path.parts)
        if named or in_folder:
            found.append(str(path))
    return found


def secret_lines(diff_output: str) -> list[str]:
    """`path:line` for each line `svn diff` shows as added that has the shape of a secret. Never the value."""
    found: list[str] = []
    path = ""
    line_number = 0
    for line in diff_output.splitlines():
        if line.startswith("Index: "):
            path = line[len("Index: "):].strip()
            continue
        hunk = HUNK_START.match(line)
        if hunk:
            line_number = int(hunk.group(1))
            continue
        if line.startswith(("+++ ", "--- ")):
            continue
        if line.startswith("+"):
            if SECRET_SHAPES.search(line):
                found.append(f"{path}:{line_number}")
            line_number += 1
        elif not line.startswith("-"):
            line_number += 1
    return found


def commit(project: Path, config: SvnConfig, message: str) -> int:
    if not message:
        print('commit needs a message: svn.py commit -m "<release>"')
        return 2
    if not is_working_copy(project):
        print("the project is not checked out yet — run: python3 .cursor/hooks/svn.py checkout")
        return 1
    # **A release is the whole folder.** New files are added and deleted ones removed, so what the gate checks
    # (`svn status` empty) is what a commit leaves. The ignores keep secrets and kit state out — set again here,
    # because a working copy checked out before a name joined `KIT_IGNORES` would otherwise commit it.
    failure = set_ignores(project)
    if failure:
        print(failure)
        return 1
    # Without libmagic svn decides text or binary from the bytes; libmagic calls JSON `application/json`, which
    # svn stores as binary, so `svn diff` stops showing it.
    added = run(project, None, ["svn", "add", "--force", "--quiet",
                                "--config-option", "config:miscellany:enable-magic-file=no", "."],
                server=False, timeout=SERVER_TIMEOUT)
    if added.code != 0:
        print(f"svn add failed: {summary(added.output)}")
        return 1
    status = run(project, None, ["svn", "status"], server=False, timeout=SERVER_TIMEOUT)
    risky = risky_additions(status.output)
    if risky:
        # Unscheduled again, so nothing waits to go up with the next commit; the files stay on disk. Only the
        # topmost paths: svn stops at a path whose folder it has just reverted, leaving the rest scheduled.
        scheduled = {line[8:].strip() for line in status.output.splitlines() if line.startswith("A")}
        topmost = [path for path in scheduled if str(Path(path).parent) not in scheduled]
        run(project, None, ["svn", "revert", "--quiet", "--depth", "infinity", *topmost], server=False,
            timeout=SERVER_TIMEOUT)
        more = f" and {len(risky) - 10} more" if len(risky) > 10 else ""
        print(f"commit refused: these look like data or secrets and would be uploaded: {'; '.join(risky[:10])}{more}")
        print("ignore them first (install-mustdo.txt STEP 4), e.g. in their folder: svn propset svn:ignore "
              "\"<name>\" <folder> — then commit again")
        return 1
    diff = run(project, None, ["svn", "diff", "--internal-diff"], server=False, timeout=SERVER_TIMEOUT)
    secrets = secret_lines(diff.output)
    if secrets:
        more = f" and {len(secrets) - 10} more" if len(secrets) > 10 else ""
        hookkit.record("commit refused", f"{project.name}: {len(secrets)} added line(s) look like a secret: "
                                         f"{'; '.join(secrets[:10])}")
        print(f"commit refused: these added lines look like a key, token or password: "
              f"{'; '.join(secrets[:10])}{more}")
        print("move each value into an ignored file (e.g. config.yaml, STEP 4) and read it from there — "
              "then commit again")
        return 1
    for line in status.output.splitlines():
        if line.startswith("!"):
            run(project, None, ["svn", "delete", "--quiet", line[8:].strip()], server=False, timeout=LOCAL_TIMEOUT)
    outcome = run(project, config, ["svn", "commit", "-m", message], server=True, timeout=SERVER_TIMEOUT,
                  committing=True)
    print(outcome.output or "nothing to commit")
    return outcome.code


def log(project: Path, config: SvnConfig) -> int:
    # On the url, not on `.`: a commit does not move the folder's own revision, so `svn log .` right after a
    # commit stops at the one before it.
    outcome = run(project, config, ["svn", "log", "-l", str(LOG_LIMIT), config.url], server=True,
                  timeout=SERVER_TIMEOUT)
    print(outcome.output or "no commits yet")
    return outcome.code


def diff(project: Path, config: SvnConfig, target: str) -> int:
    """Without a revision, what is not committed (local). With one, what that commit changed (the server)."""
    if not target:
        outcome = run(project, None, ["svn", "diff"], server=False, timeout=SERVER_TIMEOUT)
        print(outcome.output or "nothing to commit")
        return outcome.code
    if not target.isdigit():
        print("diff -r needs a revision number, as `svn.py log` shows it: svn.py diff -r 3")
        return 2
    outcome = run(project, config, ["svn", "diff", "-c", target, config.url], server=True, timeout=SERVER_TIMEOUT)
    print(outcome.output or f"commit {target} changed no file content")
    return outcome.code


def revert(project: Path, config: SvnConfig, target: str) -> int:
    """Put the files back as they were in commit `target`, as changes on disk that the next commit records.

    **Going back is a new commit, not a rewind.** `svn update -r N` would also bring the old files back, but
    the working copy would then be out of date and the next commit refused; undoing the later commits keeps
    every revision in the history, so the revert itself can be undone the same way.
    """
    if not target.isdigit():
        print("revert needs a revision number, as `svn.py log` shows it: svn.py revert -r 3")
        return 2
    if not is_working_copy(project):
        print("the project is not checked out yet — run: python3 .cursor/hooks/svn.py checkout")
        return 1
    # The undo is written over the files on disk, so work not yet committed would be mixed into it.
    waiting = release_problem(project)
    if waiting:
        print(f"revert refused: {waiting}")
        return 1
    updated = run(project, config, ["svn", "update", "--quiet"], server=True, timeout=SERVER_TIMEOUT)
    if updated.code != 0:
        print(f"svn update failed: {summary(updated.output)}")
        return 1
    merged = run(project, config, ["svn", "merge", "-r", f"HEAD:{target}", "."], server=True,
                 timeout=SERVER_TIMEOUT)
    if merged.code != 0:
        print(f"revert failed: {summary(merged.output)}")
        return 1
    print(merged.output or f"nothing changed since commit {target}")
    print(f'next: python3 .cursor/hooks/svn.py diff — read it, then commit -m "revert to r{target}"')
    return 0


def take_option(args: list[str], flag: str) -> str:
    """Remove `flag value` from `args` and return the value, or "" when the flag is not there."""
    if flag not in args:
        return ""
    at = args.index(flag)
    value = args[at + 1] if at + 1 < len(args) else ""
    del args[at:at + 2]
    return value


def main(argv: list[str]) -> int:
    # ssh runs this file to ask for the password; answer it and nothing else.
    if os.environ.get(ASKPASS_FLAG) == "1":
        print(os.environ.get(PASSWORD_VARIABLE, ""))
        return 0
    args = list(argv[1:])
    message = take_option(args, "-m")
    target = take_option(args, "-r")
    if not args or args[0] not in COMMANDS:
        print(__doc__.split("\n\n")[1])
        return 2
    project = Path(args[1]).resolve() if len(args) > 1 else hookkit.ROOT
    if args[0] == "check":
        return check(project)
    if args[0] == "status":
        outcome = run(project, None, ["svn", "status"], server=False, timeout=SERVER_TIMEOUT)
        print(outcome.output or "nothing to commit")
        return outcome.code
    found = problems(project)
    config = read_config(project)
    if found or config is None:
        for line in found:
            print(line)
        return 1
    if args[0] == "checkout":
        return checkout(project, config)
    if args[0] == "update":
        outcome = run(project, config, ["svn", "update"], server=True, timeout=SERVER_TIMEOUT)
        print(outcome.output)
        return outcome.code
    if args[0] == "log":
        return log(project, config)
    if args[0] == "diff":
        return diff(project, config, target)
    if args[0] == "revert":
        return revert(project, config, target)
    return commit(project, config, message)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
