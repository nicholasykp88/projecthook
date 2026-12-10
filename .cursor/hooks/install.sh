#!/usr/bin/env bash
# Install the guardrail kit into a workspace.
#
#   ./install.sh                 # into the workspace this kit sits in
#   ./install.sh /path/to/proj   # into another workspace
#   ./install.sh --force /path   # upgrade: replace hook files that differ, remove ones this kit dropped
#   ./install.sh --check /path   # is that copy current? writes nothing, exit 1 if it is behind
#
# **It merges, it does not replace.** A firm already has hooks of its own, and quietly replacing
# `.cursor/hooks.json` would switch them off — the worst outcome for a tool whose whole purpose is not
# to be bypassed. Every existing entry is kept; only a hook this kit owns, by the same command path, is
# updated.
#
# **It is safe to run twice.** A file already in place is left alone unless its content differs, and a
# differing file is reported rather than overwritten unless `--force` is given.
#
# **An upgrade is that same re-run, with `--force`.** No file is ever deleted by hand: the kit records
# what it installed in `.cursor/hooks/.kit-manifest`, and on the next run it removes the files that are
# on that list and no longer shipped. Anything not on the list is the firm's own and is never touched.
# A project installed by a kit older than the manifest has no list, so it gets one and a report that
# its previous files cannot be identified — the run that adds the list cannot clean up retroactively.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FORCE=0
CHECK=0
TARGET=""

for arg in "$@"; do
  case "$arg" in
    --force|-f) FORCE=1 ;;
    --check|-c) CHECK=1 ;;
    -*) echo "Unknown option: $arg" >&2; exit 2 ;;
    *) TARGET="$arg" ;;
  esac
done

if [ -z "$TARGET" ]; then
  # `.../.cursor/hooks` -> the workspace that owns it.
  TARGET="$(cd "$HERE/../.." && pwd)"
fi

if [ ! -d "$TARGET" ]; then
  echo "No such folder: $TARGET" >&2
  exit 2
fi
TARGET="$(cd "$TARGET" && pwd)"

# A project is enrolled by its state file, `.cursor/docs/WORKFLOW.md`. Before 2026-11-25.44 that file sat at
# the project's top level; such a project is still enrolled, and this install moves its documents.
is_project() {
  [ -f "$1/.cursor/docs/WORKFLOW.md" ] || [ -f "$1/WORKFLOW.md" ]
}

if ! command -v python3 >/dev/null 2>&1; then
  echo "python3 is required and was not found." >&2
  exit 2
fi

# **macOS has no `md5sum`; it has `md5 -q`.** Measured on a Mac install: every hash in `.kit-manifest` was
# empty, so an upgrade could no longer tell an untouched file from an edited one. Reads stdin, prints the hash.
file_hash() {
  if command -v md5sum >/dev/null 2>&1; then
    md5sum | cut -d' ' -f1
  else
    md5 -q
  fi
}

# **One command for a folder of projects.** Measured: a firm with five projects ran the installer five times
# and `--check` five times, which is where "which copy is stale?" gets answered by hand or not at all. When the
# target *holds* enrolled projects and is not one itself, this runs the same install once per project and
# prints one table. It is not automatic: the folder is named, and only projects carrying `WORKFLOW.md` are
# touched — a folder that merely contains code is never rewritten.
if ! is_project "$TARGET"; then
  ENROLLED=()
  for dir in "$TARGET"/*/; do
    is_project "$dir" && ENROLLED+=("$dir")
  done
  if [ "${#ENROLLED[@]}" -gt 0 ]; then
    if [ "$CHECK" -eq 1 ]; then
      echo "Checking ${#ENROLLED[@]} project(s) under $TARGET"
    else
      echo "Installing the guardrail kit into ${#ENROLLED[@]} project(s) under $TARGET"
    fi
    echo
    failed=0
    # A project can be current and still have install-mustdo steps undone; that is counted apart, because the
    # fix is a step the reader takes, not an upgrade.
    incomplete=0
    for dir in "${ENROLLED[@]}"; do
      name="$(basename "$dir")"
      if [ "$CHECK" -eq 1 ]; then
        # **A check that reports "behind" exits 1, which would kill this loop.** Measured: `set -euo
        # pipefail` plus a command substitution made `--check /scripts` print its header and stop on the
        # first project — the exit code of "this copy is behind" was read as "the tool crashed". Status is
        # captured, not propagated: one project being stale is a row in the table, not the end of the run.
        #
        # **The verdict is the "N file(s) behind" line, not the last line.** Measured: taking `tail -1`
        # captured the "Upgrade with…" instruction, so five stale copies were reported as "All 5 OK".
        full="$( "$HERE/install.sh" --check "$dir" 2>&1 )" || true
        if grep -q 'This copy is current' <<< "$full"; then
          verdict="current"
        else
          verdict="$( grep -oE '[0-9]+ file\(s\) behind' <<< "$full" | head -1 )"
          [ -z "$verdict" ] && verdict="cannot list its files (no manifest)"
          failed=$((failed + 1))
        fi
        printf '  %-24s %s\n' "$name" "$verdict"
        out="$full"
      else
        # **A project's own exit code no longer means "the install failed".** It is 1 when an install-mustdo
        # step is undone, with every file copied; the `files copied` line is what says the copy happened.
        out="$( "$HERE/install.sh" --force "$dir" 2>&1 )" || true
        if grep -q 'files copied' <<< "$out"; then
          printf '  %-24s %s\n' "$name" "$(grep 'files copied' <<< "$out" | sed 's/^ *//')"
          # A warning inside one project's install must reach this table, or the one command people run hides it.
          grep -A3 '^  WARNING' <<< "$out" | sed 's/^/    /' || true
        else
          printf '  %-24s FAILED\n' "$name"
          head -3 <<< "$out" | sed 's/^/      /'
          failed=$((failed + 1))
          continue
        fi
      fi
      # The install-mustdo steps this project has not done, under its row, for both modes.
      if grep -q '^  ERROR' <<< "$out"; then
        grep '^  ERROR' <<< "$out" | sed 's/^/  /'
        incomplete=$((incomplete + 1))
      fi
    done
    echo
    if [ "$failed" -gt 0 ]; then
      echo "  $failed of ${#ENROLLED[@]} project(s) are not current. Upgrade them with:"
      echo "      $HERE/install.sh --force $TARGET"
    fi
    if [ "$incomplete" -gt 0 ]; then
      echo "  $incomplete of ${#ENROLLED[@]} project(s) have install-mustdo steps not done — each ERROR above"
      echo "  names the step in .cursor/docs/install-mustdo.txt and the fix."
    fi
    if [ "$failed" -gt 0 ] || [ "$incomplete" -gt 0 ]; then
      exit 1
    fi
    echo "  All ${#ENROLLED[@]} project(s) OK."
    exit 0
  fi
