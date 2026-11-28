# Guardrails for this workspace

Seven hooks and a rule file. They exist because a rule written in a document is read once and fades,
while a hook runs on the action itself.

**The whole kit is opt-in per project.** A project is governed when it carries a `.cursor/docs/WORKFLOW.md`.
Drop one in and the ritual applies; leave it out and nothing is blocked. Every project document lives in
`.cursor/docs/`, never at the project's top level, because a project folder that is also a web root serves
its top level as downloads. There is no list to keep in step,
and no project is jailed by another project's state — which is the bug this replaced: an edit inside one
project was refused because a *different* project's state file held a placeholder.

## Installing it

```bash
.cursor/hooks/install.sh                 # into this workspace
.cursor/hooks/install.sh /path/to/ws     # into another one
.cursor/hooks/install.sh --force /path   # upgrade: replace changed files, remove ones this kit dropped
.cursor/hooks/install.sh --check /path   # is that copy current? writes nothing, exit 1 if behind
.cursor/hooks/verify.sh                  # prove it works
```

**It merges, it never replaces.** A firm already has hooks of its own, so `install.sh` merges into an
existing `.cursor/hooks.json` — every existing entry is kept, and only a hook this kit owns (matched by
its command path) is updated. A config it cannot parse is **left untouched** and reported, because
replacing it would throw away whatever it held. Running it twice changes nothing the second time.

**`verify.sh` installs into a throwaway workspace under `/tmp`** and asserts each behaviour, then deletes
it. Nothing here is read or changed, so it is safe on a machine with real work on it — and its exit code
is 0 or 1, so a pipeline can gate on it.

**Editing a hook's Python takes effect immediately.** Measured in a running session: a new check was
added to a hook, and the very next tool call in the same session was refused by it. The hook
file is read from disk on each call, so only the entries in `hooks.json` are loaded at session start.

**A new or changed entry in `hooks.json` has not been measured** — restart the agent after one, rather
than trusting a guess. This paragraph replaces an earlier claim that *every* new hook needs a restart;
that claim was never tested, and the measurement above contradicts it. Telling a person to restart for a
change that already works is how a working guard gets distrusted.

## Upgrading a copy: one re-run, no deleting by hand

**An upgrade is the installer run again with `--force`.** Nothing is ever deleted by a person. The
installer records what it installed in `.cursor/hooks/.kit-manifest` and a stamp in
`.cursor/hooks/VERSION`, and the next run uses that record:

| the file | what an upgrade does |
|---|---|
| shipped by both kits, identical | left alone, counted as `already in place` |
| shipped by both, different, **untouched since installed** | replaced silently: the record shows it holds nothing of yours |
| shipped by both, different, **edited** | copied to `<name>.pre-upgrade`, then replaced, and named in the output |
| on the record, no longer maintained at that path | **removed**, with its `hooks.json` row — backed up first only if edited; the row goes even when the file is already gone |
| **not** on the record — the firm's own | never touched, never counted, never removed |
| `pre-edit.log`, `deploy.log`, `stop.log`, `duplicates.log`, `first-run.log`, `.deploy-ok.json`, `.last-prompt.json` | **removed**: no hook writes them any more, and the logs held payloads, secrets included |
| a `.md` at the top level of an enrolled project | **moved**, unchanged, into `.cursor/docs/`; a name already there is never overwritten — an identical top copy is removed, a different one is left and named |
| `AGENTS.md`, `WORKFLOW.md`, the state, `decisions.log` | content never touched: they are the reader's, not the kit's |

**A project inside an nginx root gets an `ERROR`.** nginx serves `/.cursor/docs/` — and `/.cursor/svn.conf` —
as readily as the top level unless a `location ~ /\. { deny all; }` rule says otherwise, so the install prints
that line when the project sits under an nginx `root` and no active rule hides dot-folders. It reports; it never
edits the web server.

**Every install ends with the steps of `install-mustdo.txt` that a file can prove.** One `ERROR  STEP n` line per
step not done — the four documents (2), no template left (3), the drift line (7), SVN (8), nginx — and exit 1;
the files are copied either way, and `--check` prints the same lines. The folder-of-projects table repeats them
under each project's row.

**Each project gets its own `.cursor/svn.conf`**, written once from `svn.conf.template`, mode 600, never
overwritten: `url`, `username`, and `password` or `pem` (a full path; keys live in `/root/pem/`). `svn.py`
connects with it:

```bash
python3 .cursor/hooks/svn.py check               # the file, the key, the server
python3 .cursor/hooks/svn.py checkout            # this folder becomes the working copy
python3 .cursor/hooks/svn.py commit -m "<release>"
python3 .cursor/hooks/svn.py log                 # the last 10 commits
python3 .cursor/hooks/svn.py diff -r 3           # what commit 3 changed; without -r, what is not committed
python3 .cursor/hooks/svn.py revert -r 3         # files back as in commit 3, then commit -m "revert to r3"
```

**The repository has the project's name** (case, `-`, `_` ignored), or `check` reports an error — measured: a
copied `svn.conf` pointed `organization` at projectHook's repository. **`commit` refuses data and secrets**:
a path about to be added named `*.db`, `*.sqlite*`, `*.key`, `*.crt`, `.env`, `config.yaml`, or inside `data/`,
is listed, nothing stays scheduled, and nothing is uploaded until it is ignored.

