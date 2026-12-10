# Guardrails for this project

Seven hooks, two tools and a rule file — and one adapter that runs the same hooks for Qwen Code. A rule
written in a document is read once and fades; a hook runs on the action itself.

- **Install and update:** `.cursor/docs/install-mustdo.txt` — copy and paste, step by step.
- **Why each check exists, and what went wrong before it:** projectHook's own `ARCHITECTURE.md` and
  `CHANGELOG.md` — this file says only what a project needs to work with the kit.

**Opt-in per project.** A project is governed when it carries `.cursor/docs/WORKFLOW.md`. The first new Agent
chat in the project writes it, with `ARCHITECTURE.md`, `FLOW.md`, `AGENTS.md` and `CHANGELOG.md` as templates;
nobody creates them by hand. Every project document lives in `.cursor/docs/`, never at the top level, because a
project folder that is also a website serves its top level as downloads.

**One Cursor window per project.** Open the project folder itself, not the folder above it — a window on a
parent folder carries no `.cursor/` of its own and guards nothing.


## What runs, and when

| hook | event | what it does |
|---|---|---|
| `gate-understanding.py` | before a write, and before a shell command | refuses a code edit until the plan in `## What I understood` is complete (table below), approved for the plan as it now reads and in this chat, and the design documents exist, are no longer templates, and the drawing has a complete `## Contents` (until then it names `Generate Architecture`, and the documents and `.cursor/svn.conf` may be written with no plan); refuses a code edit in another project's folder (open that project's own window); judges a shell command that writes a code file (`write_text`, `sed -i`, `> file`, `cp` onto it) by the same chain; refuses the agent setting `Approved: yes` before the reader typed `approve` |
| `guard-hooks.py` | before a write, and before a shell command | refuses a tool edit of the hooks' code, the rules, `hooks.json` and `.qwen/settings.json`; **asks the reader** before a shell command that writes into `.cursor/` or `.qwen/`, applies a patch there, or runs `sudo`/`svnadmin`; refuses a write to `.approval.json`, `reads.log`, `decisions.log` or `.last-reply.json`; a refused hook edit points to the bug-report page, because a local fix is overwritten by the next install |
| `gate-release.py` | before a service restart (a unit named for the project, or whose file or folders sit in it), or before `svn.py commit` of code in a project no service runs | refuses unless the release is documented — phase, approval, plan, `Tested:` and `Log:` at `VERIFY`/`RELEASE`, every `Edge:` case named in a `Tested:` line, every `Traces:` id present in `FLOW.md` and every changed code file named in one of those traces' `Involved:` lines (any trace when the plan names none), the project's `Docs:` checks, the stamp files it keeps, and nothing uncommitted in SVN (not asked of the commit itself); before a restart, also every file changed since the last deploy readable by the account the unit runs as — then **asks the reader** |
| `gate-release.py` | after that restart or commit ran | after a restart, asks systemd whether the unit is still running 5 seconds later — if not, records nothing and tells the agent; otherwise records the release (and the SVN revision) and resets the task to PLAN |
| `remember-prompt.py` | when a prompt is sent | `approve` / `approved` / `I approve` sets the approval for this chat only and keeps the turn's record of reads and searches; any other message starts a new turn; a short `stop`, `cancel` or `not approved` clears it |
| `read-journal.py` | after any tool call | records this turn's `Read`/`Grep`/`Glob`/`Shell` calls, and each `Grep` pattern as a `Search` line, so a claim (`Read:`, `Searched:`, a check) can be checked against what happened; after a `Shell` call, journals each code file it changed in an unapproved project as `ShellWrote`; hands the agent, once, the reply checker's note about its previous reply |
| `nudge-reply.py` | when a reply is written (saves its text) and when the turn ends | judges the reply text Cursor hands over, not the transcript copy that also holds the reasoning; leaves the agent a private note for its next reply (the reader sees nothing) when it is over 70 lines, over 180 words outside code blocks (the aim is 150, by the reply shape in `rules.mdc`; a plan asking for `approve` exempt), has no TLDR, has no line starting with `Example` right after TLDR (short hi exempt), names code on its `Risk:` line, runs over 15 lines or names code after the reader said they do not understand, does not open with the `⚠ SETUP NOT FINISHED:` lines while an install-mustdo step is undone, is mostly Chinese (20% of the letters outside code), claims a test result with no command run this turn (or "I checked" with no command, search or read; or "I read …" naming a document this turn did not open), answers a history/wiring ask without opening CHANGELOG.md / FLOW.md, answers `update projecthook` without running `install.sh --force`, answers `Update Architecture` without running `check-drift.py`, does not name a `ShellWrote` file, offers lettered choices with no `My pick:`, or offers lettered choices where an option does not say what happens (when→what, or a short name plus one plain sentence) |
| `first-run.py` | when a new chat starts, and when the reader sends a message | writes the missing documents into `.cursor/docs/` and tells the agent to fill them from the code; names any kit file in `.kit-manifest` that is gone (a `git checkout` can delete one) with the command that restores it; every session, gives the setup-warning lines while an install-mustdo step is undone |