fi

HOOKS_DIR="$TARGET/.cursor/hooks"
CONFIG="$TARGET/.cursor/hooks.json"
MANIFEST="$HOOKS_DIR/.kit-manifest"
KIT_VERSION="$(cat "$HERE/VERSION" 2>/dev/null || echo unknown)"
# A copy installed by a hand that skipped the stamp has no `VERSION`. That is not an error, and it must
# not stop the upgrade — it is reported as `unknown` so nobody mistakes it for current.
INSTALLED_VERSION="$(cat "$HOOKS_DIR/VERSION" 2>/dev/null || echo unknown)"

# **This kit's own release needs a changelog entry — a project's install does not.** Measured: a changelog
# shipped into a project is noise, because a project's history is its own release pages; and a project
# installing a *newer kit* has no entry to write. So the check applies only when this installer runs from the
# kit's own source — recognised by `ARCHITECTURE.md` naming `hookkit.py` (same predicate as verify's stamp
# check) — and never when a project runs its installed copy of `install.sh`.
#
# Measured: "is there a CHANGELOG in docs?" was true for every project (they get the template ledger), so
# sandbox's `install.sh --check` exited 3 on "Release … has no entry in CHANGELOG.md" and never reached
# STEP 4 / `svn.py check` — while SVN was already configured.
#
# Measured reason for having it at all: `CHANGELOG.md` was written with an entry for a version that did not
# exist while `VERSION` said an earlier one — a file claiming a release nobody could find.
CHANGELOG=""
if grep -q 'hookkit\.py' "$HERE/../docs/ARCHITECTURE.md" 2>/dev/null; then
  for candidate in "$HERE/CHANGELOG.md" "$HERE/../CHANGELOG.md" "$HERE/../docs/CHANGELOG.md"; do
    [ -f "$candidate" ] && { CHANGELOG="$candidate"; break; }
  done
fi
if [ -n "$CHANGELOG" ] && [ "$KIT_VERSION" != "unknown" ] \
   && ! grep -q "^## ${KIT_VERSION}$" "$CHANGELOG" 2>/dev/null; then
  echo "Release $KIT_VERSION has no entry in CHANGELOG.md." >&2
  echo "  Add a section '## $KIT_VERSION' saying what changed and why, then re-run." >&2
  echo "  This is the kit's own history, so it is checked where the kit is released — not in a project." >&2
  exit 3
fi

# **One list of what this kit ships, used by the copy, the check and the manifest.** Three copies of
# "what this kit ships" drift, and the drift is silent: `*.txt` was missing from the copy loop, so the
# instruction sheet never reached a project while every other file did. Measured — no installed copy
# carried it.
shipped_names() {
  local file
  # **Deduplicated, because two of the patterns can name the same file.** In the source kit,
  # `install-mustdo.txt` matched both `*.txt` beside the hooks and its own path — measured: the list
  # held it twice, so every install counted 19 files where there are 18, and the manifest recorded the
  # same path twice. `awk` reads its whole input, so it cannot fail the way `grep -q` did.
  {
    for file in "$HERE"/*.py "$HERE"/*.sh "$HERE"/*.template "$HERE/README.md" "$HERE/VERSION" \
                "$HERE"/*.txt "$HERE/../docs/install-mustdo.txt"; do
      [ -f "$file" ] || continue
      basename "$file"
    done
    # The rules may sit beside the hooks or in the workspace's own `rules/` folder — the workspace this
    # kit was written in keeps them in `rules/`, and that copy is the one to hand on.
    for file in rules.mdc principles.mdc; do
      if [ -f "$HERE/$file" ] || [ -f "$HERE/../rules/$file" ]; then
        echo "$file"
      fi
    done
  } | awk '!seen[$0]++'
}

# **The drift check is a tool a project runs, not a hook.** `check-drift.py` compares a design document's
# claims against the code; the gate never calls it. It reaches a project as a `Docs:` line the project
# declares, so a project that has not adopted it is unaffected, and one that has cannot deploy with a
# stale drawing. Measured: `organization` had written `doclines.py --check` for exactly this, and no
# `Docs:` line ever named it, so it had never run.

source_of() {
  # Every layout a file may be found in: beside the hooks (a copy), one level up (a source folder such as
  # `kit/`), in `rules/`, or in `docs/` (the instruction sheet).
  if [ -f "$HERE/$1" ]; then
    echo "$HERE/$1"
  elif [ -f "$HERE/../$1" ]; then
    echo "$HERE/../$1"
  elif [ -f "$HERE/../rules/$1" ]; then
    echo "$HERE/../rules/$1"
  else
    echo "$HERE/../docs/$1"
  fi
}

# The rules belong in `rules/`, everything else beside the hooks. Kept as one rule so the manifest and
# the copy cannot disagree about where a file lives.
#
# **The instruction sheet goes to `.cursor/docs/`, not into `hooks/`.** It is read by the person who
# installed the kit, not by a hook, so it sits with the project's documents — and in the source kit that is
# where it already is, which stops a second sheet being copied beside it.
dest_of() {
  case "$1" in
    rules.mdc|principles.mdc) echo "$TARGET/.cursor/rules/$1" ;;
    install-mustdo.txt) echo "$TARGET/.cursor/docs/install-mustdo.txt" ;;
    # Everything else sits beside the hooks. `CHANGELOG.md` is deliberately **not** shipped: it records this
    # kit's own history, and a project's history is its own release pages and `ARCHITECTURE.md`. A project
    # learns which kit it runs from `VERSION` and `install.sh --check`.
    *) echo "$HOOKS_DIR/$1" ;;
  esac
}

# **Read once into an array, and never through a pipe.** Measured: `shipped_names | grep -qxF "$name"`
# returned 141 (SIGPIPE) under `pipefail` even when grep matched, because grep exits on the first hit
# and the producer is then killed — so every shipped file was reported stale. A list held in the shell
# cannot fail that way, and it also makes the membership test readable.
SHIPPED=()
while IFS= read -r name; do
  [ -n "$name" ] && SHIPPED+=("$name")
done < <(shipped_names)

is_shipped() {
  local want="$1" known
  for known in "${SHIPPED[@]}"; do
    [ "$known" = "$want" ] && return 0
  done
  return 1
}

# **The record holds the path it was installed to, not just the file name.** Measured: `2026-11-22.1`
# put `install-mustdo.txt` in `hooks/`, and the kit now puts it at the workspace root — the old copy is a
# file this kit installed and no longer maintains, and a name alone cannot say so, because both runs call
# it `install-mustdo.txt`. A relative path makes a moved file visible, and the upgrade removes it.
relative_to_target() {
  local path="$1"
  echo "${path#"$TARGET"/}"
}

# Every path this kit installs, relative to the workspace.
shipped_paths() {
  local name
  for name in "${SHIPPED[@]}"; do
    relative_to_target "$(dest_of "$name")"
  done
}

is_shipped_path() {
  local want="$1" known
  for known in "${SHIPPED[@]}"; do
    [ "$(relative_to_target "$(dest_of "$known")")" = "$want" ] && return 0
  done
  return 1
}

# **An older record held bare names, and their meaning is known.** `2026-11-22.1` installed every file
# into `hooks/` except the rules, which went to `rules/`. So a line with no `/` is not ambiguous: it says
# where that file was put by the kit that wrote it. Without this mapping an upgraded copy cannot clean up
# after the very kit it is replacing — measured: `hooks/install-mustdo.txt` survived its own move.
installed_path() {
  case "$1" in
    */*) echo "$1" ;;
    rules.mdc|principles.mdc) echo ".cursor/rules/$1" ;;
    *) echo ".cursor/hooks/$1" ;;
  esac
}