**`revert` is a new commit, not a rewind**, and it is refused while anything is uncommitted. The undo lands on
the files; the release gate refuses the restart until it is committed, so history keeps every revision.
It also brings back that commit's kit hooks — re-install afterwards if `install.sh --check` says behind.

`checkout` ignores `svn.conf`, `*.pem` and the hooks' runtime files, so none is ever committed. Once a project
names a `url`, `gate-release.py` refuses a restart while `svn status` shows anything, and writes `r<N>` into
`Release:` after it ran. A password reaches ssh through `SSH_ASKPASS`, never an argument list.

**The record holds a hash, and that is what makes `--force` safe.** `.cursor/hooks/.kit-manifest` is one
`<md5> <path>` line per installed file. A file still matching its recorded hash is exactly as the kit left
it, so replacing it loses nothing and no backup is written. A file that no longer matches holds someone's
edit, and only then is it copied aside. A record written before hashes were kept has no hash, so its file
counts as possibly edited and is backed up once — the run that adds the hash is the last one that
clutters.

**A backup is never deleted by the installer while it differs from the installed file.** It is named in
the output and left alone, because it may be the only copy of a person's edit. One that is *identical* is
cleared, since it preserves nothing. Measured: an earlier version of this installer backed up every
replaced file unconditionally and left fifteen `.pre-upgrade` files across four projects, all of them
previous kit versions — so they are now listed as you upgrade, and the choice to delete is yours.

**Ask before upgrading.** `--check` prints `same / differs / missing / stale` for every file and writes
nothing; exit code 1 means the copy is behind, so a pipeline can gate on it.

```bash
.cursor/hooks/install.sh --check /scripts/organization    # is it current?
.cursor/hooks/install.sh --force /scripts/organization    # upgrade it
```

**A copy with no manifest and no `VERSION` still upgrades.** Measured as a first-class case, because a
programmer may copy the folder by hand instead of running the installer: `--check` reports that what the
copy holds cannot be listed, `--force` installs and writes the record, and the run reports its previous
version as `unknown` rather than pretending it was current. **That first upgrade cannot clean up
retroactively** — with no record of what the old kit installed, there is no safe way to tell its files
from the firm's. From the second run onwards, removal works.

**The removal step is the only destructive one, and the record is why it is safe.** Only a path this
kit's own record names is removed. Measured twice: a dropped hook was deleted but its `hooks.json` row
survived, leaving the config pointing at a command that no longer existed — worse than the dead file; and
a file the kit **moved** (`install-mustdo.txt`, from `hooks/` to the workspace root, now `.cursor/docs/`) left a second copy
behind, because a record of bare names cannot tell one location from another. So the record stores paths,
and the merge drops the file and its row together.

**A record written by an earlier kit is understood, not ignored.** `2026-11-22.1` wrote bare names and put
everything except the rules in `hooks/`; that mapping is applied on read, which is how an upgrading
project can clean up after the kit it is replacing. This was measured: without it, `hooks/install-mustdo.txt`
survived the very change that moved it.

## How the workspace is opened

**One window per project.** Open the project folder itself, not the folder above it. Each project the
kit has been installed into carries its own `.cursor/`, so the guards apply to every path in that
folder, and a `systemctl restart` of its own unit is gated.

**Per project is the shape that works, wherever the project lives.** `hookkit.ROOT` is `parents[2]` of
the hook file, so `<anywhere>/myproject/.cursor/hooks/hookkit.py` roots on `<anywhere>/myproject` and
governs it. The project is governed because it **carries a `WORKFLOW.md`**, not because of its path and
not because of any folder name.

**An install that governs nothing is silent, and that is how it goes unnoticed.** Measured: a kit
installed at a folder that *holds* projects but is not one itself copied every file, reported success,
and every gate answered `allow`. `ROOT` became that holding folder, so an edit to
`<holding>/<proj>/x.py` resolved to project `<holding>` — which is not governed. `install.sh` now prints
what the install governs and warns when the answer is nothing; `verify.sh` asserts both that warning and
its absence in a working shape. Do not trust a quiet session until that line says something is governed.

**Install it inside each project, and open that folder.** The installer takes any path:

```bash
.cursor/hooks/install.sh /any/path/to/a/project
```

This kit's own copy is this folder, and it is the source.

**After changing anything in this folder, re-run the installer in every project that carries a copy.**
Nothing syncs them; they are byte-identical only because that command is run. Run `--force` to update a
copy whose files differ, and `--check` on each to prove the update arrived — a copy that still reports
`differs` was not the one you upgraded.

```bash
for p in organization bot newbot diagram; do
  /scripts/projectHook/.cursor/hooks/install.sh --force /scripts/$p
done
for p in organization bot newbot diagram; do
  /scripts/projectHook/.cursor/hooks/install.sh --check /scripts/$p
done
```

**A project folder without `.cursor/hooks.json` has no guards at all.** There is no error: the session
simply runs unguarded. Before relying on a window, check that the file exists in the folder that
window was opened on.