| tool | what it does |
|---|---|
| `svn.py` | `check`, `checkout`, `status`, `commit`, `log`, `diff`, `revert` for this project, from `.cursor/svn.conf`; `commit` refuses data and secret files by name and secret-shaped added lines (key, token, password); with no `svn` installed it names the install command for the machine (`brew`, `apt` or `dnf`) |
| `check-drift.py` | checks a design document's file-map line counts and `file.py:123` citations against the files, and that the drawing's `## Contents` lists every `##` and `###` heading; run without `--check`, it also lists every code file, `README.md` and project note the documents never mention, one line per folder (a dated folder like `20261128/` under a named one is not listed) — the list `Update Architecture` works through, which never fails `--check` |

`qwen-adapter.py` is the one hook Qwen Code runs (from `.qwen/settings.json`, written by the install): each Qwen
event becomes the Cursor event above, and the same hooks judge it — a refusal reaches Qwen with the same words.
It passes Qwen's `permission_mode` through, so the release gate can refuse to ask a question Qwen's `auto` mode
would answer itself. Open `qwen` in the project once and approve its hooks; until then Qwen runs none.

`hookkit.py` is what the hooks share. Change it, not seven copies.


## How a change goes

1. The reader asks for something in the chat.
2. The agent writes the plan into `## What I understood` in `WORKFLOW.md` and shows it.
3. The reader types `approve`. The agent then sets `Approved: yes` itself — the reader never edits the file.
4. The agent changes the code. **A changed plan needs a new `approve`**; code edits are refused until then.
5. Before a restart: `Tested:` and `Log:` are written, the documents updated, and `svn.py commit` run.
   Cursor asks the reader before the restart runs.


## The plan, and what refuses it

| line | what it proves | refused when |
|---|---|---|
| `Asked:` | the request, in plain words | the section is empty or the placeholder |
| `Limits:` each thing the reader required or ruled out, their words | every option and plan is checked against what the reader already said | never refused — a reply with choices or asking for `approve` gets a private note while it is missing, or while `WORKFLOW.md` was not opened that turn |
| `Reused: <file> <function>` or `New because: <why>` | the agent looked for what already does the job | neither is present |
| `Security: <risk and handling>` or `Security: none because <why>` | the reader sees what the change exposes before approving | absent |
| `Cause: <why> — shown by <log line or command>` or `Cause: none because <not a fault>` | a fix names its cause and what showed it; a release of a fix waits for a `Tested:` line with `before:` and `after:` | absent, or a cause with no `shown by` (code edit); a cause and no `Tested:` line of this task with both `before:` and `after:` (restart, `svn.py commit`) |
| `Edge:` `` `<case>` `` → `<what must happen>`, one per case, or `Edge: none because <why>` | the reader sees the risky cases before approving; a restart waits until each case is in a `Tested:` line | absent (code edit); a case in no `Tested:` line, or a line with no backticked case (restart) |
| `Traces:` the FLOW.md trace numbers (`1, 16b`), or `Traces: none because <why>` | the release checks the file lists of the features this change touches, not any feature's | absent or the placeholder (code edit); an id not in FLOW.md, or a changed code file in none of the named traces' `Involved:` lines (restart) |
| `Read: ARCHITECTURE.md — <section>; FLOW.md — <trace>` | which sections were used — and `CHANGELOG.md` once it is filled; the section after a dash, a colon or in brackets | a kept document is not named, or named with no section, or not opened this turn; writing any plan line (`Reused:` … `Traces:`) while a kept document is unopened this turn (plan write) |
| `Searched:` `<term>` → `<where found>`, or → `nothing else` | the agent searched for the words it changes, so every copy is found (rule 8) | absent, no backticked term, or no `Grep`/`rg`/`grep` this turn looked for the term; a pattern's backslash escapes are ignored, and a `Grep` whose path is the named file counts |
| `Docs: <file> — <what changed>` or `Docs unchanged because: <why>` | the change was written into the documents | neither is present |