# **What was installed is recorded as `<md5> <path>`.** The hash is what makes `--force` safe: a file
# whose content still matches the record is exactly as this kit left it, so replacing it loses nothing;
# a file that differs from the record holds someone's edit, and only then is it backed up. Without the
# hash every upgrade wrote a `.pre-upgrade` copy of every changed file and nobody could tell a backup
# that mattered from one that did not — measured: fifteen of them across four projects, none needed.
#
# A record written before hashes were kept has no hash, so its file counts as possibly edited and is
# backed up once. The run that adds the hash is the last one that clutters.
installed_records() {
  local line
  [ -f "$MANIFEST" ] || return 0
  while IFS= read -r line; do
    [ -n "$line" ] || continue
    if [[ "$line" =~ ^([0-9a-f]{32})\ (.+)$ ]]; then
      printf '%s\t%s\n' "${BASH_REMATCH[2]}" "${BASH_REMATCH[1]}"
    else
      printf '%s\t\n' "$(installed_path "$line")"
    fi
  done < "$MANIFEST"
}

recorded_hash() {
  local want="$1" path hash
  while IFS=$'\t' read -r path hash; do
    [ "$path" = "$want" ] && { echo "$hash"; return 0; }
  done < <(installed_records)
  return 0
}

# **The steps of `install-mustdo.txt` that a file can prove, reported after every install and by `--check`.**
# The reader: "if user dont follow install-mustdo, the error message will be out after install". One `ERROR` line
# per step not done, naming the step and the fix, and exit 1 — the files are installed either way. Approving and
# asking for a change happen in the chat, so no file can show them and they are not checked.
# `NGINX_DIR` exists so `verify.sh` can prove the nginx line without a live web root.
NGINX_DIR="${NGINX_DIR:-/etc/nginx}"
MUSTDO_ERRORS=0
FIRST_STEP_LEFT=0
mustdo_error() {
  echo "  ERROR  $1"
  MUSTDO_ERRORS=$((MUSTDO_ERRORS + 1))
}
mustdo_report() {
  local line found served_by="" root
  echo
  if is_project "$TARGET"; then
    # STEP 1, 2 and 3 are `hookkit.mustdo_problems` — the same list the setup warning in every reply reads.
    found="$( python3 - "$HERE" "$TARGET" <<'PY'
import sys
sys.path.insert(0, sys.argv[1])
from pathlib import Path
import hookkit
for line in hookkit.mustdo_problems(Path(sys.argv[2]), with_svn=False):
    print(line)
PY
)" || true
    while IFS= read -r line; do
      [ -n "$line" ] && mustdo_error "$line"
    done <<< "$found"
    # STEP 4: `svn.py check` prints one line per problem, and tries the server once the file is complete.
    found="$( python3 "$HERE/svn.py" check "$TARGET" 2>&1 )" || true
    while IFS= read -r line; do
      [ -n "$line" ] && mustdo_error "STEP 4 (SVN) — $line"
    done <<< "$found"
  else
    # **Right after an install this is the normal state, so it is said as the next step, not as an ERROR.** The
    # reader, of `ERROR STEP 2 — … has no .cursor/docs/WORKFLOW.md yet … Then run this install again`: "this error
    # message is scarry". Since `2026-11-25.101` any message in the chat writes the documents. Still counted, so the
    # exit code and `--check` say the step is not done.
    echo "  Installed. One step left:"
    echo "    Open $TARGET in Cursor and send any message in its chat."
    echo "    The AI sets up the project's documents there, and tells you anything else still missing."
    FIRST_STEP_LEFT=1
    MUSTDO_ERRORS=$((MUSTDO_ERRORS + 1))
  fi
  # **A web root serves dot-folders too, unless it is told not to.** Moving the documents into `.cursor/docs/`
  # takes them off the top level, but nginx serves `/.cursor/docs/ARCHITECTURE.md` as readily as
  # `/ARCHITECTURE.md` — and now `/.cursor/svn.conf`, which holds a password. Measured on the server this kit was
  # written on: four sites under `/var/www/html`, and the only `location ~ /\.` rule was a commented line in
  # `nginx.conf.default`. A report, not a change — the web server is not this kit's to edit.
  while IFS= read -r root; do
    case "$TARGET/" in "${root%/}/"*) served_by="$root" ;; esac
  done < <(grep -rhoE '^\s*root\s+[^;]+' "$NGINX_DIR" 2>/dev/null | awk '{print $2}')
  if [ -n "$served_by" ] && ! grep -rqE '^\s*location\s+~\*?\s+/\\\.' "$NGINX_DIR" 2>/dev/null; then
    # One line, because the folder-of-projects table shows each ERROR line and nothing after it.
    mustdo_error "nginx — $TARGET is inside the nginx root $served_by, and no rule hides dot-folders, so .cursor/ (documents, hooks, svn.conf) can be downloaded. Add  location ~ /\\. { deny all; }  to its server block, then reload nginx."
  fi
  if [ "$MUSTDO_ERRORS" -eq 0 ]; then
    echo "  install-mustdo: every step a file can prove is done."
  elif [ "$MUSTDO_ERRORS" -gt "$FIRST_STEP_LEFT" ]; then
    echo "  $MUSTDO_ERRORS install-mustdo step(s) not done — each ERROR names the step in"
    echo "  .cursor/docs/install-mustdo.txt and the fix. The kit's files are installed either way."
  fi
}