**Open the project folder, not the folder that holds it.** A window opened on a parent folder carries no
`.cursor` of its own, so it allows every edit beneath it. The guards come from the project's own copy.

**This folder is the kit's own project.** This folder carries its own `.cursor/` like every other
project, so opening it gives the full ritual — and one consequence: `guard-hooks.py` refuses an
agent's edits to every `.py` here and to `hooks.json`, **including in this window**. That is the guard
working, not a fault. Changing a hook is the reader's decision: the agent drafts the change in `draft/`,
explains it, and runs the patch command — which Cursor puts to the reader, showing the command, and runs only
if they allow it.

`AGENTS.md`, `WORKFLOW.md` and `README.md` stay writable, so the agent can still record what it
understood, write the facts file, and explain itself.

---

## What runs, and when

| hook | event | what it does |
|---|---|---|
| `gate-understanding.py` | before a write, and before a shell command | refuses a code edit until the project's `## What I understood` is filled, **names the sections it read**, **says what it wrote into a design document**, **and** the work is approved for the plan as it now reads, and while the drawing, the flow file **or** `AGENTS.md` is still a template; **refuses the agent setting `Approved: yes` itself**, by an edit or a shell command |
| `guard-hooks.py` | before a write, and before a shell command | refuses a tool edit of the hooks' own **code**, the rules and `hooks.json`; **asks the reader** before a shell command that writes into `.cursor/` or applies a patch there, and before one that runs `sudo` or `svnadmin`; refuses a shell write to `.approval.json`, `reads.log` or `decisions.log` |
| `gate-release.py` | before a service restart | refuses unless the release is documented: phase, approval, restatement, **a recorded test and a declared log pattern at `VERIFY`/`RELEASE`**, stamp, Release entry, the project's own `Docs:` checks, and **nothing uncommitted in SVN** where `svn.conf` names a repository — then **asks the reader**, so Cursor runs the restart only if they allow it |
| `gate-release.py` | **after** a service restart ran | checks again, then records the release and the document hashes and resets the task to PLAN |
| `nudge-reply.py` | when a reply ends | nudges when a reply is long, missing TLDR, or claims a check with no command run this turn ("not something I measured" is a denial, not a claim). See *When a guard became a nag* below — including the checks this hook no longer makes |
| `remember-prompt.py` | when a prompt is sent | sets the approval flag on `approve`, clears it on a short `stop`/`not approved`, and logs each change; a real prompt also starts a new turn |
| `read-journal.py` | after any tool call | records this turn's `Read`/`Grep`/`Glob`/`Shell` calls, so the gate and the reply checker can check a claim against what actually happened |
| `first-run.py` | when a session opens | writes `WORKFLOW.md`, `ARCHITECTURE.md`, `FLOW.md` and `AGENTS.md` into the `.cursor/docs/` of a project that lacks them, each only when absent; no `ARCHITECTURE.md` when the project keeps `AGENT_MEMORY.md` |

`hookkit.py` holds what they share: finding the project for a path or a unit, reading a state file,
writing `decisions.log`, reading the payload. **Edit it, not six copies of the same logic.**

### When a guard became a nag

**The hook enforces two of the reply rules `rules.mdc` states:** TLDR first, and **under 70 lines**
(`MAX_LINES` in `nudge-reply.py`). "Reply in English" stays a rule in prose; its check was deleted in
`2026-11-25.44` after firing 4 times in every saved session. The length rule was enforced for a while
before it was *written down* — measured in a real project, six turns were spent correcting replies of
46 to 339 lines while the rule file said only "start with TLDR". A limit the agent is judged by has to be
in the rules it reads, or every reply is a guess about where the ceiling is.

**The ceiling is 70 because 45 was measured against real work.** Across 52 replies from one project, a
45-line limit refused 19% of them — and four of those refusals were 46–50 line answers that had to show a
change, its test result and a caveat. At 70, 11% are refused and every one is genuinely long: 78, 81, 83,
99, 137 and 339 lines. A limit that is too tight does not produce shorter answers; it produces a complaint
and then a rewrite the same length, which is two turns for five lines.

**The ambiguous-prompt check was deleted in `2026-11-25.44`.** It fired on 89 of a reader's 169 real
prompts — `i copied`, `done.`, `check the conversation again` — each costing a complaint and an apology. It
was narrowed to bare words and moved to the log, where it then decided nothing. "Ask when unsure" stays a
rule in prose: a guard that fires on correct work teaches the reader to skip its messages, and then it guards
nothing.

### The same mistake in the journal check, and why it was deleted

**`nudge-reply.py` also nudged for "a time window but no journal was read".** It fired when a reply held a
time phrase ("an hour ago", "just now") near a fault word ("down", "500", "failed").

It was fixed twice. First the fault list was tightened to system words, because `wrong` and `cannot` appear
in ordinary analysis. Then quoted phrases were excluded, because a reply *about* the hook quoted its own
trigger words and so fired the next nudge — a loop that could not be corrected.

**Then it was measured, and deleted.** Across **417 real replies** in two projects:

| | fires |
|---|---|
| original word list | 24 |
| tightened word list | 9 |
| of those, the agent describing its own work | **8** |
| of those, a real bug report | **1** |

The surviving eight read like `I measured two gaps just now` and `every bug yesterday was caught by you`.
The check could not tell the reader's fault from the agent's analysis, and it never once caught a real bug
report — because a reader describes a **symptom** ("it turned orange", "the keyboard slides down"), not a
clock.

**So the rule stays and the guess goes.** Principle 7 still says read the log for a reported fault; what was
deleted is the pretend-detection of when it mattered.

**The lesson, third time in one file:** a guard that reads *words* to infer *intent* will be wrong, and the
cost is a turn every time. Delete it rather than sharpen it.


## The project's facts file

A rule in `.cursor/rules/*.mdc` is Cursor's alone, and its frontmatter (`description`, `globs`,
`alwaysApply`) has to be right or the rule never loads. So the kit does not ask anyone to write one.
Project facts go in **`.cursor/docs/AGENTS.md`** — plain markdown, no frontmatter. Not at the project's
top level, where a web root would serve it; Cursor loads a top-level `AGENTS.md` by itself, so `rules.mdc`,
which is always loaded, names this one as the first read instead.

**How it gets filled in — nobody writes it by hand:**

1. Enrol the project (`WORKFLOW.md`), then run `install.sh` inside it. If `AGENTS.md` is absent it is
   copied from `AGENTS.md.template`; if present it is **never** overwritten.
   **The first session writes it too, if the installer did not.** `first-run.py` copies the same template
   when the file is absent, so a project enrolled without re-running the installer still gets one — and it
   copies `AGENTS.md.template` rather than keeping a second copy of the text, so a template edit reaches
   new projects either way. Whichever runs first wins; neither overwrites.
2. The template is five headings with `<!-- TODO: -->` bodies. `gate-understanding.py` refuses any code
   edit in that project until the markers are gone, and tells the agent exactly what to do. Documents stay
   writable, and deleting the file is allowed: a project with no facts file is honest.
3. The agent reads the project and answers the headings from evidence: what to read before changing
   anything, how a change is released, how to test without touching real data, which file owns what,
   and which mistakes have already repeated.

**`AGENTS.md` is injected by the IDE, so the gate does not ask for it to be read.** Measured: the file
reaches the model's context automatically. A session that "never opened it" quoted line 57 of it word
for word with **zero** `Read` calls, which is only possible if it was already there.

That measurement killed a rule this kit briefly carried — a check that refused an edit until the
transcript showed a `Read` of `AGENTS.md`. It would have refused correct work, because the file needs no
read. The gate therefore judges only what it can actually know: whether the file is still the template.

**The lesson recorded here:** the transcript holds user, assistant and turn markers only. It never holds
the system context, so *absence* of a `Read` in a transcript proves nothing about what the model could
see. A guard built on that absence is built on a false premise.

**The template is deliberately short.** Delete a heading you cannot answer from evidence — a guessed
heading is loaded as fact on every turn and is worse than none. Two of the five are judgement rather
than discovery (*where the truth lives*, *rules that keep repeating*): the agent drafts them, a person
corrects them.

**Why an `AGENTS.md` and not an `.mdc`:** the file above is what every tool reads, and it needs no
frontmatter to get right. Add an `.mdc` only when a rule must be limited to certain paths — its `globs`
is then doing real work — or when it applies to every session in one project without describing that
project.

## Enrolling a project

Create `WORKFLOW.md` in the project folder:

```markdown
# Workflow state

## Where we are

Phase: PLAN
Task: (none)
Approved: no
Next: (nothing planned)

## What I understood  (agent: what you think was asked, what you will change, what you assume)

- (not written yet)

## What the programmer wants

- (nothing yet)
```

The four header lines are machine-read; the placeholder is what `gate-understanding.py` refuses to
accept. **The agent fills that section in and then stops for approval** — rule 4 in `rules.mdc`.

### The restatement is four claims, and each one is checked

`gate-understanding.py` reads the `## What I understood` section and refuses a code edit until all four
are there. They are not prose requirements — each has a check behind it, and each was added because a
change went through without it:

| line | what it proves | refused when |
|---|---|---|
| `Asked:` / plain words | a restatement exists at all | the section is empty or the placeholder |
| `Reused: <path> <name>` or `New because: <why>` | the agent looked for what already does the job | neither line is present |
| `Security: <risk and handling>` or `Security: none because <why>` | the plan says what the change exposes, before the reader approves it (since `2026-11-25.58`) | the line is absent |
| `Read: ARCHITECTURE.md — <section>` | **which sections it actually used** — of `FLOW.md` too, and of `CHANGELOG.md` once the project keeps one (no TODO marker) | the file is named but nothing in it, or a kept document is not named |
| `Docs: ARCHITECTURE.md — <what changed>` | **what the change wrote into a design document** | absent, unless `Docs unchanged because: <reason>` |

**`Read:` must name a section.** Measured: `Read: ARCHITECTURE.md and FLOW.md` was accepted, so the
claim cost one line and said nothing about what either document contains. A separator and something after
it is now required — `— invariants 2, 15`, `: logging`, `- traces`.