At `VERIFY` and `RELEASE`, before a restart:

```markdown
Tested: python3 browser_test.py -> PASS
Log: FLOW signal people
Docs: python3 .cursor/hooks/check-drift.py --check .
```

- `Tested:` needs a result after `->` — something the reader can contradict.
- `Log:` names the log pattern the change writes; one word is refused, because it matches anything.
- Each `Docs:` line in the header is a command `gate-release.py` runs in the project folder; a failing one
  refuses the restart. The install adds the `check-drift.py` line.

**Stamp files, checked only where the project keeps them:** `config.yaml` with `release: YYYY-MM-DD-NNN`;
`templates/bugfix.html` with the day; `ARCHITECTURE.md` with `Last verified against the code: … release
\`<stamp>\``; `CHANGELOG.md` with a `## <stamp>` heading once filled.


## The facts file

`.cursor/docs/AGENTS.md` holds the project's facts: where the truth lives, how a change ships, how to test
without real data, which file owns what, what keeps going wrong. It starts as a template; code edits are
refused until its `<!-- TODO: -->` markers are gone. Delete a heading that cannot be answered from evidence — a
guessed rule is loaded as fact on every turn.


## Rules about the hooks themselves

- **A guard fails closed; a convenience fails open.** The three gates are `failClosed: true` — a crash refuses.
  The others are `false`: their failure costs a reminder, not an unchecked write.
- **Changing a hook is the reader's decision.** The agent drafts it in `draft/` and applies it with `patch`;
  Cursor asks the reader first.
- **A hook's Python takes effect on its next call.** A change to `hooks.json` needs a window reload.


## Limits, stated plainly

- A plan line proves it was **written**, not that it is true. `Security: none because …` can be wrong.
- `Read:` proves a file was opened this turn, not understood.
- `Tested:` proves a line was written, not that the test proves the fix.
- `check-drift.py` checks numbers, not meaning.
- Nothing here guards the database, or judges design. Those stay with the reader.
- The shell guard reads commands, not the shell: a path built from variables, or the inside of a patch file,
  gets past it. Only file permissions stop a determined writer.


## When something goes wrong

**Read `.cursor/hooks/decisions.log` first.** One tab-separated line per decision — time, hook, decision, the
message shown. What a tool was handed is never written.

| decision | written when |
|---|---|
| `deny` | a gate refused an edit, a command or a restart |
| `ask` | a restart or a write into `.cursor/` was put to the reader |
| `released` / `not recorded` | a restart ran and was recorded — or its checks no longer passed |
| `nudge` | the reply check left the agent a note for its next reply |
| `first run` | a new chat or message wrote the missing documents |
| `reply source` | the reply Cursor handed over and the transcript copy differ in length (both word counts) |
| `approval` | the reader's `approve` was set, spent or cleared |
| `commit refused` | `svn.py commit` found a secret-shaped line (file:line only) |
| `failed` | the release gate could not write its record of document hashes |

**No log at all?** Check, in order:

1. `.cursor/hooks.json` exists in the folder this window opened.
2. A message was sent after the install — `first-run.py` runs on a new chat and on each message, so a window
   open during the install wakes up on the next message.
3. `.cursor/docs/WORKFLOW.md` exists — without it the project is not governed.

**Still unsure the kit works?** Run `.cursor/hooks/verify.sh`. It installs into a throwaway folder under
`/tmp`, tests every behaviour, and touches nothing here. If it passes, the problem is in this workspace.

**The program's own log is elsewhere** — `journalctl -u <its unit>`, as the project's `AGENTS.md` says.