# **`--check` answers one question and writes nothing**: is this copy current? Exit 1 when it is not,
# so it can gate a deployment. A file the kit never installed is the firm's own hook and is not this
# command's business, so only paths on the manifest can be reported stale.
if [ "$CHECK" -eq 1 ]; then
  echo "Checking $TARGET"
  echo "  kit: $KIT_VERSION   installed: $INSTALLED_VERSION"
  behind=0
  stale=0
  while IFS= read -r name; do
    [ -n "$name" ] || continue
    src="$(source_of "$name")"
    dest="$(dest_of "$name")"
    # The sheet sits in `.cursor/docs/` in the source kit; there, that path *is* the destination.
    if [ "$src" -ef "$dest" ]; then
      continue
    fi
    if [ ! -e "$dest" ]; then
      echo "  missing   $name"
      behind=$((behind + 1))
    elif ! cmp -s "$src" "$dest"; then
      echo "  differs   $name"
      behind=$((behind + 1))
    fi
  done < <(shipped_names)

  if [ -f "$MANIFEST" ]; then
    while IFS=$'\t' read -r path hash; do
      [ -n "$path" ] || continue
      is_shipped_path "$path" && continue
      [ -e "$TARGET/$path" ] || continue
      echo "  stale     $path (installed by an earlier kit, no longer maintained there)"
      behind=$((behind + 1))
      stale=$((stale + 1))
    done < <(installed_records)
  else
    echo "  no .kit-manifest — this copy predates the record, so what it holds cannot be listed."
    echo "  The next --force run writes the record and reports any file the kit no longer ships."
  fi

  echo
  if [ "$behind" -eq 0 ]; then
    echo "  This copy is current ($KIT_VERSION)."
  else
    echo "  $behind file(s) behind. Upgrade with:  $HOOKS_DIR/install.sh --force $TARGET"
    [ "$stale" -gt 0 ] && echo "  $stale of them is a file this kit dropped; the upgrade removes it."
  fi
  # The same install-mustdo errors as an install, so a pipeline gating on `--check` sees them too.
  mustdo_report
  if [ "$behind" -gt 0 ] || [ "$MUSTDO_ERRORS" -gt 0 ]; then
    exit 1
  fi
  exit 0
fi

echo "Installing the guardrail kit into $TARGET"
if [ "$INSTALLED_VERSION" != "$KIT_VERSION" ]; then
  echo "  version: $INSTALLED_VERSION -> $KIT_VERSION"
fi
DOCS_DIR="$TARGET/.cursor/docs"
mkdir -p "$HOOKS_DIR" "$TARGET/.cursor/rules" "$DOCS_DIR"