**`Docs:` is the one this kit was missing, and it was the reader's point.** The documents exist so a
change is checked against them; nothing checked that a change *updated* them. Measured: with the
restatement filled and the work approved, a code edit was allowed while `ARCHITECTURE.md` was never
touched — so the drawing kept describing the behaviour that had just changed, and the next reader trusted
it. A document that must be read before a change has to hold the change afterwards.

`Docs unchanged because:` exists for the honest case — a rename, a local variable, a bug fixed in the
code the document describes correctly — and it is a claim the reader can reject, not a silent pass. **No
script can tell whether a sentence is still true**; this makes the agent say what it did, which is the
part a script can check.


For the deploy gate, each of these is checked **only where the project keeps it**:

- `config.yaml` with a line `release: YYYY-MM-DD-NNN` — the stamp. Without it nothing is compared with a
  stamp: the three checks below it are skipped, and no `Release:` line is recorded
- `templates/bugfix.html` with `class="bugfix-day">D Month YYYY` for the day it deploys
- `ARCHITECTURE.md` with `Last verified against the code:… release \`<same stamp>\``
- `CHANGELOG.md` with a `## <stamp>` heading, once its `<!-- TODO:` marker is deleted

**Those file names are the one thing this kit hard-codes**, because the gate has to read a stamp from
somewhere. Measured until `2026-11-25.45`: the stamp and the Release page were required, and only
`organization` keeps them — `bot` has no `config.yaml`, `newbot` and `diagram` have one with no `release:` —
so every restart of the other three was refused on files they had never chosen to keep. Approval, the
restatement, `Docs:` checks, stale documents, `Tested:` and `Log:` apply to every project.

### Recording the log line the change adds

**A change that cannot be read in the journal cannot be debugged from it.** Measured: the presence dot
changed colour and the notification did not sound — neither had a `FLOW` line, so the journal could not
say when or why, and the work was reading code instead. `routers/chat.py` emits `FLOW` for a message and
a transcode, and nothing for presence, which has five notify sites.

`VERIFY` and `RELEASE` therefore require a declared pattern beside `Tested:`:

```markdown
Log: FLOW signal people
```

A one-word pattern is refused, because it would match anything and prove nothing.

**The limit, stated before it is used.** `gate-release.py` checks *before* the restart, so it cannot read a
line the new code has not written yet. What it enforces is that the project **declared** what it
instrumented before shipping. Whether the line ever appears is only knowable afterwards, and no hook in this
kit looks.

**Nothing in the kit reads the journal.** The smoke check that fetched `.smoke` pages and grepped for the
declared pattern after each restart was removed in `2026-11-25.40`: in `organization` it ran 48 times and every
page answered 200, while the restart parser it depended on was the code most often found wrong.
`nudge-reply.py` used to guess from a time phrase in a reply; that check was deleted after it fired 24 times
on 417 real replies and caught no real bug report. Reading the log is the reader's job, and principle 7's.

### Recording the test that proves the change

**`VERIFY` and `RELEASE` are claims that the work was checked, so they now require a recorded test.**
The line goes in `WORKFLOW.md`, next to `Docs:`:

```markdown
Tested: browser_test.py -> PASS
```

The half after `->` is the point. `Tested: browser test` names an intention; `Tested: browser_test.py ->
PASS` is a claim someone can contradict. A line with no result, or an empty one, is refused.

**Why it exists, measured.** A release went out before the reported behaviour — a chime on a real page —
had been tested at all. The agent said so itself: *"The browser half, no. And the browser half is exactly
what #186 is about."* Release 176 turned out to be correct, and that was luck: nothing in the kit had
asked whether it was.

**Opt-in was tried and measured insufficient.** With the check allowing a project that has no `Tested:`
line, the exact untested release was still **allowed** — there was no line to fail. Tying it to the phase
closes that: `PLAN`, `APPROVED` and `IMPLEMENT` demand nothing, because nothing is being claimed yet.

**What it cannot do.** It proves a line was written, not that the test proves the fix. The reading stays
with the reader — which is why the result half must be something they can argue with.

### Declaring doc checks the gate will run

**No script can tell whether prose matches the code.** It can run a tool that answers a narrow part of
it, and a project usually already has one. So the project names its own checks, one command per `Docs:`
line in `WORKFLOW.md`:

```markdown
Docs: python3 route_index.py --check
Docs: python3 doclines.py --check
```

`gate-release.py` runs each one in the project folder before it allows a restart, and refuses when one
fails or cannot run. A project with no `Docs:` line is checked by none — that is what keeps this usable
where no doc tooling exists.

**Two checks worth declaring**, both measured on a project whose every gate said `allow` while its docs
had drifted:

- **`route_index.py --check`** — the endpoint table is compared with the code. Measured: the table said
  112 routes; the code had 114. The tool already existed and already knew the answer; it only ever
  *rewrote* the table, never checked it. `--check` writes nothing and reports the first differing line.
- **`doclines.py --check`** — every `| \`file\` | 123 |` row is compared with the file's real line
  count. Measured: a file map wrong in **all 15 rows** (one file claimed 1,553 lines, had 1,709).

**`check-drift.py` travels with the kit**, so a project that has written no tool of its own can declare
one line and be covered:

```markdown
Docs: python3 .cursor/hooks/check-drift.py --check .
```

It reads `ARCHITECTURE.md`, `AGENT_MEMORY.md` and `FLOW.md` and checks two claims a file on disk settles:
a file-map row's stated line count, and a `file.py:123` citation that runs past the end of the file.
Measured: it reported `db.py:99` on a 3-line file, and a row claiming 7 lines against a 3-line file — and
it passes on a project with no design document, because a project that keeps none is not asked for one.

**What it cannot do, and why that is stated rather than fixed.** It cannot tell whether a sentence is
still true. A function can change behaviour and keep its line count; a rule can be edited into a wrong
statement that no regex will catch. So this removes one class of silent drift — numbers and line numbers
that moved — and leaves the meaning to a reader. A checker that claimed otherwise would be the failure it
is meant to prevent.

The other two are separate scripts in the project, not in this kit: the kit only knows how to run what it
is told.

## How a project is found

**No project name exists in the code.** Every project below is a shape, not an entry in a list: the kit
works this out from the path or the unit it is handed. Measured with invented names — `alpha`,
`alpha-worker`, `beta`, `gamma` — because a name that happens to appear in an example proves nothing.

**A subfolder of a project is still that project.** Measured: a path in a real project's
`tests/` resolved to the folder `tests`, which carries no `WORKFLOW.md`, so every gate answered
`allow` — code could be written in any subfolder and the approval rule never saw it. The first
folder is taken as the project only when the root is a *workspace* of projects.

- **An edit belongs to the folder its path sits in.** `<root>/<name>/…/x.py` belongs to
  `<root>/<name>`, at any depth, whatever `<name>` is. A file directly in `<root>` belongs to `<root>`
  only when `<root>` itself carries a `WORKFLOW.md` — which is what makes an install *into* a single
  project work.
- **A restart belongs to the governed project one of its words names.** Each word of a command that says
  restart, start or reload is tried as a unit: `<name>_<suffix>`, `<name>-<suffix>` and `<name>.service`
  all resolve to `<name>`. **The literal folder name is tried first**, so a project genuinely called
  `alpha-worker` wins over a sibling called `alpha`.
- **The longest matching folder wins**, so a folder `alpha-worker` resolves to `alpha-worker` and never
  to a shorter folder `alpha` that also prefixes it.
- **No governed project named** — the restart is put to the reader, and in a workspace that governs nothing
  it is allowed. It is never refused for another project's paperwork: measured, from inside one project,
  restarting a *different* project's unit was once denied because this project's phase was PLAN.

## Why each one is worth having

- **The understanding gate** turns "I think you meant X" into something the reader can see *before*
  code exists. No script can judge understanding; this guarantees the interpretation was written down
  where it can be corrected cheaply.

  **It also enforces approval at the edit, not only at the deploy.** Measured in a real project: a
  correct restatement was written, then **19 code writes** went in — 3 into a router, 15 into a page
  script, 1 more — while the state file said `Phase: PLAN`, `Approved: no`. The approval arrived
  afterwards. Nothing noticed, because only `gate-release.py` read that line and it guards restarts.
  A rule enforced at one of the two places it applies is half a rule.

  **What stays writable while unapproved**, or the gate jails the person who must act: the project's
  own `WORKFLOW.md`, the hooks folder, and documents (`.md`, and anything under `templates/` — the
  release page lives there). A notebook (`.ipynb`) is **code**, and measured allowed until it was
  added to the list. Only the project's *own* state file is exempt: matching the bare name meant a
  second file called `WORKFLOW.md` anywhere in the project was never judged.

  **It also refuses the agent approving its own work.** Checking that the flag is set is not enough —
  the rule is about *who* sets it. Measured: a session asked to *discuss* a ticket wrote
  `Phase: APPROVED, Approved: yes` itself, then edited six code files; the gate saw the flag and let
  every edit through. A `preToolUse` payload carries the text being written, so the question is
  answerable: a write to the state file that turns `Approved: no` into `Approved: yes` is **refused**.
  **The reader gives the word in the chat and the agent sets the line** — `approve`, `approved` or `I approve`
  counts, the word is spent once, and `not approved` cancels it. The reader never edits the file. Rewriting
  `yes` over `yes`, rewording the restatement, moving back to PLAN and revoking approval all stay allowed.
  **A reworded restatement needs a new word before the next code edit** (since `2026-11-25.52`): spending the
  word keeps a fingerprint of the plan, without its `Read:`/`Docs:`/`Tested:`/`Log:` lines, and code is refused
  once the plan no longer matches. A cancel word counts only in a message of at most 300 characters — Cursor's
  long system lists arrive as user records and say "do NOT" — and every change is an `approval` log line.

  **The order of those two checks is a trap if it is wrong.** With the state file simply made
  non-exempt, a `Write` carrying a real restatement was denied — the file on disk had none yet, so the
  gate could never be satisfied, which is the failure this kit exists to remove. The guard runs first,
  and the state file is exempt immediately after it.