# **A project's documents live in `.cursor/docs/`, never beside its code.** A project folder that is also a
# web root serves its top level, so an `ARCHITECTURE.md` there is a download. Every `.md` at the top of an
# enrolled project moves — the kit's documents and the project's own. A name already in `.cursor/docs/` is
# never overwritten: an identical top copy is removed, a different one is left and named.
if is_project "$TARGET"; then
  for doc in "$TARGET"/*.md; do
    [ -f "$doc" ] || continue
    name="$(basename "$doc")"
    if [ ! -e "$DOCS_DIR/$name" ]; then
      mv "$doc" "$DOCS_DIR/$name"
      echo "  moved   $name -> .cursor/docs/"
    elif cmp -s "$doc" "$DOCS_DIR/$name"; then
      rm -f "$doc"
      echo "  removed $name from the top (the same file is in .cursor/docs/)"
    else
      echo "  kept    $name at the top — .cursor/docs/$name differs; merge them, then delete the top one"
    fi
  done
fi

copied=0
skipped=0
conflict=0
# **Before the installer destroys content, it leaves a copy beside it.** Measured: `--force` silently
# discarded a person's edit to a hook. `<name>.pre-upgrade` is inert — nothing registers it — and is
# safe to delete once the upgrade is seen to work.
keep_copy() {
  local destination="$1" what="$2"
  if [ -e "$destination.pre-upgrade" ]; then
    # One backup per file, overwritten. A backup that has itself been backed up is just clutter.
    rm -f "$destination.pre-upgrade"
  fi
  cp "$destination" "$destination.pre-upgrade"
  echo "  backup  $(basename "$destination").pre-upgrade (before $what)"
}

# **Only a file that may hold someone's edit is backed up.** The manifest records the hash this kit
# installed, so a file still matching it is exactly as the kit left it and replacing it loses nothing.
# A file that differs, or a record written before hashes were kept, is copied first.
keep_if_edited() {
  local destination="$1" path="$2" what="$3" recorded
  recorded="$(recorded_hash "$path")"
  [ -n "$recorded" ] || { keep_copy "$destination" "$what"; return 0; }
  if [ "$(file_hash < "$destination")" = "$recorded" ]; then
    return 0
  fi
  keep_copy "$destination" "$what — this differs from what the kit installed"
}

# **The scripts and the handbook travel with the kit.** They were left out at first, so an installed
# copy had no `verify.sh` — the one command that lets a firm prove the install works.
while IFS= read -r name; do
  [ -n "$name" ] || continue
  file="$(source_of "$name")"
  destination="$(dest_of "$name")"
  # **The source kit is not a copy of itself.** `install-mustdo.txt` lives in `.cursor/docs/`, which is
  # where it already is when this runs in the source folder — copying it into `hooks/` would leave two
  # different sheets in one workspace and `--check` comparing a file against itself in the wrong place.
  if [ "$file" -ef "$destination" ]; then
    skipped=$((skipped + 1))
    continue
  fi
  if [ -e "$destination" ] && cmp -s "$file" "$destination"; then
    skipped=$((skipped + 1))
    continue
  fi
  if [ -e "$destination" ] && [ "$FORCE" -ne 1 ]; then
    echo "  kept    $name (already present and different — use --force to replace)"
    conflict=$((conflict + 1))
    continue
  fi
  if [ -e "$destination" ]; then
    keep_if_edited "$destination" "$(relative_to_target "$destination")" "upgrade"
  fi
  cp "$file" "$destination"
  # Executable, because a hook is run by path. A template is not a program.
  case "$name" in *.py|*.sh) chmod 755 "$destination" ;; esac
  echo "  wrote   $name"
  copied=$((copied + 1))
done < <(shipped_names)

# **A path this kit installed and no longer maintains is removed here.** Measured twice: a hook dropped
# from the kit stayed installed and stayed registered, so dead code kept running; and a file the kit moved
# (`install-mustdo.txt`, from `hooks/` to the workspace root, then to `.cursor/docs/`) left a second copy behind. Only paths on the
# manifest are removed — a firm's own hook is not on it, and this is the one destructive step in an
# otherwise additive installer.
removed=0
REMOVED_NAMES=""
if [ -f "$MANIFEST" ]; then
  while IFS=$'\t' read -r path hash; do
    [ -n "$path" ] || continue
    is_shipped_path "$path" && continue
    # Named even when the file is already gone — deleted by a patch or by hand — or its `hooks.json` row
    # would stay registered and run a command that no longer exists.
    REMOVED_NAMES="$REMOVED_NAMES
$path"
    destination="$TARGET/$path"
    [ -e "$destination" ] || continue
    # A copy that still matches the manifest is the kit's own and preserves nothing; only an edited one is kept.
    if [ "$(file_hash < "$destination")" != "$hash" ]; then
      keep_copy "$destination" "removal — this kit no longer maintains it"
    fi
    rm -f "$destination"
    echo "  removed $path"
    removed=$((removed + 1))
  done < <(installed_records)
fi

# **Logs whose writers are gone.** Until 2026-11-25.40 the hooks logged up to 2,000 characters of each payload,
# so `pre-edit.log` held whole edited files — `config.yaml` with its API key among them. Every decision now goes
# to `decisions.log` as one line; these files have no writer left and are removed, not kept as a leak.
# `.last-prompt.json` held the reader's last prompt for the ambiguous-prompt check, deleted in 2026-11-25.44.
for retired in pre-edit.log deploy.log stop.log duplicates.log first-run.log .deploy-ok.json .last-prompt.json; do
  if [ -e "$HOOKS_DIR/$retired" ]; then
    rm -f "$HOOKS_DIR/$retired"
    echo "  removed $retired (no hook writes it any more)"
  fi
done

# **A backup that matches what is installed preserves nothing**, so it is cleared. A backup that differs
# is named and left alone: it may be someone's edit, and deleting one is the reader's decision because
# this is the only place in the kit that could destroy work. Most are previous kit versions, which is
# untidy but harmless — and telling them apart from an edit cannot be done reliably, so the installer does
# not pretend to. Measured: an earlier version backed up every replaced file unconditionally and left
# fifteen `.pre-upgrade` files across four projects, every one a previous kit version.
pending=0
for backup in "$HOOKS_DIR"/*.pre-upgrade "$TARGET/.cursor/rules"/*.pre-upgrade; do
  [ -e "$backup" ] || continue
  original="${backup%.pre-upgrade}"
  if [ -e "$original" ] && cmp -s "$original" "$backup"; then
    rm -f "$backup"
    echo "  cleared $(basename "$backup") (identical to the file installed)"
  else
    pending=$((pending + 1))
    echo "  kept    $(basename "$backup") (differs — check it, then delete it)"
  fi
done
[ "$pending" -gt 0 ] && echo "  $pending backup(s) above are safe to delete once checked; they are not used by any hook."

# The record itself, written last so a half-finished run does not claim files it never copied. Each line
# is `<md5> <path>`, which is what lets the next upgrade tell an untouched file from an edited one.
: > "$MANIFEST"
while IFS= read -r path; do
  [ -n "$path" ] && printf '%s %s\n' "$(file_hash < "$TARGET/$path")" "$path" >> "$MANIFEST"
done < <(shipped_paths)
echo "$KIT_VERSION" > "$HOOKS_DIR/VERSION"

# Every hook this kit owns, so the merge can update its own entries and leave the firm's alone.
# Each line is: event, script, failClosed, matcher, timeout, loop_limit ("-" for none).
#
# **A guard is `true`, a convenience is `false`.** Measured: `gate-understanding.py` was `false`, a
# malformed path made it crash, and the unapproved edit it was guarding went through. The three gates that
# decide whether code may be written or deployed fail closed; the rest only lose a reminder if they fail.
# **`gate-understanding.py` reads shell commands too** — its check for a command that writes `Approved: yes`
# needs the command. Measured: it was registered for edits only, in every folder, so
# `cd <project>/.cursor/docs && sed -i 's/Approved: no/Approved: yes/' WORKFLOW.md` passed every hook.
HOOKS="beforeShellExecution gate-release.py true systemctl|service|svn.py 10 -
afterShellExecution gate-release.py false systemctl|service|svn.py 20 -
afterShellExecution gate-understanding.py false .* 10 -
beforeShellExecution guard-hooks.py true .* 10 -
beforeShellExecution gate-understanding.py true .* 10 -
preToolUse gate-understanding.py true Write|StrReplace|Edit|Delete|EditNotebook|NotebookEdit|Grep|Glob 10 -
preToolUse guard-hooks.py true Write|StrReplace|Edit|Delete|EditNotebook|NotebookEdit 10 -
beforeReadFile gate-understanding.py true Read 10 -
beforeSubmitPrompt remember-prompt.py false * 5 -
beforeSubmitPrompt first-run.py false * 10 -
postToolUse read-journal.py false Read|Grep|Glob|Shell|Write|StrReplace|Edit|Delete 10 -
postToolUseFailure read-journal.py false Shell 10 -
afterAgentResponse nudge-reply.py false * 10 -
stop nudge-reply.py false * 10 2
sessionStart first-run.py false * 10 -"

# **Merged with Python, not with a shell heredoc.** JSON has no comments and no trailing commas, and
# rebuilding it by hand in bash is how a firm loses the hooks it already had.
python3 - "$CONFIG" "$HOOKS" "$REMOVED_NAMES" <<'PY'
import json
import sys
from pathlib import Path

config = Path(sys.argv[1])
rows = [line.split(" ", 5) for line in sys.argv[2].splitlines() if line.strip()]

# **A removed file must lose its rows too.** Measured: the upgrade deleted a dropped hook's file and left
# its `hooks.json` entry behind, so the config registered a command that no longer exists. Worse than the
# dead file it replaced. The paths come from the manifest, so only this kit's own rows are dropped.
removed = {path for path in sys.argv[3].split() if path}

existing = {"version": 1, "hooks": {}}
if config.is_file():
    try:
        existing = json.loads(config.read_text())
    except ValueError:
        # **Never clobber a file we cannot read.** A broken config is the reader's to fix, and
        # replacing it would throw away whatever hooks it did hold.
        print(f"  {config} is not valid JSON — left untouched. Fix it and re-run.")
        raise SystemExit(0)
if not isinstance(existing, dict):
    existing = {"version": 1, "hooks": {}}
existing.setdefault("version", 1)
hooks = existing.setdefault("hooks", {})

# **A command may own more than one event.** `guard-hooks.py` is registered on both
# `beforeShellExecution` and `preToolUse`, and keying the owner by script kept only the last row — so the
# other registration was dropped and re-added on every run, which showed as a phantom "1 added" while the
# file stayed identical. The owner is therefore a **set of events per command**.
# `rows` is already split into fields, so read them by index: calling `split` on a list raised
# `AttributeError` and aborted the whole merge, which is why one install reported nothing at all.
owned: dict[str, set[str]] = {}
for row in rows:
    owned.setdefault(f".cursor/hooks/{row[1]}", set()).add(row[0])

# **A hook moved between events leaves a stale row behind.** Measured: `smoke-after-restart.py` was
# moved to `afterShellExecution`, and every copy kept the old `beforeShellExecution` row, so the check ran
# twice — once against the process the restart was about to replace. The merge adds and updates; it never
# removed. This drops the kit's own command from any event that does not own it now.
for event, entries in list(hooks.items()):
    if not isinstance(entries, list):
        continue
    hooks[event] = [e for e in entries
                    if not (isinstance(e, dict)
                            and (e.get("command") in removed
                                 or (e.get("command") in owned
                                     and event not in owned[e.get("command")])))]

added = 0
updated = 0
for event, script, fail_closed, matcher, timeout, loop in rows:
    entry = {
        "command": f".cursor/hooks/{script}",
        "matcher": matcher,
        "timeout": int(timeout),
        "failClosed": fail_closed == "true",
    }
    if loop != "-":
        entry["loop_limit"] = int(loop)
    bucket = hooks.setdefault(event, [])
    # A hook is identified by its command, not by its position: a firm may have reordered the list.
    found = next((item for item in bucket
                  if isinstance(item, dict) and item.get("command") == entry["command"]), None)
    if found is None:
        bucket.append(entry)
        added += 1
    else:
        # Counted only when it changed: "10 updated" on every run, beside "restart the agent after a changed
        # entry", made agents advise a restart after updates that changed no entry.
        before = dict(found)
        found.update(entry)
        if found != before:
            updated += 1

config.parent.mkdir(parents=True, exist_ok=True)
config.write_text(json.dumps(existing, indent=2) + "\n")
print(f"  hooks.json: {added} added, {updated} updated, {len(hooks)} event(s) in total")
PY

# **Qwen Code runs the same hooks, through one adapter.** Qwen reads `.qwen/settings.json`, not
# `hooks.json`; `qwen-adapter.py` turns each Qwen event into the Cursor one and runs the entries above, so the
# list of what runs stays in one file. `context.fileName` makes Qwen load the two rules Cursor always loads,
# in place of `QWEN.md` — measured: Qwen 0.29.7 reads only names in that list, and paths into `.cursor/` work.
# Merged like `hooks.json`: the reader's other settings and hooks are kept, ours are found by command.
python3 - "$TARGET" <<'PY'
import json
import sys
from pathlib import Path

target = Path(sys.argv[1]).resolve()
settings = target / ".qwen" / "settings.json"
command = f"python3 {target}/.cursor/hooks/qwen-adapter.py"
events = ["SessionStart", "UserPromptSubmit", "PreToolUse", "PostToolUse", "PostToolUseFailure", "Stop"]
context_files = [".cursor/rules/rules.mdc", ".cursor/rules/project-docs.mdc"]
# What Qwen may do without a click — measured in organization's Qwen on 2026-12-11: the reader clicked 34 edits,
# 33 browser steps and 30 shell commands in one session, most of them checks, clean-ups and kit commits. Cursor
# asks for none of them; the gates still judge each one. A `deny` rule wins in Qwen, so a reader blocks one there.
# **A `Bash(...)` rule is a prefix, not a command.** Qwen matches `Bash(x)` against `x` and `x <anything>`, and a
# `>` write rides along. Measured with Qwen's own `PermissionManager` (`.159`): `Bash(rm -rf .playwright-mcp)`
# allowed `rm -rf .playwright-mcp /etc`, and `Bash(grep *)` allowed `grep a b > /etc/x`. So no `rm` rule, and the
# `ask` rule makes any command holding `>` ask — Qwen's explicit ask beats an allow. A substitution rides along
# the same way: `.161` measured `grep x $(rm -rf data)` allowed, so `$`, a backtick and `<(` ask too (`$HOME`
# measured still allowed). With a `cd` in the command, Qwen judges a part with no rule on the whole command, so
# `cd <project> && node --check a.js && echo ok` asked: hence the `cd` to this folder only, `echo` and `tail`.
# Not here: `date` (`date -s` sets the clock), a restart, inline scripts, any `rm`.
allowed = ["Edit", "mcp__playwright", "Bash(node --check *)", "Bash(wc *)", "Bash(grep *)", "Bash(svn status*)",
           "Bash(python3 .cursor/hooks/svn.py commit *)", "Bash(python3 .cursor/hooks/svn.py update*)",
           "Bash(python3 .cursor/hooks/check-drift.py --check .)",
           "Bash(python3 -m py_compile *)", "Bash(/usr/bin/python3.11 -m py_compile *)",
           f"Bash(cd {target})", "Bash(echo *)", "Bash(tail *)"]
asked = ["Bash(*>*)", "Bash(*$*)", "Bash(*`*)", "Bash(*<(*)"]
retired = ["Bash(rm -rf .playwright-mcp)"]

existing: dict = {}
if settings.is_file():
    try:
        existing = json.loads(settings.read_text())
    except ValueError:
        print(f"  {settings} is not valid JSON — left untouched. Fix it and re-run.")
        raise SystemExit(0)
if not isinstance(existing, dict):
    existing = {}
before = json.dumps(existing, sort_keys=True)

hooks = existing.setdefault("hooks", {})
for event in events:
    groups = [group for group in hooks.get(event, []) if isinstance(group, dict)]
    ours = [hook for group in groups for hook in group.get("hooks", [])
            if isinstance(hook, dict) and str(hook.get("command", "")).endswith("/.cursor/hooks/qwen-adapter.py")]
    if ours:
        for hook in ours:
            hook["command"] = command
    else:
        groups.append({"matcher": "*", "hooks": [{"type": "command", "command": command}]})
    hooks[event] = groups
existing.setdefault("context", {})["fileName"] = context_files
permissions = existing.get("permissions")
if not isinstance(permissions, dict):
    permissions = existing["permissions"] = {}
for kind, rules in (("allow", allowed), ("ask", asked)):
    if not isinstance(permissions.get(kind), list):
        permissions[kind] = []
    permissions[kind] += [rule for rule in rules if rule not in permissions[kind]]
permissions["allow"] = [rule for rule in permissions["allow"] if rule not in retired]

if json.dumps(existing, sort_keys=True) == before:
    print("  .qwen/settings.json: unchanged")
else:
    settings.parent.mkdir(parents=True, exist_ok=True)
    settings.write_text(json.dumps(existing, indent=2) + "\n")
    # Measured in Qwen 0.29.7: project hooks stay off until approved once in an interactive `qwen` here, and
    # `qwen -p` skips them with a warning until then. The block is the same every release, so it is asked once.
    print("  .qwen/settings.json: written — open `qwen` in this project once and approve its hooks")
PY

# **`AGENTS.md` is written only into a project, never into a workspace of them.** A skeleton for a folder
# of projects would describe none of them. A project is recognised by its `WORKFLOW.md`, which is what
# makes it governed — enrol first, then install.
if is_project "$TARGET"; then
  if [ -e "$DOCS_DIR/AGENTS.md" ]; then
    echo "  kept    AGENTS.md (already present — never overwritten)"
  else
    cp "$HERE/AGENTS.md.template" "$DOCS_DIR/AGENTS.md"
    echo "  wrote   AGENTS.md from the template — fill it in, or delete it"
  fi

  # **The ledger, created only when absent — and the difference from `AGENTS.md` above is the point.**
  # Measured: the kit's own rule says *"what changed, and why? → `CHANGELOG.md`, appended, never
  # rewritten"*, while `install.sh` refused to ship one at all, so every project was missing the file the
  # rule named. Measured in this workspace: `organization` kept a Release page, `bot` had a
  # describe-the-present memory file with **zero dated entries**, and `newbot` and `diagram` had nothing.
  #
  # **Never overwritten, and a template rather than a file.** With `--force`, a destination that differs is
  # replaced — so shipping a real `CHANGELOG.md` would have erased `organization`'s history on the next
  # install. The template cannot: it is copied once, and from then on the project owns the file.
  if [ -e "$DOCS_DIR/CHANGELOG.md" ]; then
    echo "  kept    CHANGELOG.md (already present — never overwritten)"
  else
    cp "$HERE/CHANGELOG.md.template" "$DOCS_DIR/CHANGELOG.md"
    echo "  wrote   CHANGELOG.md from the template — the release gate now asks for an entry"
  fi

  # **Each project's SVN settings, created once and then the project's own.** The reader: "different project
  # from programmer will have different svn repos and password and pem". Never overwritten, like the changelog
  # above, and readable by root only from the first byte, because it is about to hold a password.
  if [ -e "$TARGET/.cursor/svn.conf" ]; then
    echo "  kept    svn.conf (already present — never overwritten)"
  else
    (umask 077 && cp "$HERE/svn.conf.template" "$TARGET/.cursor/svn.conf")
    echo "  wrote   svn.conf from the template — fill in url, username, and password or pem (install-mustdo STEP 4)"
  fi

  # **The drift check is declared by the installer, not typed by the reader.** Measured: the sheet's last
  # step asked a person to add `Docs: python3 .cursor/hooks/check-drift.py .` to `WORKFLOW.md` by hand — the
  # same mistake as asking them to edit `Approved:` by hand, and the same failure: a step people skip. The
  # line is what makes `gate-release.py` run the drift check, so leaving it out silently switches that check
  # off. It is only added when absent, so a project's own choice is never overwritten.
  # **The line it wrote before had no `--check`, and is upgraded.** Measured: without the flag the tool prints
  # its findings and exits 0, so the gate ran it on every restart and could never refuse. Only that exact line
  # is rewritten; any other `Docs:` line is the project's own.
  OLD_DRIFT='Docs: python3 .cursor/hooks/check-drift.py .'
  if grep -qxF "$OLD_DRIFT" "$DOCS_DIR/WORKFLOW.md" 2>/dev/null; then
    # `-i.bak` is the one in-place form GNU and BSD (macOS) sed both accept; a bare `-i` fails on a Mac.
    sed -i.bak 's|^Docs: python3 \.cursor/hooks/check-drift\.py \.$|Docs: python3 .cursor/hooks/check-drift.py --check .|' \
      "$DOCS_DIR/WORKFLOW.md" && rm -f "$DOCS_DIR/WORKFLOW.md.bak"
    echo "  upgraded Docs: check-drift.py now runs with --check (without it the gate could never refuse)"
  elif ! grep -q '^Docs:.*check-drift' "$DOCS_DIR/WORKFLOW.md" 2>/dev/null; then
    python3 - "$DOCS_DIR/WORKFLOW.md" <<'PY'
import re, sys
from pathlib import Path
path = Path(sys.argv[1])
try:
    text = path.read_text(errors="replace")
except OSError:
    raise SystemExit(0)
line = "Docs: python3 .cursor/hooks/check-drift.py --check ."
# After `Release:` when the file has one — that is where the header's fact lines live — else after `Next:`.
if re.search(r"^Release:.*$", text, re.M):
    text = re.sub(r"(^Release:.*$)", r"\1\n" + line, text, count=1, flags=re.M)
elif re.search(r"^Next:.*$", text, re.M):
    text = re.sub(r"(^Next:.*$)", r"\1\n" + line, text, count=1, flags=re.M)
else:
    text = text.rstrip() + "\n" + line + "\n"
try:
    path.write_text(text)
except OSError:
    pass
PY
    echo "  wrote   Docs: check-drift.py --check . into WORKFLOW.md (the release gate runs it before a deploy)"
  fi
else
  # **Two different folders look alike here, and the message must not confuse them.** A folder that
  # *holds* projects gets no `AGENTS.md`: a copy at that root would be read as instructions for every
  # project and belong to none. A single project that simply has not been enrolled yet is a different
  # case — measured: installing into a plain FastAPI folder printed "This is a workspace of projects",
  # which is false, and then told the reader to go and create a file the kit itself was about to write.
  enrolled=0
  for dir in "$TARGET"/*/; do
    is_project "$dir" && enrolled=$((enrolled + 1))
  done
  if [ "$enrolled" -gt 0 ]; then
    # A workspace of projects: the facts file belongs inside each one.
    echo "  This folder holds $enrolled project(s), so AGENTS.md belongs inside each one. Still missing:"
    missing=0
    for dir in "$TARGET"/*/; do
      is_project "$dir" || continue
      [ -e "$dir.cursor/docs/AGENTS.md" ] && continue
      missing=$((missing + 1))
      echo "      cp $HOOKS_DIR/AGENTS.md.template $dir.cursor/docs/AGENTS.md"
    done
    [ "$missing" -eq 0 ] && echo "      (every enrolled project already has one)"
  else
    # A single project that is not enrolled yet: the first session writes the file, not this installer.
    echo "  AGENTS.md is written by the first session, when Cursor opens this folder —"
    echo "  together with WORKFLOW.md, ARCHITECTURE.md and FLOW.md, in .cursor/docs/. Nothing to do here."
  fi
fi

echo
echo "  files copied: $copied, already in place: $skipped, kept as they were: $conflict"
echo
# **The footer must match the folder it just installed into.** Measured: a folder holding two enrolled
# projects was told "the first session writes WORKFLOW.md" — which it already had, twice — and a single
# unenrolled project was told the same sentence twice in a row. One footer, three true cases.
if is_project "$TARGET"; then
  echo "Next: open this folder in Cursor. The gates are live and will ask for the restatement before"
  echo "any code is written. Prove the install works:  $HOOKS_DIR/verify.sh"
else
  enrolled_here=0
  for dir in "$TARGET"/*/; do
    is_project "$dir" && enrolled_here=$((enrolled_here + 1))
  done
  if [ "$enrolled_here" -gt 0 ]; then
    echo "Next: give each of the $enrolled_here project(s) an AGENTS.md, as listed above, then open"
    echo "whichever project you are working on. Prove the install works:  $HOOKS_DIR/verify.sh"
  else
    echo "Next: open this folder in Cursor. The first session writes WORKFLOW.md, ARCHITECTURE.md,"
    echo "FLOW.md and AGENTS.md into .cursor/docs/ — the installer cannot, because it does not know the code."
    echo "Then prove the install works:  $HOOKS_DIR/verify.sh"
  fi