- **The hooks guard** closes the obvious hole: an agent can otherwise edit the rules that govern it.
- **The release gate** came from a real failure — twenty-two deploys with documentation written late or
  never. Asking the reader came from another: one `approved` covered the edit and the restart, and a plain
  `proceed` shipped release 185.
- **The reply nudge** catches what a reader should not have to say twice: too long, missing the summary,
  or a check claimed that never ran.

## House rules these enforce

`rules.mdc` is the prose. Several of its principles are enforced mechanically:

| principle | enforced by |
|---|---|
| 4 — ask, then act | the phase/approval check in `gate-release.py`, the restatement in both gates, and Cursor's prompt before every restart |
| 3 — evidence, not theory | the `Tested: <command> -> <result>` line at `VERIFY`/`RELEASE` — a claim the reader can contradict, not a measurement |
| 6 — document in the same change | the stamp and Release-page checks |
| 7 — instrument, then debug from the log | **not enforced** — no script can tell whether a log line is useful. It is the principle this kit depends on most: every check here works by reading a record, so a program that writes none cannot be debugged at all |
| 8 — search before you write | the restatement must carry `Reused:` or `New because:` before any code is written |
| 9 — follow the existing design | **not enforced** — only a reader can tell whether new code follows the pattern |

**Rules 7, 8 and 9 are the ones that keep AI-written code from drifting.** They are the hardest to
enforce and the most valuable: an agent that writes a plausible second design beside the real one
produces code that compiles, passes its own check and is wrong for the project.

The rest — root cause, smallest change, human-maintainable code — no script can check. They stay
prose, and they are the ones that need a reviewer.

## Three rules about the hooks themselves

**A guard fails closed; a convenience fails open.** `gate-release.py`, `guard-hooks.py` **and
`gate-understanding.py`** are `failClosed: true`: a crash must not open the door. The rest — `first-run.py`,
`remember-prompt.py`, `read-journal.py`, `nudge-reply.py`, and `gate-release.py`'s run after a restart — are
`false`, because their failure costs a reminder or a missing note, not an unchecked write.

**Why `gate-understanding.py` was `false`, and why that was wrong.** Measured: a `tool_input.path`
containing a null byte made `Path(target).resolve()` raise. The hook printed a traceback and no decision,
Cursor applied `failClosed: false`, and an unapproved code edit went through — the guard's own crash was
the way past it. The crash is fixed (such a path is now refused rather than resolved), *and* the posture is
now `true`, so a future crash of any kind refuses instead of allowing. **A guard is the one place this kit
answers "refuse" when it cannot tell.**

**`hooks.json` needs a human to change it.** The hooks guard refuses the agent's own edits to it — and
to every `.py` in this folder — which is the point. Adding or changing a hook is a person's job. The
guard says so when it refuses, and it still allows `README.md`, because a note cannot enforce anything.
`reads.log` and `decisions.log` are refused: they are the evidence the gates and the reader rely on.

**The guard reads shell commands too, and that is not a complete answer.** It was measured open without
it: `Write` to a hook was refused while a shell redirection into the same file was allowed, because a
`Shell` call is not a `preToolUse` tool. It now **asks the reader** about an ordinary write — a redirection,
`cp`, `mv`, `rm`, `install`, `tee`, `sed -i` naming a `.cursor` **destination** — and about a `patch` or
`git apply` that mentions `.cursor`; until `2026-11-25.46` it refused them, and the reader had to paste every
release by hand. **It cannot see inside a patch file,** so a patch run from a folder the command never names
still gets through, and a path built from a variable defeats it. Measured, all allowed. Closing that needs file permissions — `chattr +i` on this folder —
not a better regex. The regex catches the careless case, which is the one that happens.

**A command that merely mentions `.cursor` was refused, and that cost real work.** Measured while
writing this change: backing a hook up with `cp .cursor/hooks/x.py /tmp/backup/` was refused, and so
was `cp -r .cursor/hooks /tmp/backup`, and a `cp` on one line paired with a `.cursor` path mentioned
two lines later. The first version matched the two things anywhere in the command; it now reads the
**destination** — `cp`/`mv`/`install` are judged by their last argument, `rm`/`sed -i`/`chmod` by their
own — and never lets a match span a newline. 42 probe cases, measured: 0 wrong, including a backup
allowed and a copy-in refused.

**Why that mattered more than the hole.** A guard that refuses a backup of the guardrails teaches the
next reader to stop taking backups, and then the real change has no copy to fall back on. Being wrong
in the refusing direction is not safe — it is how a guard gets switched off.

**The reply nudge has `loop_limit: 2`.** It returns a `followup_message`, which makes Cursor submit
another turn. Without a limit a reply that keeps failing would loop; two corrections is enough, and
the third attempt is a person's to make.

**The restart parser was replaced by words and a question.** It read shell, and shell kept winning:
`systemctl restart --now <unit>` captured `--now` as the unit and answered **`allow` to a deploy of a project
at `Phase: PLAN`**; then `bash -c`, `bash -lc`, `eval`, `systemd-run --scope`, `xargs` and `service <unit>
restart` each reached a restart past it, one fix per incident, about 150 lines in all. Since `2026-11-25.40`
a restart is any command in the line that says restart, start or reload; each of its words is tried as a
project name; a governed project's paperwork is checked, and every restart that passes is put to the reader.

**The cost, stated:** a command that only *mentions* restarting a governed project — an `echo`, a `grep` — is
judged like one, and refused at PLAN. The refusal says so and points at the Grep and Write tools, which no
shell gate sees. `verify.sh` asserts both directions.

**A unit with two separators was resolved to the wrong project.** Also found by audit. The old loop
split a unit name on `_ - .` and rejoined the parts with `_`, so `alpha-worker_x` looked for a folder
`alpha_worker`, found none, and fell through to `alpha`. Measured with folders `alpha/` and
`alpha-worker/`: the unit was judged against `alpha`.

Two wrong fixes came before the right one, and both are worth recording because they looked correct:

- Removing separators from both names fixed `alpha-worker_x` and broke `alpha_worker`, which then
  matched the folder `alpha-worker`. `alpha_worker` means "instance `worker` of `alpha`" — the same
  convention as `bot_mia` belonging to `bot` — and that convention is older than this bug.
- Trying every `-`/`_` joining of the parts worked but is `2^(n-1)` candidates per unit, and invents
  names that do not exist on disk.

**The rule now: cut the original string at the separators it already has, longest prefix first.** The
separators compared are the separators written, and the longest existing folder wins.

**A project that is its own workspace claimed no unit at all.** A folder `my-app` with a unit
`my_app.service` matched nothing, so its deploys were allowed — the same class of failure as a gate
that governs nothing. The root now claims a unit when the two names agree with separators and case
removed. `beta` is still refused for a project called `alpha`, which is the neighbour bug this
replaced.

## Limits, stated plainly

- The understanding gate proves a restatement was **written**, not that it was right.
- **A `Docs:` check proves one narrow fact, not that the document is true.** It cannot see whether a
  sentence describes the code. The prose still needs a reviewer — this only removes the excuse that
  nobody could tell the numbers had moved.
- **`check-drift.py` closes that gap as far as a script can.** It proves two claims a file on disk can
  settle: a file-map row's stated line count, and a `file.py:123` citation that runs past the end of the
  file. **It cannot see meaning** — a function can change behaviour and keep its length, and a rule can be
  rewritten wrong in prose no tool will catch. Measured on `organization`: 130 citations, and one that
  pointed at `base.html` when the file is `templates/base.html`. That one is a name the checker cannot
  resolve, and it is named here rather than papered over.
- **Nothing here guards the database.** Writing to a live `data/*.db` is still the agent's discipline.
- `decisions.log` is capped at 2,000 lines; older history is lost on purpose.
**An approval written through a variable is now refused too.** `W=yes; sed -i "s/Approved: no/Approved:
$W/"` carried no `yes` anywhere, so the value check missed it. Naming the `Approved:` field **while
assigning a variable** is the shape of a written approval, and no inspection does both — `grep Approved`
and a revoke (`s/yes/no/`) stay allowed, as does `PYTHONPATH=. pytest`. Measured: `export A=yes; sed …`
needed the assignment pattern widened.

**What still cannot be decided from text:** a value assembled across several steps — `V=$(printf yes); sed
… $V` is refused, but a name built by three separate commands is not. The guard reads the command, not the
shell. Only file permissions stop a determined writer.

**And nothing here can judge design, truth or intent.** The restatement can be honest and wrong; the
`Reused:` file can be real and the wrong choice; a test can pass and prove nothing; an approval can be typed
by an agent in an editor. Each of those is the reader's to catch, and the kit exists to make catching them
cheap — not to replace it.

- A hook cannot see what the reader *meant*. Every one of these is a check on the work, not on the
  understanding behind it.

## When something goes wrong

**The kit's own record is one file in this folder, `decisions.log`.** Read it before reading code. Each line is
tab-separated — time, hook, decision, the sentence that was shown:

| decision | written when |
|---|---|
| `deny` | a gate refused an edit, a shell command or a restart |
| `ask` | a restart, or a shell write into `.cursor/`, was put to the reader |
| `released` / `not recorded` | a restart ran, and the release was recorded — or its checks no longer passed |
| `nudge` / `no reply found` | the reply check spoke, or could not find the reply |
| `first run` | a session wrote a project's missing documents |

What a tool was handed or returned is never written: payloads carry whole files.

**A hook that is doing nothing is the failure nobody notices.** Three things to check, in order:

1. **Is it in `hooks.json`?** A script in this folder does nothing until it is registered.
2. **Did the agent restart?** Cursor loads hooks at session start.
3. **Is the project enrolled?** No `WORKFLOW.md`, no rules — by design.

**Run `verify.sh`.** It builds a workspace, installs the kit and asserts every behaviour it knows; the
last line is the count. It grows with each change, so no number is quoted here — a count in a document is
wrong the next time a check is added. If it passes, the kit is sound and the problem is in the
workspace's configuration, not in the hooks.

**The app's own log is a different place.** These hooks guard the *work*; the running program's
troubleshooting belongs to the project — its own `journalctl -u <its-unit>`, described in its own
`AGENTS.md`.