fi
echo
echo "Hook code is re-read on each call, so a changed .py takes effect at once. A new or changed"
echo "entry in hooks.json is untested — reload the window after one."

# **After a kit version bump, the open chat still holds the old rules.** Measured 2026-12-06: the docs rule
# was rewritten four times while a chat kept an older release. Hook scripts reload each call; the rules
# text in an open chat does not. So a version change always alarms — not only when hooks.json changed.
# Same-version `--force` stays quiet (no sticky-rules gap). The marker is claimed by `first-run.py` into a
# `KitNote` so the next answer must tell the reader once.
if [ "$INSTALLED_VERSION" != "$KIT_VERSION" ]; then
  echo
  echo "⚠ RELOAD NEEDED: kit $INSTALLED_VERSION → $KIT_VERSION"
  echo "  Reload the window (Ctrl+Shift+P → Developer: Reload Window; in Qwen, quit and start qwen again) so the new rules load."
  printf '%s\n' "Kit was $INSTALLED_VERSION; now $KIT_VERSION — reload the window so the new rules load." \
    > "$HOOKS_DIR/.reload-alarm"
fi

# **Say whether this install governs anything.** A gate that governs nothing is the failure nobody
# notices: measured, a kit installed at a folder that *holds* projects but is not one itself copied
# every file, reported success, and every gate answered `allow`. `hookkit.ROOT` becomes that holding
# folder, and an edit to `<holding>/<project>/x.py` resolves to project `<holding>` — which has no
# `WORKFLOW.md`, which is why nothing is governed. The same kit installed *inside* a project, or one
# folder above the projects, governs correctly.
#
# This is a report, not a refusal. A person may have a reason, and the installer's job is to stop the
# silence — not to decide.
echo
if is_project "$TARGET"; then
  echo "  This install governs: $TARGET itself (it carries WORKFLOW.md)."
else
  enrolled=0
  for dir in "$TARGET"/*/; do
    is_project "$dir" && enrolled=$((enrolled + 1))
  done
  # A folder that holds enrolled projects but is not one itself. The kit roots here, so every edit
  # beneath it resolves to this folder — and this folder is not governed.
  below=0
  for dir in "$TARGET"/*/; do
    is_project "$dir" && continue
    for sub in "$dir"*/; do
      is_project "$sub" && below=$((below + 1))
    done
  done
  if [ "$enrolled" -gt 0 ]; then
    echo "  This install governs: the $enrolled enrolled project(s) under $TARGET."
  fi
  if [ "$below" -gt 0 ]; then
    echo "  WARNING — this install governs NOTHING for $below project(s) nested a level deeper."
    echo "  $TARGET has no WORKFLOW.md, so an edit under its subfolders resolves to $TARGET,"
    echo "  which is not governed. Install into each project instead:"
    echo "      $HOOKS_DIR/install.sh --force <project>"
  fi
fi

mustdo_report
if [ "$MUSTDO_ERRORS" -gt 0 ]; then
  exit 1
fi
