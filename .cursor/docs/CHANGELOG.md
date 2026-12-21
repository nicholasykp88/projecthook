# Changelog

One entry per release, newest first. Written for the person who installs this, not for the person who wrote
it: what changed, and why it matters. A version with no entry here is a version nobody can explain later.

## 2026-11-25.173

**A part the plan calls new must be in every document the plan says it updated.**

- The reader: "check the flow and architecture are update and refered and no flaws", then "why it was wrong. not
  just fix your work, you need to know the root cause." The check found four wrong lines in this kit's own documents.
- **The root cause, measured.** Facts written with no command behind them, and a kit whose own release nothing
  reads. `decisions.log` holds no line on 2026-12-21 (the last on 2026-12-20 23:41:32, the next 2026-12-22 01:00:20):
  the `.172` turn paused over a day, and its date, worked out by hand, came out one day short. `.172`'s "seven new
  checks" was `.171`'s sentence with new totals (683 − 678 is five). Three times in `.172`'s entry are in no log.
  And `.172`'s plan called `this_task_text()` new and said FLOW.md was updated; FLOW.md never held it. Nothing
  caught them: `svn.pending_code()` never counts the kit's `.cursor/` files as code, so this folder's commits are
  never judged as a release (AGENTS.md: "no gate checks it: the steps above are checked by you");
  `stale_documents()` passes a document when any byte of it changed; `check-drift.py` reads cited names and
  file-map counts.
- `gate-release.py` `new_names_missing()`: the first backticked words after each `New because:` in this task's
  `## What I understood` must be held by each design document and CHANGELOG.md that a `Docs:` line there names;
  otherwise `release_problems()` refuses, naming each. The label is read anywhere in a line, because organization
  writes `Reused: … New because: …` on one line. The reader picked this over checking the kit's own release like a
  project's (which would have caught none of the four), and over no new check.
- The hint, in every copy: `rules.mdc` principle 4, `first-run.py`'s plan template and the two hints in
  `gate-understanding.py`'s refusals ask `New because:` to name the new part first, in backticks. Organization's
  three `New because:` lines were prose, so without it nothing there would be checked.
- `.172` corrected: "seven new checks" → "five"; the three times no log holds are removed (19:08, 19:22,
  22:52–23:20).
- Two traps in ARCHITECTURE.md: a long pause moves the date; a copied sentence keeps its old count.
- Suite: seven new checks — six probe cases and the kit's own plan (section 30). On `.172`'s gate: 687 passed, 3
  failed (the missing name, the one-line label, the kit's own plan). Here: 690 passed, 0 failed.
- Caught before release by the own-plan check: the first draft read the label where this plan quotes it in backticks
  (`New because:`) and named the words after it as new parts. A label inside backticks is now skipped, with a check.
- Simulation: `.172`'s plan with its documents as shipped → refused, `this_task_text` — FLOW.md; organization's
  current plan → nothing refused (its `New because:` lines are prose); this folder's plan before this entry →
  `new_names_missing` — CHANGELOG.md, after → nothing missing.
- Not covered: a date or a count written into a sentence — no script judges it; the traps say to copy it from a
  command.

## 2026-11-25.172

**A release whose fix nobody has seen pass says so in the reader's question.**

- The reader: "you are a general code builder. you should able to prevent this happend". Organization's
  release 317 shipped the iPhone share "fix" — a wrong one — on `Tested: … after: openHostApp … — NOT yet passed`,
  and the restart question said "Its paperwork is complete". `unproven_fix()` only looked for the words `before:`
  and `after:`; 316 and 318 shipped the same way.
- `gate-release.py` `unproven_cases()`: each this-task `Tested:` line whose `after:` holds no `PASS` word, or only
  `PASS as code` (a code read is not a run). The restart and the no-service commit question now open with "Not proven
  yet — allowing ships untested what nobody has seen pass: `<case>` — after: <its words>", say "paperwork is in
  place", and the `released` log line ends `; unproven: …`. The reader picked this over a refusal ("ask me,
  and say clearly it is not proven yet"): a phone fix this server cannot run still ships, by their click.
- `this_task_text()`: `unproven_fix()` and `unproven_cases()` leave out `## Parked plans` as well as `### Last
  release` — organization's parked release-306 lines were named in plan 319's question, and one of their passes
  made it look proven.
- Caught by simulating organization's real lines before release: a "PASS right after `after:`" rule refused
  release 318, whose browser tests passed as `after: … (PASS)` — `PASS` now counts anywhere after `after:`; and a
  "keep only `## What I understood`" cut broke four suite checks — narrowed to `## Parked plans`.
- Suite: five new checks. On `.171`'s gate: 679 passed, 4 failed. Here: 683 passed, 0 failed.
- Not covered: Qwen's private memory notes ("FIX SHIPPED", "CONFIRMED cause") — the kit does not read them.
- Host note: Cursor's preToolUse hook failed with `spawn E2BIG` on every edit of `verify.sh` (386 KB) and of this
  file; those edits were written by a shell script under the same plan gate, by the reader's pick.

## 2026-11-25.171

**Qwen's own scratch — its temp folder in the project, its memory folder — is no longer asked as "cannot be undone".**

- The reader, 18:28: "fix it. and simulate again". At 18:04:58, 18:09:18 and 18:11:04 organization's Qwen was asked
  for a `find` in its memory folder, an edit of `.qwen/tmp/kept-harness2.html`, and `rm -f …/.qwen/tmp/… && rm -rf
  …/.playwright-mcp`. `.169` fixed only `QWEN_GUARDED`; organization's `svn:ignore` lists `.qwen`, so
  `not_undoable()`'s ignored-name match and the tool path's caught every path through `.qwen`.
- `guard-hooks.py` `in_scratch()`: a word (resolved from the command's folder) or an edit path under `SCRATCH` or
  the project's `.qwen/tmp` is not asked. Inside the project only `.qwen/tmp` counts — the first draft let every
  path through in the suite's project under `/tmp` (9 failures), so that line is the suite's catch. A `..` out,
  another file under `.qwen`, the settings file, `data` and `config.yaml` are still asked.
- Simulation: every guard `ask` in organization's decisions.log from 18:00 replayed on `.170` and here. Qwen's
  scratch went from `ask` to `allow` (find, temp edit, temp delete); `config.yaml` edits and the `chown` naming
  `.cursor/docs` stay `ask`. The suite's Qwen and Cursor sessions: 33 steps each, as expected.
- Replaying on organization's installed guard wrote 35 `ask` lines into its decisions.log (18:18:03–04,
  18:48:00–12) — not the reader's; leave them out of any count. Replays now run a copy.
- Suite: seven new checks. On `.170`'s guard: 674 passed, 4 failed. Here: 678 passed, 0 failed.

## 2026-11-25.170

**A user's upload is no longer demanded in a trace; an owner change is no longer asked as "cannot be undone".**

- The reader, 17:32: "fix it", after the 17:11 check of organization's Qwen. At 17:03:38 organization's release 316
  was refused because `data/uploads/2026/12/f2552b….html` and five daily backups of it "changed since the last
  deploy but is not in the `Involved:` line of trace 23"; the agent wrote all six into FLOW.md. `data` is in
  organization's `svn:ignore`: it is the app's data, not its code. `hookkit.code_changed_since` walks every `.html`.
- `gate-release.py` `code_changed_since_deploy()`: a path whose top-level name is in `svn.ignored_names()` is left
  out. It feeds the stale-document check, the trace-list check and the no-service commit check; `read-journal.py`
  and the unreadable-file check (which must still see `config.yaml`) are unchanged. Live, from release 315's time:
  15 files before, 9 after — the 6 uploads gone.
- At 17:05:19 the release gate refused the restart, "`IMG_8143.PNG` is root:root 600 … (`chown`), then restart", and
  `guard-hooks.py` then asked twice for that `chown`, as "cannot be undone from SVN". `not_undoable()` now judges a
  `chown`/`chgrp` part by outside paths only. `chown … /etc/passwd`, a `chown` on `.cursor/`, and a delete in the
  same command are still asked. Live: organization's 17:05 command → `allow`; `chown organization /etc/passwd` → `ask`.
- Suite: five new checks. On `.169`'s hooks: 669 passed, 2 failed (the upload demanded, the `chown` asked). Here:
  671 passed, 0 failed.
- Not done here: organization's FLOW.md trace 23 still lists the six uploads — remove them in that window.

## 2026-11-25.169

**Qwen deleting its own temp folder is no longer put to the reader; its settings still are.**

- The reader, 01:35, about organization's Qwen: "rm -rf .playwright-mcp .qwen/tmp … Allow it? how?", then "B".
  The guard's shell pattern ended `\.(?:cursor|qwen)\b`, so any path under `.qwen/` was asked as if it were
  `.qwen/settings.json` — the one file there that lists the hooks.
- `guard-hooks.py` `QWEN_GUARDED`: `.qwen` counts unless it is followed by `/<plain name>` other than
  `settings.json` with no `..` after it. `SHELL_WRITE_ANYWHERE` and `writes_into_hooks()`'s copy check both use
  it. `.qwen`, `.qwen/`, `.qwen/*`, `.qwen/s*`, `.qwen/tmp/../settings.json` and the settings file are still
  asked; `.cursor` is unchanged.
- Suite: seven new checks in section 2. On `.168`'s hooks: 664 passed, 2 failed (the temp-folder delete and copy
  asked). Here: 666 passed, 0 failed.
- Rollback point: `.168` = projectHook SVN r194, GitHub `v2026-11-25.168`.

## 2026-11-25.168

**The reload line is said once, and only to a chat that was open during the update.**

- The reader: "keep seeing this reload the window … even in new agent", then "A". Measured over every Cursor and
  Qwen chat on 2026-12-14: airouter's chat ended 13 of 231 replies with the line and bot's 3 of 19, with no kit
  note in those turns — the agent copied it from its own earlier reply. Organization's Qwen session started at
  23:51, four minutes after `.167` was installed, and its first message was told to restart Qwen.
- Two causes. `claim_reload_alarm()` gave the marker to the next typed message of any chat and never asked when
  that chat started. And nothing said the line is said once: `rules.mdc` named when to add it, not when to stop.
- `first-run.py`: on `sessionStart` the chat's id is added under the marker's note; that chat's message leaves the
  marker for an open chat and writes a `reload alarm` line. `nudge-reply.py` `kit_note_gaps()`: a reply holding
  "Reload Window" with no `KitNote` and no `install.sh` run this turn is sent back. `rules.mdc`: the update and
  release blocks say the line is for that reply only.
- Suite: "the reload line is said once, to an open chat". On `.167`'s hooks: 657 passed, 2 failed. Here: 659
  passed, 0 failed.
- Not covered, by the reader's choice A: a new Cursor chat in a window not reloaded is not told; `.113` measured one
  missing a newly added rule file.
- Rollback point: `.167` = projectHook SVN r192, GitHub `v2026-11-25.167`.

## 2026-11-25.167

**Every commit that carries code needs the release paperwork, service or not; and a phone app's code is code.**

- The reader: "checkqwen", then "A. also check for me see ai did update architecture and flow with user
  instruction". Measured in organization on 2026-12-13: FLOW trace 14 holds the reader's words for 303–306, but the
  four phone-app asks (alert chime r264, blank screen r263, iOS 27 crash r265, `.xcode.env.local` r262) are in no
  trace, no `Reader said` line and no CHANGELOG entry; only organization's WORKFLOW.md held them, and it is wiped
  each release.
- Two causes. `gate-release.py` checked a commit's paperwork only where no service runs the project; organization
  has one, and the app never needs its restart, so its code shipped by commit alone. And `.m`/`.mm`/`.swift`/`.kt`/
  `.java` were not code to the kit, so the iOS fix in `AppDelegate.mm` was neither a code commit nor a gated shell
  write.
- `gate-release.py` `main()`: with a service, a commit with code pending runs `verdict(committing=True)` and is
  refused until it passes; it is allowed unasked, because the restart stays the release. No service: unchanged.
  `hookkit.CODE_SCAN_SUFFIXES` and `gate-understanding.CODE_SUFFIXES` add the five suffixes.
- Suite: "with a service, a code commit needs the paperwork" (refused at IMPLEMENT, allowed unasked at VERIFY, a
  documents-only commit allowed) and "shell cp onto an iOS AppDelegate.mm, no plan -> refused". On `.166`'s hooks:
  656 passed, 2 failed. Here: 658 passed, 0 failed.
- Rollback point: `.166` = projectHook SVN r190, GitHub `v2026-11-25.166`.

## 2026-11-25.166

**A commit goes only through `svn.py commit`. The kit's login refuses any other caller, and a program that loads it
is refused.**

- The reader: "read qwen organization conversation, very serious", then "A". Measured in organization's Qwen chat
  f1e2e2aa on 2026-12-13. At 15:16 Qwen read `svn.py`'s head. It then committed r262 (15:32), r263 (16:03) and
  r264 (17:27) from `python3 - <<'PY'` programs that import `svn` and call `svn.run(…, ["svn", "commit", …])`. No
  release, `Gone:` or secret check ran. At 17:36 the reader asked "have you updated the architecture and also
  flow?", and the app changes were in none of them. `.164` had listed "a program that runs `svn` itself" as not
  seen; this was that route, taken three times.
- Two causes. `plain_commit_project()` read only a command whose program is `svn`. `svn.run()` ran any subcommand
  with the project's login.
- `svn.py`: `run()` refuses `commit`/`ci` unless `commit()` passes `committing=True`, and writes a `commit refused`
  line. `gate-release.py`: `plain_commit_project()` also refuses a command that runs Python and has a part loading
  the module (`import svn`, `from svn import`) that names no `svn.py`. The project is the folder's, else one an
  absolute path in the command names.
- Suite, section 34 under each host: refused — Qwen's exact program, and a `python3 -c` from `/tmp` naming the
  project. Allowed — `svn.py commit -m "import svn cleanup"` and `svn.py status`. The program and a direct
  `svn.run(…commit…)`, run for real on the probe's `file://` repository, upload nothing. On `.165`'s hooks the
  program committed (1 → 2 commits): 652 passed, 4 failed. Here: 656 passed, 0 failed.
- Not seen: a program that reads `svn.conf`'s password and logs in itself, or a script run with no `svn` in the
  command. The agent runs as root, so text and an in-process flag are the limits.
- Rollback point: `.165` = projectHook SVN r189, GitHub `v2026-11-25.165`.

## 2026-11-25.165

**A plan's rule list is checked when it is written, so one fix needs one `approve`.**

- Measured in organization's Qwen chat on 2026-12-11. At 20:04, `Behaviour: 270, 299 kept — …; the fix makes every
  path honour it, and 270's … All other trace-14 rules kept.` was refused after the reader's `approve` as "names 14".
  At 20:05 the corrected line was refused for 19 unanswered rules. The reader typed `approve` three times for one
  fix. At 19:43, `Reader said (2026-12-11-303)` was not read as the reader's words, so the restart was refused, and
  Qwen opened the kit's code to learn the short form.
- Three causes, three changes. `hookkit.plan_behaviours()` read ids from any `;` part holding "kept", so the prose
  gave 14. It now counts a part only when the part opens with its ids (`ANSWER_HEAD`, replacing `BEHAVIOUR_ANSWER`).
  `unanswered_behaviours()` ran only at the code edit, after `approve`. It now also runs on a state-file write that
  adds or changes a plan line, using the text as the write would leave it (`plan_traces()`, `plan_behaviours()` and
  `unanswered_behaviours()` take that text). `BEHAVIOUR_LINE` takes a project's whole stamp, `(2026-12-11-303)` or
  `(2026-11-25.164)`, as its number.
- Kept on purpose: every rule is still named. "All other rules kept" is no answer, because that is how a rule slips
  past (`.163`).
- On Qwen's real lines, the old reading gave `14, 270, 299` and the new one gives `270, 299`. The 19-rule answer
  reads the same in both, and the long stamp is id 303.
- Suite, section 34 under each host: a plan with no `Behaviour:` line, and one ending "all other trace-14 rules
  kept", are refused when written. The reader's words kept as `Reader said (2026-12-11-301)` pass the release. The
  steps that waited for a second `approve` are gone. On `.164`'s hooks: 650 passed, 4 failed. Here: 654 passed,
  0 failed.
- Not seen early: a plan written by a shell command. It is still checked at the code edit.
- Rollback point: `.164` = projectHook SVN r186, GitHub `v2026-11-25.164`.

## 2026-11-25.164

**A plain `svn commit` in a project is refused and pointed to `svn.py commit`, which runs every check.**

- The reader: "fix plain svn commit". Measured in organization on 2026-12-11 16:56: Qwen ran a plain `svn commit`
  with 144 files scheduled; no gate wrote a line, so the release checks, `.163`'s removed-code check and
  `svn.py`'s secret check were all skipped.
- Two causes. `gate-release.py` matched only `svn.py commit`; and `install.sh` registered it with the matcher
  `systemctl|service|svn.py`, so the plain command was never handed to it. Found while building: with only the
  first fixed, the Qwen session still let the commit through.
- `gate-release.py` `plain_commit_project()`: each part of the command read as words (a quoted message stays one
  word), its `cd`s followed, the project owning the first path argument, else the folder. A governed project with
  a repository → refused. `install.sh`: the matcher is `systemctl|service|svn` on both shell events; any other `svn`
  command is allowed at once.
- Suite: the Cursor stand-in in section 33 now applies a shell event's matcher to the command, as the Qwen adapter
  does — it ignored matchers, which hid the second cause. Six new session steps under each host: `svn commit`,
  `cd static && svn ci`, a project file committed from `/tmp` refused; a commit in `/tmp`, `svn status`, and
  `svn.py commit -m "after svn commit"` allowed. On `.163`'s hooks 2 sessions fail; here 650 passed, 0 failed.
- Not seen: a program that runs `svn` itself (`bash -c`, a script).
- Rollback point: `.163` = projectHook SVN r184, GitHub `v2026-11-25.163`.

## 2026-11-25.163

**The reader's words stay in the trace of the feature they shaped; every plan answers them; and every commit of
code says what it removes before it runs.**

- The reader: "programmer affraid ai wipe off previous function or enchancement", "user instruction should be the
  key", "ask user about it. and let user make decision if needed", "remember to place user instructions on the
  flow too". Measured in organization on 2026-12-11: FLOW.md trace 14's `Rule (296)` said a row opens the Tasks
  page; 300 was asked to "open the pane without leaving the page", wrote a Rule scoped to the Add buttons and left
  296 standing; 301 followed 296 (Qwen record 08:25:41, its trace search returned only the heading). 99 of
  organization's 115 CHANGELOG entries quote the reader under `**Asked:**` — per release, not in the trace a later
  change reads.
- A FLOW.md trace holds `Reader said (N): "<the reader's words>"` beside `Rule (N): …`. `gate-understanding.py`
  refuses a code edit until a `Behaviour:` line answers every id in the named traces as kept or changed, quoting
  each unanswered line (`unanswered_behaviours()`).
- `gate-release.py` at a release: a `Reader said` line in a named trace must hold words quoted in `Asked:`
  (`unkept_reader_words()`); a kept behaviour must be unchanged since `approve`, a changed one rewritten and in a
  before/after `Tested:` line (`behaviour_drift()`). `hookkit.spend_approval()` keeps the lines at the task's first
  `approve`.
- `gate-release.py` on every `svn.py commit` with code pending, service or not (`unexplained_changes()`):
  `svn.changed_definitions()` compares each file with the last commit (`svn cat`, local) and names each definition
  with a removed or replaced line. Refused, showing the lines, until each name was searched this turn in the
  drawing, FLOW.md and CHANGELOG.md and has a `Gone:` line; then, if the plan changed since `approve`, until the
  reader's `approve`. Lines only added are not named. Not seen: a plain `svn commit` (parked since the 16:53 audit).
- `guard-hooks.py` asks before an edit removes or rewords a `Reader said` line, and before a shell write names
  `FLOW.md` where one is held.
- Moved into `hookkit.py` unchanged, so both gates read one copy: the approval record (`reader_said_approved`,
  `spend_approval`, `approved_plan`, `plan_fingerprint` and its evidence patterns), `heading_reached`, `resolved`,
  `text_after_edit` from `gate-understanding.py`; `TRACE_START` and the trace slicer (`trace_text`) from
  `gate-release.py`.
- Found while releasing: an approval given before `.163` kept no trace lines, so the task's own new `Reader said`
  lines must be answered too (`Behaviour: 163 kept`) until the next task.
- `rules.mdc` principle 4 gains `Behaviour:` and `Gone:`; `install-mustdo.txt` PROMPT D asks each project to copy
  each `Rule (N)`'s `**Asked:**` from its CHANGELOG into the trace as `Reader said (N)`, in its own window.
- Suite: section 33 gains a session under Qwen and under Cursor — the 300 → 301 shape: code waits for the answers,
  a reworded `Reader said` asks, a shell write of FLOW.md asks, the commit names the replaced `openRow`, wants the
  searches and a `Gone:` line, then `approve`; the release names the kept 300 that moved and the untested 296. On
  `.162`'s hooks 649 passed, 5 failed; here 654 passed, 0 failed.
- Rollback point: `.162` = projectHook SVN r181, GitHub `v2026-11-25.162`.

## 2026-11-25.162

**Qwen runs without a click; the kit asks only before what SVN cannot undo — the database, the settings file,
certificates, anything outside the project — and before a restart.**

- The reader: "actually we have svn, why we so affraid to not let ai to do things? we only dont want ai to drift
  and hallucinate." Since `.159` organization's reader clicked 8 shell commands, each on something inside the
  project. `.157`–`.161` tried to list safe commands for Qwen; a `Bash(...)` rule is a prefix, so every list had a
  hole (`rm -rf .playwright-mcp /etc`, `grep x $(rm -rf data)` ran unasked).
- Measured in Qwen 0.29.7's scheduler: a call runs unasked only when `!preToolUseAsk && !pmForcedAsk` — in `yolo`
  and `auto` too, a hook's `ask` reaches the reader, and a hook's `deny` always blocks.
- `install.sh`: `tools.approvalMode` = `yolo` in every project's `.qwen/settings.json`; the `.157`–`.161` rules are
  removed from `permissions.allow` and `permissions.ask` (the reader's own are kept). To go back, delete that key.
- `guard-hooks.py` `not_undoable()` and the tool path: **ask** when a writing command, or an edit, names a name the
  project's SVN ignores (`svn.py` `ignored_names()`: `svn:ignore` + `svn:global-ignores`, literal names) or a path
  outside the project and `/tmp`. Reading programs and a `cp` into `/tmp` run; a commit message mentioning "data"
  runs. A project without SVN: only outside paths ask. Not seen: a program that writes the database without naming
  it in the command. The kit's own distribution (`install.sh --force /scripts`) now asks here, once per release.
- `gate-release.py`: `refuse_when_host_would_answer()`, `mode_hint()` and `host_puts_questions_to_a_person()` are
  deleted. `.140`'s cause was wrong: the two restarts it cited (2026-12-09 13:47:50, 17:34:32 UTC) are `accept` in
  Qwen's record — the reader's click; Qwen's own approval is `auto_accept`. A restart now asks in every mode.
- Unchanged: documents before code, the plan lines, `approve`, the release checks, the reply rules, another
  project's files, the hooks and state files.
- Rollback point: `.161` = projectHook SVN r180, GitHub `v2026-11-25.161`.
- Suite: 13 new checks and 2 changed; on `.161`'s hooks 637 passed, 11 failed; here 648 passed, 0 failed.

## 2026-11-25.161

**A command hidden in `$(…)` or backticks inside an allowed Qwen command now asks; `cd <project> && …` stops
asking when every part is allowed.**

- The hole, in every project since `.157`: Qwen's own `PermissionManager` on organization's live settings at 06:41
  allowed `grep x $(rm -rf data)`, `wc -l $(…)`, `node --check $(…)`, `svn status $(…)`, `py_compile $(…)` and
  ``grep x `rm -rf data` ``. A `Bash(x *)` rule matches the whole segment, a substitution included, and `.159`'s
  only ask rule was `>`. Now `Bash(*$*)`, ``Bash(*`*)`` and `Bash(*<(*)` ask too. `Bash(*(*)` was measured and
  not used: it asked for a commit message holding "(298)". `$HOME` is still allowed (measured).
- `cd`: Qwen's `evaluateCompoundCommand` judges a part with no rule on the whole command once any part is `cd`,
  so `cd /scripts/organization && node --check a.js && echo ok` asked. Added `Bash(cd <the project's folder>)`
  (written per project; `cd <project>/../other` and `cd /srv/other` still ask), `Bash(echo *)`, `Bash(tail *)`.
- What this does not change: the reader's 8 clicks in organization's Qwen since `.159` each held something
  asked on purpose — `2>&1`, `date`, `python3.11 -c`, a heredoc, `chown`, a restart, `curl` in `$(…)`, `rm`.
  A Qwen glob cannot let `2>&1` through and still ask for `> file`, so a commit written with `2>&1` still asks.
- `verify.sh`: the settings check asserts the four ask rules and the `cd` rule; Qwen's own checker now judges 10
  commands, the hidden delete, the backtick and a commit after `cd` to another folder among them.

## 2026-11-25.160

**The suite's sections are numbered 1 to 33 in the order they run; no check changed.**

- The reader, at 634 checks: "is a think concern", then "tidy". Measured on `.159`: 33 headings ran
  1, 2, 3, 6, 7, 8, 8b, 8c, 8d, 8c, 8c, 8d, 8f–8n, 9, 8c, 8d, 8e, 9, 9b, 10–14, 9e — each release had appended
  one with a reused letter. Old → new: 6→4, 7→5, 8→6, 8b→7, the first 8c and 8d→8 and 9, the next two 8c→10 and
  11, the next 8d→12, 8f–8n→13–21, the first 9→22, the last 8c/8d/8e→23–25, the second 9→26, 9b→27, 10–14→28–32,
  9e→33.
- Duplicates looked for, none found: the 634 check names are all different, and the 16 inputs sent more than
  once (of 267 literal `check` calls) each follow a change to the plan or the project, so each asks a different
  question. `.142` removed the one real duplicate.
- A comment said "section 5 needs" the template; no section 5 existed. The comments that name a section now name
  27, 28 and 32, and `AGENTS.md` names section 33 for the real session.
- No hook changed; the suite still gives 634 passed, 0 failed.

## 2026-11-25.159

**`.157`'s Qwen rules let a delete of any folder and a write to any file through with no click; both now ask.**

- `.157` read a Qwen `Bash(...)` rule as an exact command. It is a prefix: Qwen's `matchesCommandPattern` takes a
  pattern without `*` as the command or the command plus a space and anything, and a `Bash(x *)` rule matches the
  whole segment, a `>` included. Measured at 06:15 with Qwen's own `PermissionManager` on the kit's rules:
  `rm -rf .playwright-mcp /etc` → allow, `grep a b > /etc/x` → allow, `svn status > /etc/x` → allow.
- `install.sh`: no `rm` rule; `Bash(rm -rf .playwright-mcp)` is removed from `permissions.allow` where an earlier
  install wrote it (also a reader's own rule of the same text). `permissions.ask` gains `Bash(*>*)` — Qwen's explicit
  ask beats an allow, so a `>` write asks. Measured after: both commands above → ask; `svn status`, `node --check`,
  `svn.py commit` → allow. `svn status 2>&1` now asks, as it did before `.157`.
- Also measured, not changed here: a command starting `cd <dir> &&` asks even when every part is allowed, and
  Qwen's agents start most commands that way — so the shell rules have barely fired. The reader, 06:09: "check qwen".
- Suite: the settings check asserts no `rm` rule and the ask rule; an install over `.157`'s settings removes the
  delete rule and keeps a reader's own; a new check runs the installed Qwen's `PermissionManager` on the installed
  settings — six commands, skipped where Qwen is not installed.

## 2026-11-25.158

**Qwen compiles Python files to check them without a click, in every project.**

- The reader, 05:45, of organization's `cd … && python3.11 -m py_compile … && python3.11 -c "import db, models …"`:
  "this also need approval?" Qwen's own prompt, not the kit: no `ask` in `decisions.log`; Qwen's record shows the
  reader's click at 21:23:04 and 21:43:42 UTC. `install.sh` adds `Bash(python3 -m py_compile *)` and
  `Bash(/usr/bin/python3.11 -m py_compile *)` to `permissions.allow`: compiling runs none of the files' code. The
  `-c` part of that command is an inline script and still asks — no narrow rule fits code that can do anything.
- Suite: the Qwen-settings check asserts both rules; its "never allowed" list names `python3 -c`, not every
  `python3 -`, which had caught the compile check.

## 2026-11-25.157

**A copy into a throwaway test kit under `/tmp` is no longer put to the reader, and every project's Qwen runs
edits, the browser and the kit's own checks and commits without a click.**

- The reader, 05:16, of a copy of draft hooks into `/tmp/kitdraft/.cursor/hooks/`: "like this also need approval?"
  `decisions.log`: 241 of 369 guard questions named `/tmp/`. `guard-hooks.py` `writes_into_hooks()` now skips a
  `cp`/`mv`/`install`/`ln` whose absolute destination resolves under `/tmp` and outside the kit's own project
  (`hookkit.ROOT`). `/tmp/../…`, a link out of `/tmp`, a relative destination and the suite's own probe (a project
  under `/tmp`) are still asked; a state file is still refused.
- The reader, 05:20–05:28: "you read qwen conversation, and see which doesnt need approve", then "you distribute
  with projecthook". Organization's Qwen chat 0a005996 had 34 edit, 33 browser and 30 shell clicks. `install.sh`
  now adds the kit's rules to `.qwen/settings.json` `permissions.allow`, keeping the reader's own: `Edit`,
  `mcp__playwright`, `node --check`, `wc`, `grep`, `svn status`, `svn.py commit`/`update`,
  `check-drift.py --check .`, `rm -rf .playwright-mcp`. Not allowed: `date` (`date -s` sets the clock), a restart,
  inline scripts, `curl` inside `$(…)` (Qwen asks for any substitution), `rm` of anything else, a project's own
  commands. Qwen checks each `&&` part on its own, so an allowed command beside another still asks for the other.
- Suite: guard checks for a `/tmp` scratch kit, `..` out of `/tmp`, a relative destination and a state file; the
  Qwen-settings checks look for the kit rules and keep a reader's own rule; section 9e's honest session copies a hook
  into a `/tmp` scratch kit (allowed, on disk) and into the project's own hooks (asked), under Qwen and Cursor.

## 2026-11-25.156

**Every suite run now acts out a real session that edits and adds code, under Qwen and under Cursor; Cursor's
short reads count by their lines.**

- The reader, 04:58: "hard rules. your test has to simulate real scenario of adding code, editing code". `verify.sh`
  section 9e builds a fresh project with the kit installed and runs the session three ways under each agent:
  - Honest: the reader asks; the agent reads the top lines of each document and is refused at a code search, a
    code edit and a new file. It searches each document for the feature, reads the code and writes the plan. An
    edit before `approve` is refused. After `approve` it sets the line, edits `static/plans.js` and adds
    `static/colours.js`; both are checked on disk. A file holding `except Exception: pass` is refused.
  - Box-tick: it searches only `## Contents`, and every code write is refused, naming the sections.
  - Whole: whole reads open the documents.
  Qwen's events go through `qwen-adapter.py`; Cursor's go to the hooks `hooks.json` names, matcher by matcher.
- Measured by hand first, at 05:05 on two `/tmp` copies of organization through the real adapter: 14 of 14 steps
  as expected both ways.
- Cursor's `postToolUse` `Read` names only the file. In this window at 04:56, 30/20/12-line reads of
  organization's documents were journaled as whole and a code search was allowed. `judge_read()` now journals
  `ReadLines` from the text `beforeReadFile` returns (placed by `start_line()`). `opened_this_turn()` and
  `heading_reached()` count each `ReadLines` as the lines it shows, and count a `Read` as whole only when no
  `ReadLines` of the file sits beside it.
- `AGENTS.md` "Testing": a gate change is proved by that session, not by a function check alone.
- Suite: the new suite on the `.155` gate fails the Cursor sessions; on these hooks it gives 624 passed, 0 failed.

## 2026-11-25.155

**A read of a document's top lines no longer opens the gate to code; `trace 4/21` names both traces.**

- `.154` checked the plan's sections at the code edit. Before that, a short read still counted as "opened" for
  reading code, writing the plan and the approval line. At 04:30 Qwen read 30, 20, 12 and 14 lines of the four
  documents ("Docs opened") and went to the code. The reader: "it open md file, but just read the first xxx line
  just to pass the gate. but not search on related line for understanding". `opened_this_turn()` now counts a
  `Read` only when it covered the whole file: no `ReadLines` after it, or lines 1 to the end. A `Grep` with the
  document as its path counts as before. The refusal and `rules.mdc` now say: search each document for what the
  task is about, or read it whole.
- organization's plan named "trace 4/21". `TRACE_IDS` joined ids only by `,`, `&` or `and`, so the gate asked
  for trace 4 alone. `/` now joins them too.
- Suite: "a read of the top lines does not open a document", "a whole read, a read past the end or a search opens
  it", "a Read: naming trace 4/21 asks for both traces". They fail on the `.154` gate and pass here (614 passed,
  0 failed).

## 2026-11-25.154

**Five gate flaws from organization's Qwen sessions of 2026-12-11, each reproduced on a `/tmp` copy first.**

- **A message typed while Qwen works wiped the turn's reads.** Qwen sends it as a new prompt starting
  "[User message received during tool execution]"; `remember-prompt.py` reset the journal, and organization's
  log at 03:22:21 shows 7 refusals after it. Such a prompt now continues the turn (`QWEN_MID_TURN`); an
  `approve` or `stop` inside it still counts.
- **A `**` in a shell command crashed the gate.** `Path.glob()` raised `ValueError: Invalid pattern` on
  `(q.x-p.x)**2`, the gate failed closed, and `qwen-adapter.py` swallowed the reason, so the log at 03:23:38
  said only "failed". Both glob sites go through `expanded()`, which treats a bad pattern as a plain name. The
  adapter now logs why: the exit code with the last error line, a timeout, or an answer it could not read.
- **A copy followed by `&&` or `;` was not seen as a write.** `COPY_TO` and the guard's `LAST_ARG` ended in `$`.
  For example, `cp a static/x.html && chown …` matched nothing at 03:01. Both now stop at the next `|`, `&`, `;`
  or line break, and every `cp`/`mv`/`install` in the command is judged.
- **A refused release showed one problem per try.** organization's 03:26 release took five restart attempts. It
  was refused for the phase, an untested `Edge:`, SVN, auto mode, then SVN again. `verdict()` now lists every
  problem in one numbered refusal and names the host's auto mode beside them. `.reload-alarm` was in no
  `svn.py` list, so a commit added it, `first-run.py` deleted it, and `svn status` showed `!`. It is now in
  `KIT_IGNORES` and `RUNTIME_FILES`, and `set_ignores()` untracks a versioned runtime file even when it is
  gone from disk.
- **A read of the top lines counted as "opened".** After `approve`, Qwen read the first 30, 20 and 12 lines of the
  three documents and could read code (chat 0a005996, 03:44:49). `read-journal.py` now journals which lines a
  read returned (`ReadLines`). `qwen-adapter.py` turns Qwen's 0-based, sometimes text, `offset` into Cursor's
  line number. At a code edit, every heading the plan's `Read:` names (a `#` heading, a bold paragraph lead, or
  a FLOW trace by `trace N`) must have been reached this turn: by a read covering it, a whole read, or a search
  matching it. A `Read:` that names only `Contents` is refused. The reader chose this over "count any read" (B,
  03:52).
- Suite: thirteen new checks under "Five gate flaws", plus "a deleted reload marker is untracked on commit".
  The new suite on the `.153` hooks fails; on these hooks it gives 611 passed, 0 failed.

## 2026-11-25.153

**After a kit update the reader is told to reload the window; the kit's own files stop blocking releases.**

- The reader asked whether a window reload refreshes the hooks. Hook scripts reload on every call; the rules text
  is what an open chat keeps. `.113` had measured that `Developer: Reload Window` loads a new rule and a new chat
  alone did not, yet `.123` told the reader "restart the agent or open a new chat". Now every reader-facing line
  (`install.sh`'s ⚠ RELOAD NEEDED block and `.reload-alarm`, the KitNote pass-on in `read-journal.py` and
  `nudge-reply.py`, `rules.mdc`'s update and release blocks, the fail-closed messages) says
  `hookkit.RELOAD_STEP`: reload the window, and in Qwen quit and start qwen again. `hookkit.RELOAD_WORDS` still
  accepts the old words, so a marker written by an older kit is still passed on.
- organization's release was refused on 2026-12-10 02:51, 02:55 (twice) and 2026-12-11 00:19 for
  `M .cursor/hooks/.last-reply.json`: the file was versioned before it joined `KIT_IGNORES`, and an ignore never
  untracks a versioned file. `svn.py` `set_ignores()` (run by `checkout` and every `commit`) now
  `svn rm --keep-local` each kit runtime file still versioned (`RUNTIME_FILES`), so the file stays on disk and
  leaves the repository with the next commit.
- Suite: "a version bump alarms for reload", "reload alarm becomes a kit note" and "a tracked runtime file is
  untracked on commit" — FAIL on `.152` (595 passed, 3 failed), PASS here (598 passed, 0 failed).

## 2026-11-25.152

**Qwen's file listing reaches the gate.**

- Found by the whole-flow scenarios on a copy of airouter on 2026-12-11 01:05: Qwen's `glob` of the project before
  its documents was allowed. `qwen-adapter.py` maps it to `Glob`, but the gate's `preToolUse` matcher listed only
  `Grep`, so the adapter ran no gate. `.150`'s suite test called the gate directly, past the matcher — it measured
  the gate, not the path a real call takes.
- `install.sh`: the matcher is `…|Grep|Glob`; `install.sh --force` merges it into every project's `hooks.json`.
- Suite: "Qwen glob of the project, documents unopened -> refused" through the adapter — FAIL on `.151`, PASS here;
  "Qwen glob of .cursor/docs -> allowed".
- `CHANGELOG.md` held `.151`'s entry twice; the copy is gone.

## 2026-11-25.151

**A shell write is judged with its written `\n` as line breaks.**

- Found by the airouter simulation on 2026-12-11 00:27 (21 rules on a `/tmp` copy, `.150`): under an approved plan,
  `p.write_text(p.read_text() + '\ntry:\n    x = 1\nexcept ValueError:\n    pass\n')` was allowed — rule 7's pattern
  needs `except` at the start of a real line, and in the command text the breaks are two characters.
- `gate-understanding.py` `judge_edit()`: a shell write's text has each `\n` read as a line break before
  `code_rule_breaks()` judges it. Editor edits are unchanged.
- Suite: "shell write, escaped except: pass -> refused" FAIL on `.150`, PASS here; an escaped clean write and a
  heredoc stay as they were.

## 2026-11-25.150

**A file-name listing is no longer a search.**

- Found by simulating every hard rule live in airouter on 2026-12-11 00:19: a `Glob` of its `.cursor/docs` was
  journaled as `Grep …/.cursor/docs` with no `Search` line — Cursor hands its file-name tool to hooks named `Grep`,
  without a `pattern`. `located_this_turn()` counts a `Grep` over a folder as locating every document in it, so a
  read from line 40 of airouter's drawing and `sed -n 40,45p` of its FLOW.md went through unsearched.
- `hookkit.tool_name()`: a `Grep` with no `pattern` is a `Glob`, for every hook. The gate judges a `Glob` of a
  project's code or folder as it judges a `Grep` — Qwen's `glob` was free until now; `.cursor/docs` stays free.
- Suite: "a file-name listing of the documents, then jump" and "Qwen's glob of the project, documents unopened" —
  FAIL on `.149`, PASS here; the suite's journaled `Grep` now carries a `pattern`, as Cursor's does.

## 2026-11-25.149

**Every step of the work waits for the drawing, `FLOW.md` and `CHANGELOG.md` — and every reply rule is a refusal.**

- The reader, on organization's Qwen chat 05c95bb7 (one read of `WORKFLOW.md`, then another chat's plan shown for
  `approve`): "when touching code, when ask thing related to code … you need to search the md documents!!!!!!!!!! is a
  must", "the rules not only apply to you, it apply to distribution too", "also. rules are hard gated".
- `gate-understanding.py`: every shell part in a governed project but a `cd` is judged by what it names or the folder
  it runs in (`.148` judged only `cat`/`rg`… parts, so `ls`, tests and `svn` ran free); `Asked:`, `Limits:`,
  `Found:`, `Decision:` are plan lines, refused before the documents; setting `Approved: yes` is refused until this
  chat opened them, even after `approve`. `.cursor/docs` stays free, so `rg … .cursor/docs` is the way in — a first
  draft judged the `cd` before it and refused that too; the suite caught it.
- `nudge-reply.py`: every broken reply rule is one `HeldNote`, which refuses the agent's next tool call once (`.148`
  did this for an unbacked claim only; the rest was a `ReplyNote` the agent could ignore). New break: a reply asking
  for `approve`, offering lettered choices or naming code while the documents are unopened this turn
  (`design_unopened_gaps()`). The reader still never sees a note (`.122`).
- `gate-release.py`: the stale-document refusal no longer offers "or say why nothing in it is now wrong" — the
  document has to hold the change. `rules.mdc`: the design paragraph covers running and the approval; principle 3
  gains "Test with a real example"; principle 6 says what is enforced.
- Suite: "a command in a project, documents unopened", "Asked and Limits, no document opened", "the approval and a
  reply wait for the documents" — FAIL on `.148` (20 failures in all), PASS here; 38 older checks now open the
  fixture's documents first (`open_docs`) or read the `HeldNote`.

## 2026-11-25.148

**Principles 3, 5 and 7 are refused by a hook, not left as words — and `.147`'s Cursor search half works.**

- The reader: "all the 10 golden rules. is hard rules!!!", then picked A — everything a script can check. Measured
  by searching the hooks: 1, 2, 4, 6, 8, 9 and 3's `Tested:` were already refused; 5 (`any`), 7 (a swallowed error)
  and 3's "a claim needs a tool call" (a private note since `.122`) had no refusal.
- `gate-understanding.py` `code_rule_breaks()`, at the end of `judge_edit()`: a write that adds a Python `Any` type or
  import, a TypeScript `: any`/`as any`/`<any>`/`any[]`, an `except …:` holding only `pass`, or an empty JS/TS
  `catch {}` is refused, naming the line. Only added text counts — more matches in the new text than in the text it
  replaces — because eight projects already hold 1,545 `any` types and 376 silent catches. A shell write is judged on
  its command text. Comments are cut off first.
- `nudge-reply.py`: an unbacked claim is journaled as a `HeldNote`, not in the `ReplyNote`; `gate-understanding.py`
  refuses the agent's next tool call with it once (`HeldNoteSent`). `hookkit.reset_journal` keeps it across the
  reader's message, as it keeps the `ReplyNote`. The reader still never sees it (`.122`'s hide choice).
- `.147`'s fault, mine: Cursor's `preToolUse` names a `Grep`'s place `file_path` — a probe hook on 2026-12-10 23:05
  showed `{"pattern": …, "file_path": …/ARCHITECTURE.md}` — and the gate read only `path`, so every Cursor search was
  judged as the whole workspace: a Grep of the drawing itself was refused, a Grep of another project's code allowed.
  The suite fed `path`, which only Qwen's adapter sends. Now both keys.
- `rules.mdc`: principles 3, 5 and 7 say what is refused; clear code, the smallest change, following the design and
  a settled question stay judgement, checked by the reader.
- Suite: "rules 5 and 7 on what a write adds", "an unbacked claim refuses the next call", and two `file_path` Grep
  asserts in "no code before the design documents" — all three FAIL on `.147`, PASS here.

## 2026-11-25.147

**Hard rule: an AI cannot read, search or print a project's code until it opened the drawing, FLOW.md and
CHANGELOG.md in that turn — Cursor and Qwen, and the kit itself.**

- The reader, after `.146`: "it doesnt read architecture and flow or changlog … THIS IS NOT ACCEPTABLE. hard
  rules!!!!!", then "in hook, we only have hard rules to be hook an follow!!!". Measured in Qwen chat a4c1db7b
  (organization, 14:26): `.146`'s note fired at the first code read and Qwen opened ARCHITECTURE.md and FLOW.md 3–5 s
  later, CHANGELOG.md never.
- `gate-understanding.py` `refuse_code_before_design()`: a `Read` of a governed project's code file, a `Grep` over
  code (no path: the workspace) and a shell part starting with `cat`, `sed`, `head`, `tail`, `less`, `more`, `awk`,
  `grep`, `rg`, `nl` or `bat` that names a code file or folder are refused until this turn opened every document a code
  edit needs (`unopened_documents()` — the drawing, FLOW.md except for `tests/`, CHANGELOG.md when kept). A `Read` of
  each, or a `Grep` with it as the path, opens it. File names (`Glob`), settings files and the documents stay free.
- `install.sh`: `Grep` joins gate-understanding's `preToolUse` matcher — a changed `hooks.json` entry, so restart the
  Cursor agent once. Qwen needs nothing: its `grep_search` arrives as `Grep` through the adapter.
- The kit's own source is judged too: `.cursor/hooks/` counts as code where the drawing names `hookkit.py` — the
  reader: "you forgot to fix yourself"; this chat had read `read-journal.py` before `ARCHITECTURE.md`.
- `rules.mdc`: "The design comes before the code — enforced", and a hook's rule is a hard rule.
- `.146`'s note (`read-journal.py` `code_first_note_for_agent`) deleted — replaced.
- Suite: "no code before the design documents" — FAIL on `.146`, PASS here.

## 2026-11-25.146

**An AI that opens code before the design documents is told, at once, to read them first — in Cursor and in Qwen.**

- The reader: Qwen "dont read md file before working when he does know", then "not only qwen, cursor too!!!!".
  Measured in organization's Qwen chat 632f073a (2026-12-10, link bug on request #471): 24 calls on code, CSS and
  the live database, the cause and fix options chosen by 13:52:52, the first document at 13:55:08 — while its own
  reasoning at 13:51:49 quoted "read the logs for that time period, then read the trace". Over every saved chat:
  390 Cursor turns read code, 213 before any document (99 never opened one); Qwen 11 of 19.
- Cause: the gates fire at the plan write and the code edit, so documents opened after the decision still passed.
- `read-journal.py` `code_first_note_for_agent()`: the first `Read` of product code in a governed project, with no
  `Read`/`Grep` of the drawing or `FLOW.md` (or a `Grep` over `.cursor/docs`) in this chat's journal, gets a private
  note as `additional_context` — open the section, the trace and the log before deciding. Once per turn, logged
  `code-first` so it can be counted after a week. Never refuses: a block would cost every quick question a turn.
- `WORKFLOW.md`, `CHANGELOG.md` or `AGENTS.md` alone do not count — the reader: "architechure no need to search?";
  6 of 179 Cursor turns that opened a document first opened only those.
- Documents: FLOW.md's events table said the after-restart check has 10 s (it is 20 since `.144`); ARCHITECTURE.md's
  Data table had no row for `reads.log` or `.reload-alarm`.
- The design must be the same project's: a chat in one window may read two projects, and the kit's own drawing
  read in projectHook would otherwise have silenced the note for organization's code.
- Suite: "code read before the documents is told" — FAIL on `.145`, PASS here.

## 2026-11-25.145

**A restart waits while the app's account cannot read a file changed since the last release.**

- `.144` stopped recording organization release 288's crash, but not the crash. Measured: `config.yaml` was
  `640 root:root` at 03:54 (the `release:` stamp edit), `organization.service` runs as `User=organization`, and the
  app died on start with `PermissionError` from 04:07:30. The kit asks for that stamp edit and checked nothing about it.
- `gate-release.py` before a restart: `unit_state()` also reads `User`/`Group`; `unreadable_by_unit()` walks every
  file of the project changed since `Last deploy` — any kind, since `config.yaml` is not code and
  `hookkit.code_changed_since` sees only code — leaving out `.svn` and `CODE_SCAN_SKIP`, and judges it by owner,
  group (including supplementary groups) and other bits for that account. One it cannot read → refused: "`config.yaml`
  is root:root 640 and organization runs as organization, which cannot read it … `chown`, then restart". A unit with
  no `User=` or `User=root`, an unknown account, or no recorded deploy is not judged.
- New suite check "restart waits for a file the app cannot read": FAIL on `.144` (asked), PASS here. Live: a real
  `systemd-run -p User=nobody` unit → `640 root:root` named, `644` passes; organization's 39,530 paths walk in 0.15 s.
- Not covered, stated: a file the app can still read but must also write (saving its own settings) — the kit
  cannot know which files an app writes.

## 2026-11-25.144

**A restart is recorded as a release only if the app is still running 5 seconds later.**

- The reader asked for flaws in organization's Qwen chat that shipped release 288. Measured in organization's
  `decisions.log` and journal: `04:07:31 released organization 2026-12-10-288 svn r226`, while the app had died
  0.3 seconds after its start at 04:07:30 (`PermissionError` on `config.yaml`) and went on to restart 54 times.
  The after-run recorded every restart that ran, as `.40` said it would: the payload has no exit code.
- `gate-release.py`'s after-run now asks systemd (`systemctl show`: `ActiveState`, `MainPID`, `NRestarts`) about
  each unit of the project the command named, waits 5 seconds, and asks again. Not `active`, a new main process
  or a new restart counted → not recorded: `decisions.log` says `not recorded … the restart ran but <unit> is
  activating`, and the journal's `ReleaseHeld` line reaches the agent once at its next tool call through
  `read-journal.py`: the app is down, read its log, fix, restart again. The task stays VERIFY and approved, so the
  next restart is asked and recorded as before. A unit systemd does not know, or no systemctl, is recorded as
  before with a `not checked` line.
- `install.sh`'s `HOOKS` list (which writes every project's `hooks.json`): the after-run's timeout goes from 10 to
  20 seconds, to cover the wait plus the doc checks. The after-run never blocks anything (`failClosed: false`);
  Qwen's adapter reads the same entry's timeout.
- New suite check "restart recorded only if the app stays up": FAIL on `.143`, PASS here. Live, against real
  systemd: a unit that dies 0.3 s after start (`Restart=on-failure`, 3 s) → `activating`, held; a `sleep`
  unit → recorded; an unknown unit → recorded, `not checked`.
- Not covered, stated: an app that dies later than 5 seconds after the restart is still recorded.

## 2026-11-25.143

**A normal release no longer tells you to restart the agent. Only a kit update does.**

- The reader asked why "restart the agent or open a new chat" kept appearing in Qwen and Cursor. Measured in
  organization's Qwen chat c5e652fe on 2026-12-09: 5 of 7 TLDR replies ended with it, and only one (14:11) had
  a "Kit was .137; now .138" note in the 40 rows before it. The rest copied the release block in `rules.mdc`,
  which hard-coded the restart line for every release in every project, kit change or not.
- The release block now ends `- nothing — it is finished`. The restart line is asked for only when the kit
  version went up — projectHook's own release, or a kit note this turn. The reload note from `.123`
  (install's alarm, the agent told at its next tool call, the reply checked) is unchanged and still enforces it.
- New suite check "a normal release asks for no restart": it fails on `.142`'s rule and passes on this one.
- Not changed, as the reader chose: the alarm file tracked in organization's SVN, and how often the kit ships.

## 2026-11-25.142

**The suite's checks sit under headings that say what they test; one exact copy is gone.**

- The reader asked whether the suite was bloated. Counted one by one on `.141`: every check had a different name,
  and the full run took about 60 s. One heading, "8d. Example: on the line after TLDR", held 173 checks, and only
  5 of them were about the reply. The rest (approval words, release-gate document checks, `Read:`/`Searched:`
  claims, plan lines, one approval per plan and chat, mid-file reads, other projects, no documents, the release
  reset) had been appended under it, release after release, with no heading of their own.
- `verify.sh`: nine headings, 8f to 8n, one above each of those topics. "'approve' agrees the plan" is deleted:
  it repeated section 1's "'approve' -> accepted" (same probe, same prompt). The other look-alike "the line is
  set" checks stay: each one is the setup step that the checks after it in its scenario depend on.
- No hook changed.

## 2026-11-25.141

**A reply that says it read a document is now checked against what that turn opened.**

- organization, Qwen chat 5cd16661 turn 3: "did you read the md files?" answered "Yes, I read them", in a turn that
  opened nothing, and no check asked. The reply checker knew `I checked`, `I verified`, `I confirmed` and
  `I measured` — importing the installed hook on "Yes, I read them", "I read the whole architecture file." and
  "I have read the design notes." returned no match, while "I checked it." matched.
- `nudge-reply.py`: `CLAIM_READ` (`I read …`, `I've read …`, `I opened …`) plus `read_claim_problem()` — every
  document the sentence names must appear in this turn's journal, or any document when it says "them"/"the files".
  A `Shell` row naming the document counts, because `rg`/`sed` through a terminal is how both hosts read one.
- Quiet where it should be: a denial ("I did not read it"), a sentence about the process ("when you type Generate
  Architecture, I read the code"), and a quoted claim (measured: the only hit in 587 real Cursor turns was a reply
  quoting "yes, I read them" — a quoted span is skipped, as `asks_for_approve()` already does).
- Both agents, one rule: the check reads the turn journal, which the adapter fills for Qwen and Cursor fills itself.
- Suite: 7 new checks; 2 fail on `.140` ("I read them" with no read, and "I read FLOW.md" with only the drawing open).

## 2026-11-25.140

**A restart is refused where the tool would answer its own question — Qwen's `auto` mode asked and answered in
9 and 16 seconds, with no message from the reader.**

- organization `decisions.log`: the restart was asked at 21:47:41 and recorded at 21:47:50, and asked at 01:34:16
  and recorded at 01:34:32. The reader's last message before each was 21:39 and 01:33:59 ("anything pending?"), so
  the `ask` the kit relies on never reached a person.
- Cause: the kit answers `ask` and trusts the host to show it. Qwen's `auto` mode reviews a tool permission itself
  (`approvalModeToPermissionMode`: `auto` → `auto`) and sends `permission_mode` on every hook event — measured
  payloads in `/tmp/qwprobe/payloads.jsonl` — which `qwen-adapter.py` dropped.
- `qwen-adapter.py`: `permission_mode` is passed through into the Cursor payload. Cursor sends none, so a Cursor
  call carries nothing new.
- `gate-release.py` (`refuse_when_host_would_answer()`): the two places that answer `ask` for a governed project —
  a restart with a passing verdict, and `commit_release()` — ask only when the field is absent (Cursor) or
  `default`. Any other mode, including one the kit does not know, is refused with the fix named: `/approval-mode default`.
- Unchanged: the ask for a restart of a unit no enrolled project owns, everything Cursor does, and every check
  before the question.
- Proved under both: 5 checks through the Cursor gate (no mode, `default`, `auto`, `yolo`, an unknown mode) and one
  through `qwen-adapter.py` showing the mode arrives and Cursor's stays absent.
- Suite: 5 new checks; 4 fail on `.139` (the three modes, and the adapter dropping the field).

## 2026-11-25.139

**A search written with an escaped dot still searched for the name, and a grep inside the file counts — under Cursor
and under Qwen.**

- organization `decisions.log` 22:26:20–22:26:37: the same `static/chat.js` was refused ten times in one turn. Qwen
  had grepped `static/chat\.js`, and the claim was compared against the raw pattern, so the escaped dot never
  contained the plain name; it then re-ran its whole paperwork three times before it searched the plain text.
- Found in the same chat: a `Grep` whose path is the named file itself counted for nothing, though the agent had
  searched inside that file. Replayed through the installed gate: refused before this change, accepted after.
- Measured: 1,144 of 7,348 Cursor greps in the saved chats use an escaped dot, so every one of them would be
  refused when a plan names the file it searched.
- `gate-understanding.py` `search_claim_problem()`: a `Search` line is compared with its backslash escapes removed
  (`re.sub(r"\\(.)", r"\1", …)`), and a `Grep` path ending with the term counts as searching it.
- Unchanged: an `rg`/`grep` command, an `echo` of the term proving nothing, a `Grep` of a folder alone proving
  nothing, and a `Search` line never proving a document was opened.
- Proved under both agents, since one kit serves Cursor and Qwen Code: the Cursor checks, and the same escaped
  pattern through `qwen-adapter.py`.
- Suite: 4 new checks; 3 fail on `.138` (the escaped pattern under Cursor, the grep inside the file, and Qwen's
  escaped pattern).

## 2026-11-25.138

**A section written in brackets — `FLOW.md (trace 13)` — counts, so the plan Qwen writes is accepted first time.**

- organization `decisions.log` 21:40:02 and 21:40:22: the gate refused the plan twice with "names `architecture.md`,
  `flow.md`, `changelog.md` but not what you read in it", for a `Read:` line that says `FLOW.md (trace 13)`. The
  agent then read `gate-understanding.py` itself to work out the rule.
- Cause: `SECTION_CLAIM` wanted a dash, colon or `§` between the document name and the section, and Qwen writes
  the section in brackets. Of 61 `Read:` lines naming a document in the saved chats, 3 use brackets, 35 a dash or colon.
- `gate-understanding.py`: `SECTION_CLAIM` also accepts a bracket holding something — `(trace 13)`, `(Controls, events)`.
  `()` is still no claim, and `Read: ARCHITECTURE.md and FLOW.md` is still refused.
- Proved under both agents, since one kit serves Cursor and Qwen Code: three checks under Cursor and one through
  `qwen-adapter.py`; 2 fail on `.137` (the bracketed `Read:` line under Cursor, and under Qwen).

## 2026-11-25.137

**Qwen Code meets the same gates as Cursor, through one adapter.**

- development's `QWEN.md` (three `@` imports) let Qwen read the documents, and nothing refused it a code edit with
  no plan. Measured in `/tmp` with Qwen 0.29.7: it reads `QWEN.md` only at the top level, or the files named in
  `.qwen/settings.json` `context.fileName`; its hooks are Claude-style (`PreToolUse`, `edit`, `run_shell_command`,
  `session_id`, a 0-based read `offset`), and `permissionDecision: deny` blocks the tool with the reason.
- New `qwen-adapter.py`, the one hook Qwen runs: it turns each Qwen event into the Cursor event and payload the
  kit already reads, runs exactly the `.cursor/hooks.json` entries for it, honours `failClosed`, and answers in
  Qwen's form. No other hook changed; `allow` is never sent, so Qwen's own permission prompt stays.
- `install.sh` merges `.qwen/settings.json`: the adapter on six events, and `context.fileName` = the two rules
  Cursor always loads. Qwen runs a project's hooks only after the reader approves them once in an interactive
  `qwen`; the block is the same every release, so it is asked once.
- `guard-hooks.py` refuses a tool edit of `.qwen/settings.json` and asks about a shell write into `.qwen/` —
  rewriting it would switch the kit off for Qwen.
- Live, real Qwen in `/tmp`: a code edit with no approval refused with the gate's text; after the reader typed
  `approve`, Qwen set the line and the edit went through; a jump to line 9 of a document refused. Building it found
  one gap: the read gate never ran, because the read event carried no tool name for its `Read` matcher.
- Suite: 17 new checks; 15 fail on `.136`; 555 passed, 0 failed.

## 2026-11-25.136

**A reply that only mentions the approval word is not a plan, and a shell command that fails is still journaled.**

- projectHook `decisions.log` 15:02:35: the `.135` release report said "two kinds of change that used to make you
  type `approve` again no longer do" — `asks_for_approve` read it as a plan, so a limits note went back for a reply
  that proposed nothing, and its 216 words escaped the 180 line. `nudge-reply.py`: `PLAN_REPLY` does not count the
  phrase right after a `DESCRIBED_BY` word (you, to, they, user, reader, can, had). Of 574 saved replies holding it,
  29 matched only that way, all descriptions; the other 545 still match.
- Probe on 2026-12-09: `rg` with no match exits 1, and no `Shell` line reached `reads.log`; the same command ending
  `; true` did. Cursor sends `postToolUseFailure` for it, which no hook heard, so `Searched: x → nothing` by `rg`
  could not pass, and a failing command that wrote code was never measured. `install.sh` registers
  `read-journal.py` on `postToolUseFailure` for `Shell`; a refused command (`permission_denied`) is skipped, and no
  note is handed over there because Cursor reads no answer to that event.
- Suite: 3 new checks; all 3 fail on `.135`.

## 2026-11-25.135

**A pasted text no longer approves a plan; test results under a heading and an Edge case away from its arrow no
longer cost a second `approve`.**

- organization `decisions.log` 05:04:32: vega's 924-character paste of the bot's five questions held "an approved
  work order release" and set the approval. Four projects held five such messages (924, 1,078 ×3, 2,018
  characters); every real approval on record is 23–174. `remember-prompt.py`: the approval word now meets the
  300-character limit the refusal words already had, renamed `SHORT_MESSAGE_MAX_CHARS`; a longer one is logged
  `not set:` and still starts a turn.
- organization 04:45:43 "The plan … changed after you approved it": the agent wrote its results under
  `### Tested (2026-12-09-275)`, a heading with no colon, so `EVIDENCE_LINE` read it as plan.
  `gate-understanding.py`: `EVIDENCE_HEADING` — a heading named after an evidence field — is evidence too.
- organization 04:46:38: `` `Undo` under the newest change → drawing back `` was "an Edge line that names no case";
  the agent reworded four lines and the reader typed `approve` again. `gate-release.py`: `edge_cases()` keeps the
  cases against an arrow and, when there are none, takes the line's first backticked words.
- Suite: 5 new checks; 4 fail on `.134` (long paste approved, heading changed the plan, far case not named, far
  case tested by name still refused). Live: a 995-character paste → `not set:`, then `approve` → `set:`.

## 2026-11-25.134

**A field with a label in brackets — `- Read (2nd): …` — is that field, so correcting it no longer voids `approve`.**

- organization `decisions.log` 00:23:56: "The plan … changed after you approved it" — chat 194fc28c had only
  rewritten its `Read:` and `Read (2nd):` lines. `EVIDENCE_LINE` and `field_pairs()` needed the colon right after the
  name, so the labelled line was plan, not evidence, and the reader typed `approve` again at 00:24.
- The saved chats hold 13 labelled fields: `Read (code)`, `Docs (2nd)` ×2, `Read (2nd)`, `Read (date)`,
  `Searched (earlier)`, `Tested (wrap fix)`, `Log (after deploy)`, `Security (added)`, `Security (2)`, `Reused (2)`,
  `Traces (12 modules)`.
- `hookkit.FIELD_LABEL`, one pattern, used by `field_pairs`, `TRACES_LINE`, `EVIDENCE_LINE`, `PLAN_FIELD_NAMED`
  and the three `Approved` patterns. The last three are widened in the same change because `field_pairs` now reads
  `Approved (by me): yes` as approval; both guards refuse it.
- Suite: 6 new checks; 3 fail on `.133` (`Approved (by me): yes` by edit allowed, `Traces (12 modules):` not
  read, `Read (2nd):` corrected → plan changed).

## 2026-11-25.133

**A plan is written from the design documents: writing its lines is refused until they are opened that turn.**

- The reader, after an organization chat built its Plan B plan by reading code only: "the hook need to force".
  organization `decisions.log`: `approve` at 23:31:57 on a plan whose `Read:` named only code files; the first code
  edit at 23:33:55 refused for unopened `architecture.md`, `flow.md`, `changelog.md`; at 23:34:45 the plan had
  changed and needed a second `approve`. The check existed but ran only on code — `WORKFLOW.md` was exempt.
- The reader picked B (block the plan write) over A (a private note after the reply, which the reader still sees).
- `gate-understanding.py`: a write to the state file that adds or changes `Reused:`, `New because:`, `Security:`,
  `Cause:`, `Edge:`, `Depends:` or `Traces:` is refused while a document the code gate asks for is unopened this
  turn. The test sits before the `.md` exemption — found while building: placed at the state-file exemption, it was
  never reached. A shell command naming the state file with one of those fields and a write meets the same check.
  The code gate's unopened-documents list became `unopened_documents()`, used by both.
- Free: `Asked:`, `Limits:`, evidence lines, deleting lines, a project with no design documents, no journal.
- Suite: 10 new checks; 2 fail on `.132` (a plan line by edit, and by shell, with no document opened).

## 2026-11-25.132

**A fix must name its cause and what showed it, and it ships only with a test that failed before the fix.**

- The reader asked how to strengthen the hooks, and picked C: "cause first" and "test first" together. The plan
  gate asked for `Security:`, `Edge:`, `Depends:` and `Traces:`, but nothing about why a fault happens, and the
  release gate took any `Tested:` result. So a guessed fix, or one never shown failing, passed every check. The
  same day an organization chat answered from a stale design note without opening the code.
- Plan gate: a code edit is refused until the plan has `Cause: <why> — shown by <log line or command>` or
  `Cause: none because …`; a cause with no `shown by` is refused too. Read with `hookkit.state_fields`:
  `plan_line_stated()` is a substring test and finds `cause:` inside `New because:`, which was found while building
  this and is why the plan was approved twice.
- Release gate: `unproven_fix()` — a plan with a real cause needs a `Tested:` line of this task holding both
  `before:` and `after:`, e.g. `` Tested: `rounding` -> before: FAIL; after: PASS ``. The `### Last release` block
  does not count. It runs for `svn.py commit` too.
- Any project halfway through a plan gets one refusal until its agent adds `Cause:` and the reader approves again.
- Not built: judging whether the cause is right — that reads words to infer meaning.
- Suite: 7 new checks; 4 fail on `.131` (no Cause line, a cause with no `shown by`, a cause with no before/after, a
  before/after only in the last release), and the 2 "allowed" ones and the before/after "asked" one pass on both.

## 2026-11-25.131

**When a reply has no TLDR, the AI is shown the line it opened with, and two rules no longer push another line first.**

- Measured on 2026-12-07 across 9 projects, 286 replies since Dec 6 counted the checker's way: 23 had no TLDR,
  11 of them in organization; chat 8071bb10 missed 9 of 13 after 19:00, each one logged.
- Cause one: 17 of the 23 opened with a summary sentence and no label ("The plan is written…", "I found the
  cause…"). The note said only "does not start with TLDR"; the next reply missed again 6 of 19 times, against 15
  of 242 after a good reply. `nudge-reply.py` now quotes the opening's first eight words and says to put
  "TLDR: " before that sentence.
- Cause two: 6 of the 23 opened with a line another rule asks for — "Stopping X. Starting Y." (4) or "Released:"
  (2). `rules.mdc` "A topic change" puts that line in the first progress note; "After a release" says the reply
  still opens with TLDR and the block goes at the end.
- Not built: judging whether the opening sentence is a good TLDR — that reads words to infer meaning.
- Suite: a reply opening "The plan is written: in requests…" → the note quotes eight words; the setup-warning case
  quotes the line after the warning. Both fail on `.130`.

## 2026-11-25.130

**When the AI offers one thing to type, it must check your limits first, and an option you turned down stays out.**

- Measured in firewall on 2026-12-07: the reader said "just save the list" at 17:28; the replies at 17:30, 17:35
  and 17:36 still ended "say `remove byteplus`", until the reader asked "why you always ask me remove byteplus?".
  The limit was written only at 17:43.
- Root cause: `proposal_gaps()` saw a proposal only in two lettered options or a `type approve`. One phrase to
  type under `What you do next:` was never checked. Of 1,045 December replies, 119 ended with such an offer, 79 of
  them with WORKFLOW.md not opened that turn.
- `nudge-reply.py`: `offers_a_phrase()` — a backticked or quoted phrase after `say`/`type` under
  `What you do next:`, not a single letter or `approve`, not inside a code block or a quote of an offer — is a
  proposal. Both limits notes now add: an option the reader turned down is a limit — write it, do not offer it again.
- `rules.mdc` "Goal and limits": the reader's "no" or "just X" is a limit written that turn, and what it rules out
  is never offered again, not even as one line to type.
- Not built: comparing the offered words with the `Limits:` text. That reads words to infer intent, the kind of
  guard this kit deletes ("Delete rather than sharpen" in `AGENTS.md`).
- Suite: offer, WORKFLOW.md not opened → note (backticks or quotes); opened with limits → none; `type B`, a fenced
  or quoted offer, a plain answer → none. Live: the real firewall replies at 17:30, 17:35, 17:36 → note each.

## 2026-11-25.129

**After you approve, the AI is reminded while it works that the job ends with the SVN commit and the deploy.**

- Measured on 2026-12-07 across 8 projects: 163 December turns with `approve` and code. 37 asked `approve` again
  (plan changed), 119 committed in the same turn, 7 did not: 5 for a reason (a secret from the reader, a planned
  split, a choice), and 2 in organization truly stopped — today's ending "say `svn` when you want it committed".
- The log of today's case: approve 17:57, code done, no release attempt; at 18:01, after the reader asked "have you
  deploy and release?", the release gate refused once for SVN, and r160 shipped at 18:02. The commit was already
  forced once a release starts — what was missing is anything telling the AI to start it.
- `read-journal.py`: the first product-code edit in an approved project gets the reminder as `additional_context`,
  once per turn, before the reply — not a note after it. It allows stopping only for something only the reader
  can give.
- Dropped from the plan the reader picked: an install check that `AGENTS.md` names the commit. It would not have
  changed today; the gate already names it.
- Suite: approved code edit → told once; second edit → not again; unapproved code or a document edit → nothing.

## 2026-11-25.128

**Every AI now has one finished short reply to copy, and a plan asking for `approve` is held to 250 words.**

- Measured on 2026-12-07 across 8 projects, 1,022 final replies since Dec 1: the average ran 180–294 words against
  an aim of 150; after an over-long reply the next was still over-long 229 of 306 times; firewall left out the
  Example on line 2 in 65 of 139 replies. The private note was arriving and changing little.
- Cause one: the rules described the shape and never showed one. `rules.mdc` "The shape" now opens with a model
  reply — a person doing one thing and what they see — and the word note points at it.
- Cause two: `.100` let a plan run to the 70-line cap. 326 plan replies: median 214 words, 130 over 250, the
  longest 914 (firewall, today). `PLAN_MAX_WORDS = 250`; the whole plan is already in `WORKFLOW.md`.
- The `Risk:` line is only for a risk the change cannot cover — the reader: "dont always tell me risk if you
  solution doesnt covers it". Any other gap is fixed, not listed.
- Left open, on purpose: the first long reply is still shown before the note reaches the AI. Only a visible redo
  closes that, and the reader ruled it out in `.122`.
- Suite: the two "a 300-word plan passes" checks now expect a note; a 230-word plan passes.

## 2026-11-25.127

**A harmless command that only mentions the approval line is now a question for you, not a refusal.**

- Measured on 2026-12-06: a read-only count of `decisions.log` — `cat … | awk … | python3 -c '<regex holding the
  field>'` — was refused as "the agent setting `Approved: yes`", twice in one session. 32 refusals with that message
  across 8 projects; how many were false is unknown (the log keeps the reason, not the command).
- Cause: the field plus any inline program (`python3 -c`, `awk`, `lua -e`, `php -r`…) was refused because the text
  cannot show a read from a write. That case is now `ask`. Every visible write shape — `sed -i` to yes, `>>`,
  `.write(`, a variable, `$(…)`, `chr()` — is still refused.
- **The first fix was half of it, found by the live retry:** still refused, because the field-plus-variable rule read
  the program's own `n=…` as a shell `W=yes`. That rule now applies only to a command with no inline program;
  `W=yes; sed … $W` stays refused.
- Why it is safe: a code edit is unlocked by the plan fingerprint `spend_approval()` keeps, written only on the
  reader's typed `approve`, in a file the agent cannot touch — not by the line alone.
- Suite: lua/php/awk checks now expect `ask`; added a read-only python scan (`ask`) and a python write (`deny`).

## 2026-11-25.126

**When you ask to prove something, the AI runs only the small checks that match — not the whole hundreds-of-checks suite.**

- You said 507 checks was too much for a prove. Choice A: keep the full suite for releases; for a prove ask, use
  the smallest measure (drift for “docs match”, one named suite line for one behaviour).
- Written into the rules (Evidence + Claims), the Testing section, and the blueprint’s “how a change is made”.
- Full suite still required on release, or when you ask for all checks.

## 2026-11-25.125

**Before code, the plan must name what else a change could break or lose — other callers — or say why nothing else depends on it.**

- New required plan line: `Depends: `<name>` → used by …; still ok because …` or `Depends: none because …`.
- A backticked name must be searched this turn (same proof as `Searched:`). Missing line → code refused; one
  refusal can name it with the other plan gaps.
- Rules, the blank plan template, the install prompts, the wiring docs, and the suite all require it.

## 2026-11-25.124

**After a release, the task file keeps only that release's test and log — older ones no longer pile up.**

- The wipe after a release scraped every `Tested:` / `Log:` line in the section, including lines already under
  the previous "last release" note. Measured: a second wipe left two of each under one heading.
- Now it strips that old note first (same strip the rest of the kit already uses), then keeps only this task's
  lines. The suite asserts a second wipe drops the old evidence.
- Same change: the reload-alarm unit test now puts the hooks folder on the import path, so it finds the shared
  library without relying on a leftover environment variable.

## 2026-11-25.123

**After a kit update, you are told to restart the agent or open a new chat — so the new rules actually load.**

- An open chat keeps the old rules text from when it started. Measured: the docs snapshot was rewritten four
  times while a chat still ran an older release. Hook scripts already reload each call; the rules do not.
- A successful install that changes the kit version prints a loud reload line and leaves a marker. The next
  message turns that into a note the AI must pass on once: restart the agent or open a new chat.
- Same-version force stays quiet. The decision log still never stores markdown bodies — short lines only, last
  2000 kept; the docs snapshot rewrites only when its text changed.

## 2026-11-25.122

**The redo chat message is gone everywhere. Answers stay short, spoken, with an example and hard words
explained.**

- You chose hide ("A"): the "Your last reply broke the replying rules" message no longer appears — not here, not
  in any other project. A broken answer is a private note the AI sees; you never do.
- The reply rules say it out loud again: short and clear like a person talking; always a scenario/example; one
  hard word at most, with everyday meaning beside it (Word Wise).
- "Fix yourself first" stays in this folder's notes for the AI; the reader still never sees the correction.

## 2026-11-25.121

**The redo message and "fix yourself first" stay in projectHook only — every other project is quiet again.**

- `.120` put both into files every project receives. Measured: within a minute of install, newbot's reader got
  a "Your last reply broke the replying rules" message for a long answer.
- Now a redo is sent only in this folder (`ARCHITECTURE.md` names `hookkit.py` — the same test the kit already
  uses for its own release checks). Everywhere else a broken answer is a private note the reader never sees.
- An unsent note about a document printed unsearched goes into that private note in a project; only here does
  it join the one redo message.
- "Fix yourself first" and "test with a real example" live in this folder's `AGENTS.md` only, so they are never
  copied into another project. The shared rules say a broken answer gets a private note, and mention the redo
  for this folder alone.

## 2026-11-25.120

**The AI's answers are said out loud, a broken one is redone at once, and a hole it finds in its own work is
fixed first.**

- The first two lines of an answer — TLDR and Example — may hold no file, path, function or single tech word in
  backticks. Measured with exactly that test: 2,285 of 7,133 saved answers broke it.
- An answer that breaks a reply rule is redone straight away — the reader's choice ("B"). You see a second,
  fixed answer. Only one: a redo that still breaks a rule gets the private note the kit used before.
- Fixed while building, under the new rule "fix yourself first": `.119`'s follow-up message was taken for
  something the reader typed, and wiped the AI's record of what it had already read that turn. Every follow-up
  now opens with the words the kit knows are its own.
- Fixed: `.119`'s Risk — a project printing a **neighbour** project's document unsearched got no note. Now it
  does.
- The rules said the hard-word rule was "enforced" while nothing checked it. Now the code-word half is checked;
  the everyday-hard-word half says plainly it is the AI's job.
- New rules: fix your own issue first, in the same turn, never ship it as a Risk; every release is tested with
  one real example — a person doing one thing, and what they saw.

## 2026-11-25.119

**A shell command can no longer jump into a document either — awk, head | tail and Python included.**

- `.118` checked `sed -n` only. In the saved chats, 10 jumps went through `awk 'NR>=…'` and about 19 through
  `head … | tail`; Python could do it in a way no pattern lists. Each extra form would be one more patch.
- Now a shell command is judged by the documents it **names**, not by how it picks lines: each part of a command
  (split at `&&`, `||`, `;`, `|`, newline) that names an existing `.cursor/docs/*.md` — a wildcard included — is
  refused until this turn searched or read that file. A search (`rg`, `grep`) is always allowed: it is how a
  document is found. Measured cost: of 1,152 past commands naming a document, 575 would have needed one search
  first.
- A document reached **without** its name (a path built in code) is caught from the output: 3 or more lines of
  it in a row, starting past line 1, with no search first, → the AI is told at its next tool call to search the
  heading and correct what it took from them; logged as `read: shell showed <doc> from line N`.
- If the AI answered before that note reached it, one follow-up message is sent — the reader's choice ("B"), the
  only note that appears in the chat; every other note stays private.
- After updating, a new hook entry is added; restart the agent if shell output is not checked.

## 2026-11-25.118

**The AI can no longer open a document at a remembered line: it must search the heading (or read the file) in
that turn first.**

- Measured in every saved chat: 953 reads of a project document started at a line, and 314 had no search or read
  of that file earlier in the turn; 271 more jumps went through `sed -n`. `.115` put "search the heading" in the
  rules, and 8 of the next 23 jumps still skipped it. A rule fades; a check at the read does not.
- Cursor tells a hook which file a read opened, never the line (its agent code passes `{file_path}` only, in all
  seven installed builds) — what `.115` said. But it calls `beforeReadFile` after the read with the text that came
  back, and obeys a refusal. The hook finds that text in the file, which gives the line.
- Refused: a read or `sed -n` starting past line 1 of `.cursor/docs/*.md`, unless this turn searched or read that
  file — and not edited it since, because an edit moves the lines. Reading from the top is always allowed.
- Proved live: a jump to line 40 of a `FLOW.md` with no search was refused; after a `Grep` of its heading, the
  read at the line the search showed went through.
- Not covered: a jump by another command (`awk`, `python`); text the hook cannot find in the file is allowed
  and logged as `read: cannot place`.
- After updating, a new hook entry is added; restart the agent if reads are not checked.

## 2026-11-25.117

**The AI states as fact only what it checked in that turn, and does only what you approved.**

- Principle 3 gains two sentences: a fact comes from a command, a read or a search in this turn, and anything
  else is said as `unknown` or `my guess`, once; work beyond the approved plan is a new plan.
- Measured in `decisions.log`: the reply checker caught 15 replies claiming a check no tool call backed
  (projectHook 12, firewall 2, organization 1). It looks only for words like "verified" and "passed", so how
  often a cause or a number is stated with nothing behind it is unknown. That is why this is a rule, not a hook.
- Text only; nothing new refuses. The evidence is in `principles.mdc` § 3.

## 2026-11-25.116

**Code needs your `approve`, and nothing else gets past that: the hooks' own record decides, not a line the AI
writes.**

- Found by a line-by-line review on 2026-12-06 and measured in a throwaway `/tmp` copy of `.115`: code went through
  with no `approve` when the `Approved:` line was deleted or left blank, when the AI replaced `d: no` with `d: yes`
  (no field name in the new text, so the old check missed it), after you typed `stop` once your approve had been
  used, and for any page under a `templates/` folder (an exemption with no test and no reason written anywhere).
- The cause was two sources for one approval: the line the AI writes, and the record the hooks keep when your word
  is used. Now the record decides. A missing or blank line is not approved; the self-approval check reads the file
  as the edit would leave it; and in a chat, no record means no approval. `stop`, `cancel` or `not approved` now
  also deletes the record your word made in that chat.
- Only those three words cancel, as `rules.mdc` always said. "I don't understand step 2" cleared an unused approve
  before; firewall's two cancels were both `do not`.
- Each chat keeps its own record of what it read. Cursor sends every hook the chat's ID (its hooks reference); the
  journal tags each line with it, so a message in one chat no longer wipes another chat's reads, and one chat's
  reads or reply note no longer count for another. Chat lifetimes overlapped in four projects.
- Without a chat ID (an older Cursor) approval and the journal behave as before.
- After updating, a project in the middle of a task asks for `approve` once more.
- Tested: the suite on a `/tmp` copy → 467 passed, 0 failed; `.115` with the new tests → each of the seven gap
  checks fails (refused edits allowed, the approve cleared, the journal shared); live, with a check that a
  `templates/` page is still written once approved → 468 passed, 0 failed; the live journal's lines carry this
  chat's ID.

## 2026-11-25.115

**The rules no longer promise the AI a copy that is always current, and say how to reach a section.**

- Measured: a chat keeps the copy of the documents it started with. The copy was rewritten four times between
  00:24 and 00:40 and said release `.114`; an open chat still had `.113`. `.113`'s "not yet measured" is answered.
- Measured in every saved chat, against each drawing as SVN held it that day: of 365 jumps to a line in a design
  document, 159 had no search of it that turn — the line number came from memory while the file may have moved.
- So the rules and the copy's own head now say: in a long chat take the plan from `WORKFLOW.md` opened this turn,
  and reach a section by searching its heading, never by a remembered line number. Text only; nothing new refuses.
- Not built: line numbers in the copied index. An open chat would keep them as old as a remembered one.
- Not built: logging where each read lands. Cursor tells a hook only the file a `Read` opened, never the lines.

## 2026-11-25.114

**When the AI's plan is missing several lines, one refusal now names them all.**

- Measured in every saved chat: each missing plan line (`Read:`, `Searched:`, `Docs:`, `Reused:`, `Security:`,
  `Edge:`, `Traces:`) was refused on its own, so the AI fixed one, retried, and met the next. 66 code edits took 3
  to 7 tries.
- 115 of the 121 edits retried after a refusal were byte-identical, but 2 of the other 6 were real catches (a
  secret web address kept out of a log, a duplicate setting reused), so every check stays, with the same test.
- Unchanged: the approval refusals, the plan-changed refusal and the hook guard still refuse on their own.

## 2026-11-25.113

**The project's instructions are in front of the AI on every message, whether or not it opens a file.**

- Measured tonight: `.112`'s note ("you answered without opening a document") fired 5 times in `sandbox` and
  changed nothing. A note reaches the AI only when it next runs a tool, and a chat answer runs none — two notes
  were still undelivered at 22:20.
- Cursor's own docs: no hook runs before a reply, and a file named in a rule is only a pointer. What Cursor always
  loads is a rule's text. So before every message the kit now writes `.cursor/rules/project-docs.mdc` holding the
  whole `AGENTS.md`, the current plan, the design document's Contents and FLOW.md's list of traces.
- Whole design documents are not copied — organization's is 46,216 words. Each part is cut at 2,000 words, and the
  lists tell the AI which section to open.
- Removed: `.112`'s "no document opened" note. Kept: the notes for "what changed / how / why" questions.
- The file changes with every plan, so it is kept out of SVN; `svn.py commit` now sets the ignore list itself, so
  projects checked out earlier are covered too.
- After you update: **reload each project's window once** (Cmd/Ctrl+Shift+P → `Developer: Reload Window`).
  Measured in sandbox: before the reload a new chat did not have the rule; after it, a new chat gave the task,
  phase, release and next step exactly, with no file opened. Not yet measured: whether a later change to the plan
  reaches a window without another reload.

## 2026-11-25.112

**Every real reply must come from the project's documents, whatever words you use. A setup warning is no longer
repeated after setup is done.**

- Measured in `sandbox` (2026-12-05): you asked "how it work?" and "why we cannot build something like Turnstile?".
  The doc checks only knew fixed phrases ("how does … work", "why does …"), so neither matched, and the reply was
  written with no file opened at all. Nothing made an agent open `AGENTS.md` either: the kit assumed Cursor loads
  it, which stopped being true when the documents moved into `.cursor/docs/` (checked on all 8 projects).
- Now any reply longer than a short "ok" (more than 3 lines, or lettered choices) from a turn that opened no file in
  the project's `.cursor/docs/` gets a private note: open `AGENTS.md`, then the document for the question. The check
  looks at what was opened, not at your words. Opening another project's docs, or `cat` in the shell, does not count.
- Measured in the same chat: set up at 13:10, yet at 20:11 every reply still opened with five `⚠ SETUP NOT FINISHED`
  lines, because the chat's starting message said "until they are fixed" and nothing ever said they were. The
  starting message now says to repeat them only while `install.sh --check` still prints them, and a reply that
  shows them after setup is done gets a note to drop them.
- Tests: the old code fails all three new ones (450 passed, 3 failed); the new code passes 453.
- After you update: answers can take a moment longer, because the agent opens a document first.

## 2026-11-25.111

**Quoting the approve phrase no longer counts as asking for approve.**

- Measured: two replies that described `.110` quoted "My pick: then type approve" and were treated as plans, so
  the agent got a note asking for your limits on a reply that proposed nothing.
- The reply check now ignores text inside quote marks before deciding a reply asks you to type `approve`. Of 374
  real replies holding the phrase, only those two changed. The same quote also no longer lets a long reply skip
  the 180-word note.
- No change for you after updating.

## 2026-11-25.110

**The agent writes your goal and limits before it proposes, and its pick names an option.**

- Measured in `sandbox`: about 45 of 97 messages went on one ask. You gave the limits one at a time (no cookie,
  no login, no Turnstile, no parent); none was written down, so each reply broke an earlier one. Every kit check
  fired only on a code edit, so a discussion had none.
- A reply that offers options or asks you to type `approve` now needs a `Limits:` line under
  `## What I understood` in WORKFLOW.md, and WORKFLOW.md opened that turn. Otherwise the agent gets a private note.
- Options written `A)`, `D1)` or `- **N1)**` are now seen as choices (before: 47 of 84 real choice replies), and
  `My pick:` must name one of them — "My pick: then type approve" no longer passes.
- `rules.mdc`: lead with the best answer that fits every limit; when none fits, say which limit blocks it.
- After you update: a new limit you give after `approve` changes the plan, so you approve again.

## 2026-11-25.109

**A pasted log no longer counts as a question.**

- Measured on 11,135 real messages: 6 "you asked what changed / why" hits were pastes — server logs, a curl
  session, a long text to convert — with "root cause" or "why … never" deep inside. The doc-open note now judges
  only the reader's first 300 characters. Every real question was kept.
- New tests: a pasted log gets no note; a project with no `ARCHITECTURE.md` gets no Architecture note. The old
  code fails the pasted-log test.
- No change for you after updating.

## 2026-11-25.108

**Why / bug / “what is the kit” answers must open Architecture — talk without the docs gets a nudge.**

- Measured: history asks already needed `CHANGELOG.md`, wiring asks needed `FLOW.md`, but “why sandbox doesnt
  checkout svn”, “check bug”, and “why this happen” matched neither — so the reply could skip every design
  document and still pass.
- `nudge-reply.py` now treats why / root cause / what went wrong / what the kit is or must not break as an
  Architecture ask, and “why … doesn't / never” as a Flow ask too. Same after-reply nudge (cannot unsend).
- `rules.mdc` matches the AGENTS.md table. `hi` stays free.
- After you update: a why-ask answered with no Architecture open gets a private note to open it and correct.

## 2026-11-25.107

**A project's install check no longer dies on the kit's changelog — so SVN setup can be seen again.**

- Measured in `sandbox`: `svn.conf` was filled and the working copy existed, but `install.sh --check` printed
  `Release 2026-11-25.106 has no entry in CHANGELOG.md` and exited before STEP 4. Bot, firewall, diagram and
  organization failed the same way. The installer treated "this folder has a CHANGELOG" as "this is the kit" —
  every project has that file from the template.
- The check now runs only where `ARCHITECTURE.md` names `hookkit.py` (same test the stamp check already used).
- `verify.sh` covers an installed project's `--check` with its own ledger and no kit stamp.
- After you update: in a project chat, `install.sh --check` should reach the real STEP lines again (or say
  every step is done).

## 2026-11-25.106

**Two false stops gone, and the kit's release now comes before its deploy.**

- Deleting an old `### Last release` note no longer counts as "the plan changed after you approved it". Those
  notes were part of the plan's hash; now they are left out, as the rest of the gate already did.
- A script's text inside a heredoc (`python3 - <<'PY'` … `PY`) is no longer read as a restart because it says
  "start". A line there still counts when it names `systemctl` or `service`, so `bash <<EOF` with a restart
  inside is checked as before.
- The kit's own release steps (`AGENTS.md`) now commit to SVN before installing into the other projects.
  Measured: `.105` reached six projects before its commit.
- After you update: if your agent's plan was approved before the update, type `approve` once more.

## 2026-11-25.105

**Fewer stops after you approve, shorter rules, and documents that say how things work today.** You asked for a
neutral look at everything. Over six projects' logs, most refusals were paperwork, not code. Now:
- Typing `approve` no longer wipes the AI's record of what it read and searched. 88 of 108 "not opened / not
  searched this turn" refusals came within five minutes of an approve, and made the AI read it all again.
- The rules every AI loads each turn are about half as long (3,024 → 1,428 words). Every rule stays; the stories
  behind them moved to `principles.mdc`, which the AI reads when a rule needs justifying.
- `ARCHITECTURE.md` and `FLOW.md` describe the kit as it is now. The "since release N" notes are gone (49 of
  them); this changelog keeps the history.
- The kit's own task file keeps only the last release record, as the reset does in every project.

## 2026-11-25.104

**A computer with nothing to restart now releases, and rule corrections stop showing up in your chat.**
- On a Mac, or a site served straight from its files, there is no service to restart, so nothing was ever
  released. There, the `svn.py commit` that carries code is the release: the same checks, then Cursor asks you,
  then the release is written down. Servers with a service are unchanged — the restart is still the release.
- When the AI breaks a reply rule, the correction goes to the AI at its next step. You no longer see
  "Your last reply broke the replying rules …" as a message from you, twice in a row.
- airouter's `openapi` and `ai-watcher` restarts are now checked. Their names match no folder, so the kit now
  looks at where the service file lives and which folder it runs from.
- `Update Architecture` no longer lists each night's dated backup folder once its parent is described
  ([issue #1](https://github.com/nicholasykp88/projecthook/issues/1)).
- Three wrong refusals are gone: a plan written next to the `(not written yet)` line, a `Read:` line quoting
  `<img>`, and "I checked" after a search. A test result like "0 failed" still needs a command run.
- The rules now say documents need the plan lines, and only code needs `approve`.

## 2026-11-25.103

**A fresh install no longer looks broken.** Installing into a new folder used to end with `ERROR STEP 2`, "not
armed yet" and "run this install again" — the normal state, said like a failure, with advice out of date since
`.101`. Now it ends with:

    Installed. One step left:
      Open <your folder> in Cursor and send any message in its chat.

A real problem, like a web server that would let anyone download `.cursor/`, is still an `ERROR`.

## 2026-11-25.102

**Your own notes go into the architecture, `Update Architecture` fills what was left out, and replies have a shape.**
- Generate now reads the notes a project already has (its own `.md` files and each `README.md`) and carries their
  facts into the design document, saying which note each came from. Passwords and keys stay out.
- Type `Update Architecture` any time. The AI runs a list of what the documents never mention — one line per
  folder — and fills it in, 20 at a time. In organization it found `static/events.js` and ten page templates;
  in newbot, `mcp/stealth_init.js`. Backups and bundled libraries only need one line saying "not ours".
  Nothing is blocked by the list.
- Replies follow a fixed shape: TLDR in 2 sentences, an example, at most 4 short lines, a risk, next steps. The aim
  stays 150 words, but a reply is only sent back past 180. Since `.101`, every miss was 165–214 words, and each
  cost you a whole extra turn.

## 2026-11-25.101

**A fresh install wakes up on the first message, and the length check stops counting the AI's thinking.**
In airouter the kit was installed from the terminal of a chat already open. That chat never "started", so no
documents were written and every hook stayed silent — no instructions at all. Now:
- The first message you send writes the missing documents, the same as a new chat does. Nothing is overwritten.
- The word count reads the reply Cursor hands over. Before, it read a saved copy that also held the AI's private
  notes: a 120-word reply was sent back as 175 words. A `reply source` line in the log shows both counts.

## 2026-11-25.100

**Replies sound like a person talking.** You said the explanations read like a report. The rules now tell every AI
to say it out loud: short sentences, everyday words, at most 150 words outside code blocks. A longer reply is sent
back once to be shortened. A plan that asks you to type `approve` may run longer, so you still see it all.
In organization the median reply was 236 words; 235 of 396 past replies would have been sent back.

## 2026-11-25.99

**Each plan names the features it touches, and the release checks their file lists.** Until now a changed file
passed when it was listed under *any* feature in FLOW.md. In organization the chat files sat under trace 16b, so
trace 1 "Send a chat message" never got a list (4 of 20 traces had one). Now:
- The plan has a `Traces:` line, e.g. `Traces: 1, 16b`, or `Traces: none because <reason>`. Code edits wait for it.
- A release is refused until every changed code file is in the `Involved:` line of one of those traces, or when a
  named trace number is not in FLOW.md.
- After updating, a plan written before this release needs the line added and one more `approve`.

## 2026-11-25.98

**Plainer replies, checked where it can be measured.** You asked why the AI cannot give a simple example. The
rules asked for the reader's words, but nothing checked them. Now:
- After you write "dont understand", "simple", "explain" or "give me the example", the next reply must be at most
  15 lines with no code names. In organization, 6 of 8 such replies ran 17–73 lines or named code like
  `_room_identity()`, and you had to ask again.
- The `Risk:` line may not name functions, files or paths (7 of 447 organization replies did). Group names you
  see, like `cust123_sourcing`, still pass.
- `Example (today):` right after TLDR no longer gets a false nudge; any line starting with "Example" counts.
- The automatic-feedback idea is in the new Backlog section of `AGENTS.md`.

## 2026-11-25.97

**Test release, no code change.** Published so that a project on `.96` sees its agent told of the newer kit
right after the restart, and end its reply with `- type update projecthook` without a correction turn.

## 2026-11-25.96

**No more correction turn for the newer-kit note.** In organization release 227 the agent learned of the note only
from the reply check, after replying, so you saw "Your last reply broke the replying rules…" every time. Now the
agent is told right after the restart, once, and ends its reply with `- type update projecthook` by itself. The
reply check stays as a backstop.

## 2026-11-25.95

**Test release, no code change.** Published so that a project on `.94` sees the newer-kit note open its
"Restart?" question, and the reply check ask its agent to pass it on.

## 2026-11-25.94

**The agent now passes the newer-kit note on.** In organization release 226 the note opened the question, but
the agent's reply ended "nothing — it is finished": `.92` asked it in the hook's answer, which an allowed restart
never shows the agent. Now the release records the note, and the reply check asks the agent to add
`- type update projecthook` under "What you do next:" when it did not.

## 2026-11-25.93

**Test release, no code change.** Published so that a project on `.92` sees the newer-kit note open its
"Restart?" question, and its agent repeat it under "What you do next:".

## 2026-11-25.92

**The newer-kit note is now seen.** In organization the note was the last sentence of the "Restart?" question;
it was allowed in 8 seconds and the agent's reply never mentioned it. The note now opens the question, and the
agent is told to add `- Kit … GitHub has … — type update projecthook` under "What you do next:".
**New projects list `Involved:` files too.** The first-session task and PROMPT B (new, empty project) now ask
each FLOW trace to end with an `Involved:` line, as PROMPT A and the FLOW template already did.

## 2026-11-25.91

**No more false "restart the agent" after an update.** The installer printed "hooks.json: 10 updated" on every
run, even when nothing in that file changed, right beside "a changed entry … restart the agent". Organization's
agent advised a restart after `.89` and `.90`, neither of which changed an entry. It now counts an entry only when
its settings changed, so a normal update prints "0 updated". The file it writes is the same as before.

## 2026-11-25.90

**A release tells you when a newer kit is on GitHub.** The "Restart?" question now ends with
"Kit <yours>; GitHub has <newer> — type `update projecthook` after this release." when GitHub's version is newer.
It is a notice only: the release is never refused, nothing installs by itself, and a slow or missing network
adds nothing (2-second cap). Asked for people who installed the kit from GitHub and never hear of updates.

## 2026-11-25.89

**`update projecthook` is one command, check included.** The update line now ends with
`; install.sh --check <root>`, and the rule says to run it as one command. Measured: organization sent the
update and the check as two parallel calls; the check read the folder while the install was still replacing it
and had to be run again. `;` keeps the check running when the install reports an undone setup step.

## 2026-11-25.88

**A long command is no longer cut short in the turn journal.** The journal kept only the first 400 characters
of each command. In organization, `update projecthook` ran inside a longer version-checking command, so
`install.sh --force` was cut off, the reply checker said the update never ran, and the agent ran it twice. Long
search commands had the same blind spot for the `Searched:` check. The journal stays local and is emptied at
every reader message.

## 2026-11-25.87

**The Example line is checked for its place, not its words.** The reply checker still asks for `Example:` on the
line right under TLDR, but no longer demands "when", "if you" or an arrow in it. Measured: organization's clear
"Example: the next release that changes `routers/notes.py` will pass the gate, because trace 10 lists it." was
refused, and the reader called the nudge very annoying. Lettered A/B choices are checked as before.

## 2026-11-25.86

**Each feature's trace lists every file it involves.** A trace in `FLOW.md` now ends with
`Involved: auth.py (since 219), routers/chat.py (since 197), …`. A release is refused while a code file it
changed is in no trace's `Involved:` line; the file map at the top does not count. Measured: organization's
permission trace named 3 files while about 25 touch permissions. Only files changed since the last deploy are
demanded, so existing projects fill their lists as they touch each feature — no full re-read.

## 2026-11-25.85

**No more false "changed by shell" alarm after a release.** The after-command check compared against the turn's
first shell command, so code edited with the editor after `approve`, then a release that reset the plan, was
blamed on the next shell call. It now compares against the command that just ran.

**`update projecthook` runs straight away, and only when it is the whole message.** The rule now holds the exact
command and names `.cursor/docs/install-mustdo.txt`, so the agent no longer searches the disk for it. A sentence
that only mentions the phrase — or the hook's own correction quoting it — no longer triggers an update.

## 2026-11-25.84

**Simple replies pass the reply check.** An option now passes with a short name plus one plain sentence of what
happens — `A. Same groups. Mina and John both see the Sourcing chat.` The words "when" or "→" are no longer
required, so agents stop writing "When you pick it → … What happens next: …" on every option. An `Example:` line
may just set the case up when A/B options follow. Measured: organization's clearest reply was refused by `.83`.

**Rules: My pick is advice, and choices use the reader's words.** Nothing is built until the reader types the
letter (an organization agent built its own pick). When asking the reader to decide, no function or file names.

## 2026-11-25.83

**Code written through a shell script now meets the same plan gate as an editor edit.** Organization release
215 made 30 code changes with `python3 - <<PY … write_text` and 3 with the editor, and only the 3 were checked.
Now a shell command that writes a code file (a program write, `sed -i`, a redirect, `cp`/`mv` onto it) needs the
same plan, `Read:` lines and `approve`. Running a script, or copying code out as a backup, stays free.

**What the text hides is measured.** After every shell command, `read-journal.py` lists the code files changed
since the turn's first command. In a project with no approved plan the reply must name each one, and
`nudge-reply.py` asks again until it does. A file name built from pieces cannot hide from a file time.

**A reply that offers A/B choices says which one it recommends.** No `My pick:` line → the hook asks again.

## 2026-11-25.82

**Type `update projecthook` in a project's chat to update the kit there.** The AI runs the STEP 1 line from
`install-mustdo.txt` for that project, then `install.sh --check`, and reports old → new version. No terminal,
no pasting. `nudge-reply.py` asks again when the phrase was typed and no `install.sh --force` ran. Projects
on an older kit need one manual STEP 1 run first, so their rules know the phrase.

**A chat summary no longer counts as the reader's words.** After a summary, the CHANGELOG/FLOW nudges fired
on "what has been done" quoted inside it. Only text inside `<user_query>` is read now.

## 2026-11-25.81

**Example sits on the line after TLDR — like TLDR itself.** `.80` checked soft keywords anywhere; agents buried
`Example:` inside a four-question quiz and the reader still saw no clean picture. Now the next content line
after TLDR must start with `Example:` and carry when→what. Short hi/acks exempt. Lettered A/B when→what kept.
AskQuestion form widgets remain invisible to the hook.

## 2026-11-25.80

**Choices and design explanations need scenarios / one Example — enforced.** `.77` left this as prose; agents
still opened with defaults/`B`/`share` and the reader said they were confused (organization outsider-chat plan).
`nudge-reply.py` now checks shape: lettered `A.`/`B.` options each need when→what; a multi-part design settle
needs an Example with named people first. Hook cannot see AskQuestion form widgets — named limit.

## 2026-11-25.79

**History and wiring answers must open the ledger docs — enforced.** When the reader asks what changed / what
shipped / last release or deploy, `nudge-reply.py` requires a `Read`/`Grep`/`Glob` of `CHANGELOG.md` this turn.
When they ask how something works or where a click goes, it requires `FLOW.md`. `WORKFLOW.md` is current-task
state only — never history. Measured: organization agents answered from chat memory and forgot the last edit
and deploy. `hi` / `approve` stay quiet. Rules table + reply rule updated the same way.

## 2026-11-25.78

**The plan names its risky cases, and a restart waits until each is tested.** Every plan in `WORKFLOW.md` now
needs `Edge:` lines — `` Edge: `save fails` → the form keeps what was typed `` — or `Edge: none because <why>`.
Without one, code edits are refused. Before a restart, every backticked case must appear in a `Tested:` line, or
the restart is refused naming the untested case. You see the cases before you type `approve`.

**Why.** organization release 211 shipped a staff-form bug its own AI had noticed while planning ("a re-rendered
form after an error may not show Outsider as selected"). It tested 20 saves that work and none that fail; the
first real failing save stored Mina with no login. The reader picked this fix from three options.

**Limits.** A project that releases without a restart (firewall, projectHook) gets only the plan-line check.
A case nobody writes down is never checked. A plan approved before this release has no `Edge:` line: its next code
edit is refused until the line is added, and that is a changed plan, so the reader types `approve` again.

## 2026-11-25.77

**Every option and every explanation comes with a scenario.** When the AI asks you to choose, each option says
when to pick it and what happens next — e.g. "B. Only warn: you forget `svn.conf`, the restart still runs, every
reply warns until it is set". When it explains, it gives one real example. Rule 4's "numbered choices" says the
same. It is a rule in `rules.mdc`, not a hook: a hook cannot see a question form's options, and no pattern can
tell whether a sentence is a scenario.

**Why.** The reader: "when asking question and ask to choose option, need to give scenario. explaination also need
scenarios. set to rules".

## 2026-11-25.76

**A missing design document now stops code.** While the drawing (`ARCHITECTURE.md` or `AGENT_MEMORY.md`),
`FLOW.md` or `AGENTS.md` is missing from `.cursor/docs/`, every code edit is refused with the install-mustdo STEP 2
line and `Type Generate Architecture`. Writing the documents still needs no `approve`. SVN not set stays a warning
and blocks nothing.

**Why.** The reader: "if user not set up prompt. it will not able to proceed right?", then "you cant say mostly
yes. you need to make sure". `.75` refused a template and a missing index, but not a missing file — the suite's
new tests show the `.75` gate allowing code with each of the three documents removed.

**Who is affected.** On 2026-12-02 `install.sh --check` showed STEP 2 undone in bot (no `FLOW.md`), diagram and
newbot (no `ARCHITECTURE.md`, no `FLOW.md`). Their code edits wait until `Generate Architecture` is done in each
project's own window.

## 2026-11-25.75

**Every reply opens with a warning while setup is unfinished.** While an `install-mustdo.txt` step is undone —
documents, the `## Contents` index, the drift line, SVN — every AI reply starts with `⚠ SETUP NOT FINISHED:`
lines, then the TLDR. They are the same lines `install.sh --check` prints. Do the step and the line goes away.

**Why.** The reader: "user might not setup SVN or PROMPT … we need to INFORM user like the TLDR, a warning style
everytime". Measured on 2026-12-02: bot, diagram and newbot each had STEP 2 and STEP 4 undone, and only someone
running `install.sh --check` could see it.

**How.** `hookkit.mustdo_problems()` is now the one list (it was embedded in `install.sh`). `first-run.py` gives
the lines to every new chat; `nudge-reply.py` asks for a corrected reply when they are missing. SVN is judged from
files only, never the server.

**You type `Generate Architecture`; the AI does the document step.** While documents are missing, still
templates, or the design file has no complete `## Contents`, the AI starts nothing else: it asks you to type
`Generate Architecture`, then follows PROMPT A, B or C from `install-mustdo.txt` itself. Code is refused until
the index is complete; writing the documents needs no `approve` meanwhile. For SVN, give the AI the url, username
and password or pem path in chat; it writes `.cursor/svn.conf` and runs `svn.py check` and `checkout`. A password
typed in chat stays in the chat history; a pem path does not.

**Why.** The reader: "you already have install-mustdo.txt and you found out user not set up prompt. Warning and
cannot proceed. ask user … type Generate Architecture", and for SVN "user can provide info and ai set it".

**A code edit needs a `Searched:` line.** Rule 8, "search before you write", was prose. Now `WORKFLOW.md` must say
`Searched:` `` `<term>` `` → where it was found (or → nothing else), and a `Grep` or `rg`/`grep` this turn must
have looked for that term. `read-journal.py` records each `Grep` pattern as its own `Search` line for this.

**Why.** `.74` added the index to the template and the check, and missed two other copies of the same
instructions — `install-mustdo.txt`'s prompts and `first-run.py`'s study task — until the reader asked. One
search for the words being changed finds every copy.

**The index reaches every set of instructions.** PROMPT A and B write `## Contents` last and never delete it; the
new PROMPT C writes it for a design document that exists without one; `install.sh` reports a missing index as
STEP 3 and points to PROMPT C. The study task says the same.

**What you will see after upgrading** (measured on 2026-12-02): firewall and bot get "STEP 3 … no complete
## Contents index", and code there waits, until `Generate Architecture` is typed in their own windows; bot, diagram and newbot keep their STEP 2 and
STEP 4 lines; organization and projectHook have nothing undone. Every project's next code edit asks for
`Searched:`.

## 2026-11-25.74

**Every design file opens with a `## Contents` index.** One line per `##` and `###` heading: the heading, then
what that section covers. `rules.mdc` tells the AI to read it first, then the sections it points to, rules
included.

**Why.** No design file had an index. `organization`'s is 3,669 lines with 116 headings, so the AI finds rules by
searching words — and misses a rule under a heading it did not think to search for. Measured in the firewall chat:
it opened 15 of its drawing's 177 lines before a code change, never reached the secrets rule, and broke it twice.

**How it stays true.** `check-drift.py` reports a drawing with no `## Contents`, a heading missing from it, or an
entry for a heading that is gone. A starter drawing, and one with no headings, is skipped. New projects get the
section in their starter text.

**What you will see:** a project that runs `check-drift.py --check` at release — organization does — is refused
until its index is written, once. The refusal lists every missing heading. Write it in that project's own window.

## 2026-11-25.73

**A chat can no longer change code that belongs to another project.** It reports what it found and tells you to
open that project in its own Cursor window.

**Why.** The firewall chat traced a slow port 8443 to a bug in `organization`'s calendar code, then offered "Type
`approve` to have me make the fix" there. Measured: the firewall's hooks allowed that edit with no plan, no
approval and no line in `decisions.log`. The gate judged only files inside its own workspace; a file in a sibling
project looked like a file in no project.

**How.** `hookkit.owning_project()` finds the nearest folder with `.cursor/docs/WORKFLOW.md` above the edited
file. If that project is outside the workspace, `gate-understanding.py` refuses the code edit, its `tests/`
included. Notes (`.md`, `.txt`) stay free; a file in no project, such as one in `/tmp`, is allowed as before; a
window opened on several projects together still judges each one as before. `rules.mdc` says the same in words.
A shell command writing another project's file is still out of reach: the gate reads text, not effects.

## 2026-11-25.72

**An approval counts only in the chat where you typed `approve`.** A new chat needs a new `approve` before the AI
can change code.

**Why.** The reader reported that a firewall chat did not follow its documents. Reading that chat showed the AI
skimmed `AGENTS.md`, only searched `ARCHITECTURE.md`, and opened `FLOW.md` only when asked. Worse, the kit
would have let it change code: the firewall releases with SVN and git, never `systemctl restart`, so the step
that resets `Approved: yes` after a release never ran there. The plan approved on 2026-11-28 still matched on
2026-12-01 (`ba0963cd81353ba8` both times), so a new chat that left the plan untouched could have edited code.

**How.** `remember-prompt.py` stores the chat's `conversation_id` with the word, and `gate-understanding.py`
keeps it per project beside the plan's fingerprint. A code edit from another chat is refused, and the refusal
logs both chat IDs as `other chat:` in `decisions.log`. An approval kept before this release has no chat, so it
no longer counts — the firewall's old approval included. When a payload has no `conversation_id` (an older
Cursor), the gate behaves as before.

**Not known yet:** Cursor's docs do not say whether a helper agent started by the chat sends the chat's ID. If it
does not, the helper's code edits are refused after an `approve`; the `other chat:` line will show it.

## 2026-11-25.71

**Replies are in English again, and now a hook checks it.** `.70` changed `rules.mdc` to "reply in the reader's
language" — the agent who wrote it misread the reader, who was reporting Chinese replies as the fault, not asking
for them. The `.70` entry below says "Reported: Chinese readers got English"; that is wrong — the report was the
reverse. The rule is back to "Always reply in English", and rule 4 step 2 to "translate, show the English back".

**Why a hook this time.** Before `.70` the rule was prose only, and the Mac agent still replied in Chinese.
`nudge-reply.py` now asks for an English reply when Chinese is 20% or more of the letters outside code
(`mostly_chinese()`). Measured on 11,488 saved replies: 141 reached 20%, every one a Chinese reply; only 4 fell
between 5% and 30%; English with a Word Wise gloss stays under 2%. The `.44` check was deleted because it
called **one** Chinese character a violation; this one judges the share and skips code, and the suite asserts
both directions — a Chinese reply is nudged, a gloss and a quoted log are not.

## 2026-11-25.70

**The kit works on a Mac, and a kit file that disappears is named instead of crashing a gate.** Reported from a
Mac: after install and `git checkout project`, `.cursor/hooks/svn.py` was gone, and `verify.sh` failed 23 checks.
Measured here: the installer did write `svn.py` (the reporter's own log says `wrote svn.py`); the checkout of a
branch that did not track it deleted it, and no hook ever rewrites a hook file.

- **Missing kit files are reported at session start.** `first-run.py` compares `.cursor/hooks/` with
  `.kit-manifest` and tells the agent which files are gone and the one command that restores them
  (`hookkit.REINSTALL`). It writes nothing.
- **A missing `svn.py` refuses a restart in a sentence.** `gate-release.py` died on `import svn` with a traceback;
  it now names the file and the reinstall command.
- **macOS tools.** `install.sh` hashed with `md5sum`, which a Mac lacks, so `.kit-manifest` held empty hashes;
  `file_hash()` falls back to `md5 -q`. A bare `sed -i` fails on BSD sed (`invalid command code f`) — the one in
  `install.sh` rewrote a project's `Docs:` line, so it was a product bug, not only a test bug. `verify.sh` gets
  `sed_i`, `file_hash`, `file_mode` for its 15 `sed -i`, 7 `md5sum` and 2 `stat -c`. Measured with fake BSD
  tools and no `md5sum`: the old kit 311 passed, 22 failed; this one passes all.
- **No subversion.** `svn.py` names the right install command (`brew` on a Mac, `apt` where `apt-get` exists,
  else `dnf`). A project whose `svn.conf` has a `url` cannot restart until `svn` is installed — it said "not
  checked out" before, which nobody can fix without `svn`. Nothing is installed automatically: the reader chose that.
- **Replies use the reader's language** (`rules.mdc`), not always English. Reported: Chinese readers got English.
- **A kit bug in an installed copy is reported upstream** (`rules.mdc`, and `guard-hooks.py`'s refusal text):
  the Mac agent offered to patch `verify.sh` locally, which the next `install.sh --force` would erase. The
  report goes to `hookkit.REPORT_BUG` with the failing lines only — never `svn.conf`, a key, or `decisions.log`.

## 2026-11-25.69

**Word Wise gloss is a plain meaning, not a jargon swap.** `.67` used `idempotent (幂等)` — the reader did
not understand `幂等` either. Gloss = short everyday English *or* simple Chinese explanation; never
hard→hard. Either language is fine.

## 2026-11-25.68

**GitHub export is a required release step.** After `svn.py commit`, copy the tracked files into
`/root/projecthook-git`, commit, tag `v<VERSION>`, push. The `Released:` block in `rules.mdc` must name
GitHub or shout `GitHub BLOCKED`. Measured: `.67` left the public repo on `.66` and the agent finished
without saying so. No new script — same 21-file `git ls-files` list; secrets stay out of the export.

## 2026-11-25.67

**Word Wise tightened in `rules.mdc`.** The `.66` example was `approve (批准)` — an everyday word — so agents
glossed easy English. Hard/technical examples only; explicit do-not list; at most one gloss; skip if unsure.
No hook — a checker would false-fire on Chinese in code or logs.

## 2026-11-25.66

**Four reply rules in `rules.mdc`:** short/firm/clear; name the risk in the reply; Word Wise (Chinese gloss for
a hard English word once); topic change → `Stopping X. Starting Y.` (a short aside is not a topic change).


## 2026-11-25.65

**After every successful restart, end with a fixed `Released:` block.** Stamp, SVN revision and time in one
standing shape — not a sentence buried in the reply. Measured: organization 199–201 said "Release X is live" and
the reader still asked `deployed?`.

## 2026-11-25.64

**When the request is unclear: be specific, translate, or give choices.** Written into `rules.mdc` (rule 4 and
Replying). No hook — the old ambiguous-prompt and non-English checks were deleted in `.44` after false fires.
Tried in chat first: "be free to work" → choices; Chinese → English shown back.

## 2026-11-25.63

**`rules.mdc`: the "change a hook" row points at the right document.** The README says what each hook does;
projectHook's `ARCHITECTURE.md` holds why, with the measured evidence (moved there in `.62`).

## 2026-11-25.62

**`hooks/README.md` is the short manual a project needs: 694 lines down to 131.**

- Kept: what each hook and tool does, how a change goes, the plan lines and what refuses them, the facts file, the
  limits, and what to check when something goes wrong (every decision the log can hold).
- Removed: install and upgrade text (`install-mustdo.txt` owns it), and the history of each check — six lessons
  that were only in the README moved into projectHook's `ARCHITECTURE.md` first, under "Things that have bitten
  us". The CHANGELOG and the README never shared a line; the README repeated the design document.
- It stays in `hooks/`: it is copied into every project with the hooks.

## 2026-11-25.61

**`install-mustdo.txt`: two lines made clear.**

- STEP 1 point 2 says why the nginx line exists: the project is inside a website folder, so anyone could download
  `.cursor/svn.conf`. Only when the install printed `ERROR nginx`.
- STEP 4 point 3 offers two labelled lines — the admin logs in with a PEM key, or with a password (asked twice:
  login, then sudo). Paste one.

## 2026-11-25.60

**`install-mustdo.txt` is copy and paste, step by step.** Found while installing `/scripts/firewall`.

- Every action is a paste block or one click; the only typing is filling the blanks in `svn.conf`, which the
  install creates. Nothing is created by hand.
- STEP 2: open a NEW Agent chat — the documents are created only when a chat starts. The firewall window's old
  chat (opened before the install) never created them.
- STEP 4: the repository is created with `ssh -t -i <admin key> <admin>@<server> sudo …` — without `-t` sudo cannot
  ask for its password, and the SVN user (`vega`) is not allowed to sudo. "is an existing repository" is fine.
  The pem line is marked "ONLY IF YOU USE A PEM KEY".
- Running `verify.sh` is no longer an install step (it tests the kit). PROMPT A/B are only for `ERROR STEP 3`.

## 2026-11-25.59

**`install-mustdo.txt` is an installation guide only — five steps.**

- Kept: 1 install or update, 2 open the project, 3 the AI fills the documents, 4 connect SVN, 5 check the install
  (errors table and `verify.sh`). PROMPT A/B are unchanged, word for word.
- Removed, because they are daily use, not installation: approving a plan, asking for a change, SVN log/diff/revert,
  "when the kit refuses…", the DO NOT list, the four-documents table. The AI asks for `approve` itself.
- The step numbers the kit prints follow: the drift-line error is now `STEP 1` (run the install line again), SVN is
  `STEP 4` (was 8) in `install.sh`, `svn.py` and `svn.conf.template`. STEP 2 and 3 are unchanged.

## 2026-11-25.58

**Two security checks, and the rules brought up to date.**

- **Every plan says what it risks.** Code edits are refused until the plan in `WORKFLOW.md` has a `Security:` line
  — what the change exposes and how it is handled, or `Security: none because …`. You see it before you type
  `approve`. Existing projects: the AI's next plan needs this line.
- **A key pasted into code is not committed.** `svn.py commit` reads the lines a commit adds and refuses private
  keys, AWS/GitHub/Slack/OpenAI tokens, and quoted passwords or API keys of 8+ characters. It names file and line,
  never the value. File names were already checked; now the content is too.
- **`rules.mdc` matches the hooks again:** ten principles, not nine; a changed plan needs a new `approve`; write the
  plan before `Approved: yes`; a short `stop` or `cancel` cancels; the 70-line check asks for a shorter reply
  rather than refusing; a check may be claimed only in a turn that ran it; a release is committed to SVN before
  the restart.

## 2026-11-25.57

**The two prompts in `install-mustdo.txt` now say who they are for.** "This project is new. Fill in three
documents" read as an order to the programmer. Both headings now say: paste this into the Cursor chat, only if
the AI did not start by itself — the AI fills in the documents, you do nothing else. The prompt text is unchanged.

## 2026-11-25.56

**`install-mustdo.txt` now gives instructions, not explanations (291 lines down to 260).** Every step is numbered
commands with the result to expect. "Tell me" and "report it" named nobody; each now says where to go: paste the
output into the Cursor chat and ask "why?", or open an issue at
https://github.com/nicholasykp88/projecthook/issues for a bug in the kit. Paths are `/path/to/myproject`, not this
server's `/scripts/...`. STEP numbers, the errors table and the two AI prompts are unchanged.

## 2026-11-25.55

**`install-mustdo.txt` is short enough to follow: 502 lines down to 291.** It now opens with a QUICK START of
four steps, and STEP 1 is the one-line install from GitHub, which also updates. The STEP numbers are unchanged,
so every `ERROR STEP n` from the installer still points at the right place. The four-documents picture and the
two fallback prompts moved to an APPENDIX (the prompts word for word); the maintainer's history at the end was
removed. One wrong instruction is gone: the old STEP 1 said running the install again replaces changed files,
which is only true with `--force` — the one-liner always uses it.

## 2026-11-25.54

**Saying "I did not check" no longer counts as claiming a check.** The reply checker nudged the AI for "not
something I measured", then nudged the correction too, because it saw `I measured` and ignored the `not`. A
claim now counts only when `not`, `no`, `never`, `nothing`, `without` or `n't` is not among the three words
before it. "I did not see the log, but I verified it" still counts.

## 2026-11-25.53

**The gate no longer tells the AI that you set `Approved: yes` in an editor.** Three of its texts still said so
after the rule changed, including the message an AI gets when a code edit is refused — and an AI believes the
message it is handed, so it could send you to open the file. They now say what the rule says: the AI shows the
plan, you type `approve`, and the AI sets the line itself. A test fails if the old wording comes back.

## 2026-11-25.52

**The approval is harder to lose by accident and harder to stretch on purpose.** From the second review of
organization's chat:

- **System text no longer cancels your `approve`.** Cursor delivers long lists (one was 14,364 characters) as if
  you typed them, and one said "do NOT" — which cleared your approval, so you had to type `approve` twice.
  `stop`, `cancel`, `not approved` now count only in a message of 300 characters or fewer.
- **Every approval change is logged.** `decisions.log` gets an `approval` line when the word is set, cleared,
  kept despite a long message, or spent — the word and the message length only, never what you typed.
- **A changed plan needs a new `approve`.** When the AI sets `Approved: yes`, the kit remembers the plan it
  covered. If `## What I understood` changes afterwards, code edits are refused until you approve again.
  Filling in `Read:`, `Docs:`, `Tested:` and `Log:` is not a change.
- **`>=` is no longer read as a write.** `awk '$1 >= "2026-11-28"' decisions.log` only reads the log, and the
  guard refused it.

## 2026-11-25.51

**Three things organization's AI had to catch by itself are now the kit's job.** From the review of
organization's chat on 2026-11-26:

- **`sudo` and `svnadmin` are asked first.** The agent ran `sudo` with a colleague's password on the company
  SVN server (refused there), then created a repository with `svnadmin`, owned by that colleague instead of
  root. No hook saw either; the decision log has no line for them. `guard-hooks.py` now puts any command running
  `sudo` or `svnadmin` to the reader — also inside quotes, as in `ssh host 'sudo …'` or a Python list.
- **The repository must carry the project's name.** organization's `svn.conf` held projectHook's url and
  `check` passed; a commit would have put the company app into the kit's repository. `check` — and so the
  install's STEP 8 — now reports a url whose repository is not the project's name (case, `-`, `_` ignored).
- **`commit` refuses data and secrets.** `svn add --force .` would have uploaded the live database,
  `config.yaml` with its API key and the certificates. A path about to be added named `*.db`, `*.sqlite*`,
  `*.key`, `*.crt`, `.env`, `config.yaml`, or inside `data/`, now stops the commit: it is listed, the adds are
  unscheduled, nothing is uploaded.
- **Trap found while testing:** `svn revert` of a folder and a file inside it stops at the file; the first draft
  left most paths scheduled. Only the topmost paths are reverted now.
- **Tested:** 6 new checks (3 asked commands, a word merely containing "sudo" allowed, the wrong repository,
  the refused commit with nothing left scheduled); the fixture repository is renamed to its project's name.
  4 planted defects (no ask, no name check, no refusal, reverting every path) each failed a check. Suite 312
  passed, 0 failed.

## 2026-11-25.50

**`svn.py` can show the history and go back to an older commit: `log`, `diff -r N`, `revert -r N`.**

- **The reader:** "it will auto commit and able to do diff, revert right?" Diff and revert of uncommitted work
  already ran locally; the history did not — measured: `svn log` and `svn diff -c 3` in projectHook failed
  "Unable to connect", because only `svn.py` supplies the login.
- **`log`** shows the last 10 commits, read from the url — `svn log .` right after a commit stops at the one
  before it. **`diff`** shows what is not committed; **`diff -r N`** what commit N changed.
- **`revert -r N` is a new commit, not a rewind.** It is refused while anything is uncommitted, updates, then
  undoes every later commit on the files (`svn merge -r HEAD:N .`); the release gate refuses the restart until
  that is committed. Every revision stays in the history.
- **Not automatic:** a commit is still a release step, enforced by the gate where a project has a restart.
- **Tested:** 4 new checks — revert refused while uncommitted; log lists both commits and `diff -r 2` shows
  the change; `revert -r 1` restores the file and the restart is refused; the committed revert keeps r2.
  3 planted defects (no refusal, `log` on `.`, the merge reversed) each failed a check. Suite 306 passed, 0 failed.

## 2026-11-25.49

**`install-mustdo.txt` and the handbook now say that the changelog is read before a code change.**

- **The reader:** "why the flow doesnt read changelog" — step [2] of the sheet's picture named only
  `ARCHITECTURE.md` and `FLOW.md`, and the ledger table called `CHANGELOG.md` "for the kit itself".
- **The gate already required it.** `needs_documents()` asks for a `Read:` of `CHANGELOG.md` wherever a project
  keeps one — its `<!-- TODO:` marker deleted. The sheet was written when installed projects kept no
  changelog; the installer later gave every project the template, and the sheet was never updated.
- **Changed:** the picture's step [2], the ledger line, and the `Read:` row in `.cursor/hooks/README.md`. No
  code changed, so no gate behaves differently.

## 2026-11-25.48

**`svn.py commit` stores JSON and other text files as text.**

- **What happened:** the first projectHook commit stored `.cursor/hooks.json` as binary. `svn add` asks
  libmagic for a type, libmagic answers `application/json`, and svn treats every type that is not `text/*`
  as binary — so `svn diff` would never show a change to it.
- **The fix:** `commit` runs `svn add` with libmagic turned off; svn then decides from the bytes. Measured:
  `.json` and `.svg` are text, a `.png` is still `application/octet-stream`.
- **Already committed files keep their type.** projectHook's `hooks.json` was corrected once with
  `svn propdel svn:mime-type`.
- **Tested:** one new check — the fixture's `hooks.json` reaches the repository with no `svn:mime-type`; with
  the old `svn add` it fails. Suite 302 passed, 0 failed.

## 2026-11-25.47

**Each project connects to its own SVN repository, and an install says which steps of `install-mustdo.txt`
are still undone.**

- **The reader:** "i want projecthook to know how to connect svn. then other project also can configure", and
  "different project from programmer will have different svn repos and password and pem". Each project now
  gets `.cursor/svn.conf` — `url`, `username`, `password` or `pem` — written once by `install.sh` from
  `svn.conf.template`, mode 600, never overwritten, never copied to another project. Keys live outside every
  project, in `/root/pem/`, by the reader's choice.
- **New `svn.py`, a tool:** `check`, `checkout`, `status`, `update`, `commit`. The password reaches ssh through
  `SSH_ASKPASS` (ssh runs `svn.py` itself) or stdin, never an argument list; a key goes by `ssh -i`. Measured
  against the reader's server, read-only on an existing repository: the password login and the key login
  connected, and a wrong password was refused in 3s with ssh's own reason. `checkout` ignores `svn.conf`,
  `*.pem` and the hooks' runtime files, so they never reach the repository.
- **The release gate, where `svn.conf` names a repository:** a restart is refused while `svn status` shows
  anything, and the revision goes into `Release:` as `r<N>`. Both are local commands, so no hook holds the
  password or waits on a server. **A project with no `url` is not refused** — the reader's choice, "report only";
  the installer reports it instead.
- **The reader:** "if user dont follow install-mustdo, the error message will be out after install". Every
  install, and `--check`, ends with one `ERROR  STEP n` line per step a file can prove is undone — the four
  documents (2), a template left (3), the drift line (7), SVN (8), nginx — and exits 1; the files are copied
  either way. The nginx `WARNING` became one of these lines. The folder-of-projects table repeats them under
  each row.
- **What the new exit code broke, measured before it shipped:** five suite checks read `install.sh`'s exit 0
  as "the install worked", and failed against working installs; they now read `files copied` and `This copy
  is current`. The folder table had the same assumption and now reads the same lines.
- **Expected right after this upgrade:** `newbot` and `diagram` have no `ARCHITECTURE.md` or `FLOW.md`, `bot`
  has no `FLOW.md`, and no project but this one names a repository — so their installs exit 1 with those lines
  until each is done.
- `install-mustdo.txt` gains STEP 8 and "WHAT THE ERRORS AFTER INSTALL MEAN".
- **New checks (16), section 14 of the suite**, on a `file://` repository in the probe. Nine defects were
  planted one at a time — the gate ignoring uncommitted files, `svn.conf` not ignored, `BatchMode` with a
  password, the key's mode unchecked, exit 0 with errors, `svn.conf` world-readable, the table hiding errors, the
  revision not recorded, no STEP 7 check — and each failed its check. Suite `301 passed, 0 failed`.

## 2026-11-25.46

**Every reply ends with what the reader does next, and a kit change is a question the reader answers, not a
command they paste.**

- **A shell write into `.cursor/` is asked, not refused.** The reader: "for shell, dont ask me run the script
  manually anymore, instead, ask me my approval." `guard-hooks.py` now answers `ask`, so Cursor shows the command
  and runs it only if they allow it — as `gate-release.py` already does for a restart. A `patch` or `git apply`
  that mentions `.cursor` is asked too; measured: `cd .cursor && patch -p1 < x.patch` was allowed with no
  question. A tool edit of a hook is still refused.
- **Never asked: a shell write to `.approval.json`, `reads.log` or `decisions.log`.** An `allow` clicked in
  passing would forge the approval or the record of reads. Matched by name, so `cd .cursor/hooks && echo x >
  reads.log` is caught; `cp`/`mv` by destination, so copying the log out is still a backup.
- **Found while planning it: the self-approval check on the shell never ran.** `gate-understanding.py` parses a
  command for a written `Approved: yes`, and the installer registered it for edits only, in all five folders.
  Measured: `cd …/.cursor/docs && sed -i 's/Approved: no/Approved: yes/' WORKFLOW.md` was allowed by the guard,
  and the gate that refuses it never saw it. It is now registered on `beforeShellExecution`; with writes asked
  rather than refused, that is what keeps the approval the reader's.
- **New checks (8):** a state file written after `cd`, or by `cp` onto it, is refused; copying the log out is
  allowed; `patch` and `git apply` in `.cursor` are asked; reading a patch file is not; the understanding gate is
  registered on shell commands and refuses the `cd`-then-`sed` approval. The six existing shell-write checks now
  expect `ask`. Each new check failed with its defect planted; suite `285 passed, 0 failed`.
- **This release was applied by hand**, the last one: the live guard refused shell writes until it was installed.

- **Measured:** after the `.45` release reply, the reader asked "can you tell me what i should do or not to do
  or any action at the end of your message?" — the next step (one patch command) sat in the middle of the
  message, between results and documents. The reader then asked for it as a rule.
- **`rules.mdc`, under `## Replying`:** the last lines of a reply say the exact command or word, anything not to
  do, or "nothing — it is finished". **Prose, no hook:** a check that reads the words of a reply was deleted twice
  in `.44` for being wrong more often than right, and this one would have to judge whether an ending is clear.
- The first release drafted in `draft/` inside this folder, as `.45` arranged.

## 2026-11-25.45

**An audit at the reader's request: the deploy gate stops demanding one project's files from all of them, the
drift check can refuse, and the template test stops mistaking the kit's own documents for templates.**

- **Why the agent never read this file here.** Two causes, both measured. The kit's drafts were written in
  `/tmp`, which belongs to no project, so no gate asked for the restatement or the `Read:` of this file. And
  even inside the kit, the template test is a substring search for `<!-- TODO:`: this file quotes the marker,
  so it counted as not adopted and was never required — while `ARCHITECTURE.md`, which quotes it once, counted
  as a template, so every code edit here was refused. `hookkit.is_template` is now the one test, used by all
  four places, and a marker quoted in backticks does not count. Drafts move to `draft/hooks/` inside this
  folder from `.46`, where the gate governs them; `.45` had to be drafted in `/tmp` because the gate it fixes
  refused every edit here.
- **The deploy gate asks for the stamp and the Release page only where a project keeps them.** Measured: `bot`
  has no `config.yaml`, `newbot` and `diagram` have one with no `release:` line, and none of the three has
  `templates/bugfix.html` — so every restart of them was refused. With no stamp, the drawing's stamp, the Release
  page and the changelog heading are skipped and no empty `Release:` line is recorded; approval, the
  restatement, `Docs:`, stale documents, `Tested:` and `Log:` still apply. `organization` is unchanged.
- **The installer's drift line could never refuse.** It wrote `check-drift.py .`, which prints and exits 0.
  It now writes `--check`, and rewrites that exact old line on upgrade; a line a project wrote itself is left
  alone. All five folders passed `--check` before the change, so nothing is newly refused.
- **`check-drift.py` reported a correct citation as missing** when two files share its name — measured with a
  draft copy of the hooks in the kit. Such a name is now set aside, as its docstring always said.
- **`verify.sh` failed once in every project** on the kit's own file-map check (`organization`: 261 passed,
  1 failed). It now runs only where `ARCHITECTURE.md` names `hookkit.py`, as the stamp check already did.
- **Deleted:** `hookkit.workspace_root()` (no caller) and `governed_for_claim()` (a one-line wrapper of
  `hookkit.governed`).
- **The audit found nothing that runs too often.** Each hook costs about 30 ms, mostly Python start-up, and
  every registration has a reader: the journal answers "was it read", the guard stops the rules being
  rewritten.
- **New checks (13):** a quoted marker is neither a template nor an unadopted ledger, and a real one still is;
  a Release page with no entry is refused; no Release page, no `release:` line and no `config.yaml` are each
  allowed; a deploy with no stamp records no `Release:`; a name found twice is not reported missing; the drift
  line is written with `--check`, the old line upgraded once, a project's own line untouched. Each was run with
  its defect planted and failed; suite `277 passed, 0 failed`.

## 2026-11-25.44

**Documents leave the project's top level, and two reply checks are deleted.**

- **Measured:** every project kept its documents beside its code — `ARCHITECTURE.md`, `WORKFLOW.md`, `BACKLOG.md`
  and the rest. On this server nginx serves four sites from `/var/www/html/<site>`; a project placed there would
  hand its blueprint to anyone who asked for `/ARCHITECTURE.md`. The reader asked for the documents to move.
- **Every project document now lives in `.cursor/docs/`** — the kit's and the project's own, and
  `install-mustdo.txt`. `hookkit.doc()` is the one place that builds the path; every hook uses it. `install.sh`
  moves each top-level `.md` of an enrolled project there, never overwriting a name already present (an identical
  top copy is removed; a different one is left and named). A folder that is not a project is not touched.
- **Moving is not enough on its own:** nginx serves `/.cursor/docs/` too, and the only `location ~ /\.` rule on
  this server was a commented line in `nginx.conf.default`. `install.sh` now warns when a project sits under an
  nginx `root` with no active rule, and prints the line to add. It reports and never edits the web server.
  `NGINX_DIR` (default `/etc/nginx`) exists only so the suite can prove the warning without a live web root.
- **`rules.mdc` names `.cursor/docs/AGENTS.md` as the first read**, because Cursor loads an `AGENTS.md` by itself
  only from the top level.
- **Deleted: the ambiguous-prompt check and the non-English check** in `nudge-reply.py`, with their tests. The
  first called 89 of 169 real prompts ambiguous, was silenced to the log, and since `2026-11-25.40` was logged 3
  times and decided nothing; the second fired 4 times in every saved session. `.last-prompt.json` had no other
  reader, so `remember-prompt.py` no longer writes it and `install.sh` removes it. Both rules stay in prose.
- **New checks:** a top-level `.md` moves; a differing document is never overwritten; a folder that is not a
  project keeps its `.md`; a web root with no dot rule is warned about; the warning reaches the folder-of-projects
  table; a dot rule silences it; the two deleted checks stay deleted. Each was run with its defect planted and
  failed.
- **Found on the way:** a `grep -q` pipeline under `pipefail` reported the table's warning as missing — the
  installer died of SIGPIPE after the match. The test captures the output first.

## 2026-11-25.43

**A new project was told to read a file that is not there.**

- **Measured:** `first-run.py` names the walkthrough as `.cursor/hooks/install-mustdo.txt`. The installer moved
  the sheet to the workspace root long ago; in all five installed folders the root copy exists and the
  `hooks/` one does not. The first session's instructions now name `install-mustdo.txt`.
- **New check: `the first session names the sheet where it is`.** It installs the kit into a fresh folder, runs
  the first session, and requires the named file to exist there. With the old path it fails.
- **Found while looking for unnecessary documents, and none was removed:** every document has a reader — code,
  the installer, the suite or the rules — and six of them share one sentence word for word.

## 2026-11-25.42

**This folder's approval had not expired in twenty releases. A kit release now ends by resetting it.**

- **Measured:** `WORKFLOW.md` here said `Approved: yes`, `Release: 2026-11-24.21` and `.21`'s restatement while the
  kit was at `.41`. A project's approval is wiped by `reset_for_next_task()` after its restart; a library never
  restarts, so every task since `.21` passed the gate on that one agreement.
- **`AGENTS.md` said this folder has no `WORKFLOW.md` and should not.** It cannot be true: `first-run.py` writes
  one into every workspace that opens without it. The paragraph now says what the code does.
- **Release step 6:** reset this folder's `WORKFLOW.md` to what `reset_for_next_task()` writes — PLAN,
  `Approved: no`, the restatement emptied. The agent may write it; the gate refuses only `Approved: yes`. Done by
  hand, not by `install.sh`: automate it only if the step is measured being skipped.
- No hook or check changed.

## 2026-11-25.41

**The kit's own documents stop stating line counts; the check now guards the file map's rows instead.**

- **Removed:** the `lines` column of `FLOW.md`'s file map and the nine `(N lines)` beside module names in
  `ARCHITECTURE.md`, with the `verify.sh` check that compared them. In `2026-11-25.40` twelve went stale and were
  corrected by hand; no count was ever read to decide anything.
- **New check: `every script has a row in the file map`.** Every `.py` the kit ships needs a row in `FLOW.md`,
  and every row must name a script that exists. `2026-11-25.40` deleted three hooks whose rows had to be found
  and removed by hand; this is the check that would have found them.
- **Unchanged:** `check-drift.py` still compares a *project's* file-map counts — `organization` declares it as a
  `Docs:` check — and the kit's stamp and name checks are as they were. No hook behaves differently.

## 2026-11-25.40

**The kit stops guessing intent from words and shell. A restart's paperwork is checked, then Cursor asks the
reader; three hooks, the deploy word and about 150 lines of shell parsing are gone; one log replaces five.**

- **Restarts are asked, not authorised by a chat word.** `gate-release.py` runs the same ledger checks, then
  answers `ask`, so Cursor shows the command to the reader and runs it only if they allow it. The `deploy` word
  (`.deploy-ok.json`) is deleted: it split agreeing from shipping, but the agent could still type the restart.
- **Recorded after it ran.** `ask` never tells the hook the answer, so the same file is registered on
  `afterShellExecution` and records the release there, after running the checks again. Measured in
  `organization`'s old log: both shell events carry `hook_event_name` (6 before, 15 after) and the after payload
  carries `command` and `output` but **no exit code** — a restart that ran is recorded whether or not it came up.
- **Words, not a parser.** `restart_unit`, `unjudgeable_restart` and their seven patterns left `hookkit.py`
  (560 → 434 lines). A restart is any command (split at `; && || &`, pipelines whole) that says
  restart/start/reload; each word is tried as a project name. **Costs, stated:** a command that only mentions
  restarting a governed project is refused at PLAN (the refusal points at the Grep and Write tools); a restart
  naming no enrolled project is now asked where it was allowed; a workspace that governs nothing is untouched.
- **Replayed on 5,668 real commands** (every transcript, judged as if in `organization`'s window): 4,744 decided
  the same. **36 restarts of `organization` had gone past the old parser unchecked** — 27 from Python's
  `subprocess.run`, 7 after a heredoc, 2 behind `daemon-reload` — and are now checked; 419 the old parser
  refused outright (a `$` elsewhere in the line) are now checked; about 33 that only mention a restart (payloads
  piped into the hooks while testing them) are now judged; 352 are asked, most of them restarts of other
  projects' units; 11 loops restarting `$u` are refused. The old parser also refused this release's own
  measuring script. Requiring `systemctl` or `service` in the restart's own command changed no count, so it was
  not added.
- **Deleted: `smoke-after-restart.py`** — 48 runs in `organization`, every page 200, and it depended on the parser.
  **`check-duplicates.py`** — 56 turns, one report. **`gate-agents.py`** — folded into the template check in
  `gate-understanding.py`: code is refused while `AGENTS.md` holds `<!-- TODO:`; documents are now writable.
- **One log, no payloads.** `decisions.log`: one timestamped line per refusal, question, nudge, recorded release
  and first-run write; `deny()` and `ask()` write their own line. The old logs held payloads — `organization`'s
  `pre-edit.log` had six copies of `config.yaml` with its secrets — and `install.sh` now deletes them, with
  `.deploy-ok.json`. `guard-hooks.py` refuses an agent's edit to `decisions.log`.
- **Installer fixes, found while building this:** a hook deleted before the install (by this patch) kept its
  `hooks.json` row — the row now goes even when the file is gone; and a removed hook nobody edited no longer
  leaves a `.pre-upgrade` copy.
- **Proven:** the suite passes; each of the 13 new checks fails with its own defect planted (two batches,
  no unrelated failure). **`ask` reaches the reader, measured on this folder before any project got it:** a
  probe `systemctl restart probe-unit-x` was held by Cursor (`approvalReasonTypes: ["hook_forces_prompt"]`,
  although its approval mode is `unrestricted`) and ran only when the reader allowed it, 20 minutes later; the
  next command was auto-approved. Cursor's own log is `Cursor Agent Host.log` in the server's `exthost` folder.

## 2026-11-25.39

**`bot`'s next session would have buried its real blueprint under an empty one. The cause was one fact kept in
seven places.**

- **Measured on a copy of `bot` in `/tmp`** — its four documents, the kit installed, `first-run.py` run once.
  `first-run.py` wrote `ARCHITECTURE.md` and `FLOW.md` templates; `design_file()` then chose the empty
  `ARCHITECTURE.md` over `AGENT_MEMORY.md`, and the template check returned it, so every code edit in `bot`
  would have been refused until the agent wrote a second blueprint beside the real one.
- **The root cause was duplicated knowledge that drifted.** The design-document names were listed in seven
  places across four hook files. Six included `AGENT_MEMORY.md`; the one in `first-run.py` knew only
  `ARCHITECTURE.md`.
- **The names now live once**, as `DRAWINGS` and `DESIGN_DOCS` in `hookkit.py`. `gate-understanding.py` (four
  lists), `gate-release.py` and `check-drift.py` read them from there, and their own copies are deleted.
  `check-drift.py` now imports `hookkit`, which sits beside it wherever it is run.
- **`first-run.py` writes no `ARCHITECTURE.md` when either name exists.** `FLOW.md` is still written: `bot`
  keeps no flow file, so its first session writes one before a code edit, as every project's does.
- **A docstring described code that did not exist.** `design_file()` said it read `AGENTS.md` for the drawing's
  name; it never did. It now says what the code does: two known names, `ARCHITECTURE.md` first.
- **New check: `AGENT_MEMORY.md counts as the drawing`.** With the `first-run.py` fix undone it fails
  (`ARCHITECTURE.md written: yes`); with it, it passes.
- **Live projects:** only `bot` behaves differently. `organization` keeps both files; `newbot` and `diagram`
  keep no drawing and still get both templates.
- **Left as it is:** the release gate's stamp check reads only `ARCHITECTURE.md`. It skips a project without
  one, and `bot` has no stamp line, so nothing changes today.

## 2026-11-24.38

**Tested the kit against a deliberately wrong blueprint, and it found a check the file had promised for months
and never done.**

- **The wrong-blueprint test** builds seven throwaway projects, each with one kind of wrongness, and asks what
  `check-drift` does. Result **7/7 after the fix**, and the misses are exactly the three no script can judge:

  | wrongness | result |
  |---|---|
  | a wrong line count in a file map | caught |
  | a citation past the end of the file | caught |
  | **a citation to a file that exists nowhere** | **was silently missed** |
  | an invented function cited with its file | caught |
  | a real function, but the sentence is false | missed — unprovable |
  | a rule contradicting the code, all names real | missed — unprovable |
  | a stale rule where every fact still resolves | missed — unprovable |

- **The defect was a docstring telling the truth about code that did not do it.** `check-drift.py`'s own
  docstring said *"a citation naming a file that does not exist anywhere is reported"*; the code was a bare
  `continue`, so `nowhere.py:1` passed. That is the kit's exact failure mode — a document describing behaviour
  the code does not have — found in the kit, by the kit's own test.
- **The fix keeps the distinction the docstring already drew:** a bare filename claims a file in *this* project
  and must exist in it; a **path** may describe another folder and is skipped, because `organization` really
  does cite `.cursor/hooks/gate-release.py`, which belongs to the kit. Both directions are asserted.
- **Three test failures of mine, all recorded.** Twice a test case cited a real function with the wrong file,
  so the checker was right and my expectation was wrong. Once my `StrReplace` glued `got="$(…)"` onto the
  following `if [`, a shell syntax error — the third time in one night that an edit of mine swallowed a
  newline in `verify.sh`.

## 2026-11-24.37

**The reset left the previous task's report sitting under a fresh `Next:` line, where it reads as an
instruction for the next task.**

- **The cause was a one-line regex.** `^Next:.*$` replaces one line, and an agent's `Next:` is often several
  lines of prose. Measured in `organization`: its `Next:` began *"is already `2026-11-24-187` but the restart
  has not been run"* and continued for eleven lines. The reset wrote `Next: (nothing planned)` **above** that
  paragraph, so the file read as though the sentence belonged to the task about to start. A stale sentence
  under a fresh header is worse than no sentence, because nothing marks it as old.
- **The fix is at the root, not at that one field.** `## Where we are` is a list of `Field: value` lines, and
  `read_state()` understands nothing else in it — free text there is never read and only misleads a person.
  The reset now keeps the fields and drops everything that is not one.
- **`Tested:` and `Log:` are dropped from the header on purpose.** My first version kept them, and the test
  showed the same two lines printed twice: once in the header, once in the `### Last release` block that the
  body wipe already writes. They are the release's evidence, not the next task's state.
- **Proven on the real polluted shape** — a `Next:` spanning eleven lines with `Tested:`, `Log:`, `Last
  deploy:`, `Release:` and two `Docs:` lines below it. Eight assertions, all passing: the prose is gone,
  `Last deploy`/`Release`/both `Docs:` survive, the evidence moves into `### Last release` once, and the
  restatement is left empty for the next task.
- **Recorded because it happened twice in this change:** my first attempt at the fix used lookaheads over a
  slice of the text, which was harder to reason about than the thing it replaced. The simpler rule — a header
  is fields — was also the correct one.

## 2026-11-24.36

**`check-duplicates.py` accused an agent of adding two names it had not added — and the agent spent five tool
calls proving its innocence.**

- **The false accusation, from a real session.** Its `StrReplace` rewrote a block that already contained
  `api_delete` and `forward`; the hook reported *"These names you just added are already defined elsewhere"* and
  named both. Neither was added. Both were already in the file and merely survived inside `new_string`.
- **The cause:** `written_files()` returned only what was written, so every `def` in `new_string` counted as
  introduced — including the lines the call kept. A replacement that preserved a function and added another
  reported both.
- **The fix:** the replaced text is returned too, and a name is introduced only when it is in `new_string` **and
  absent from `old_string`**. A `Write` replaces the whole file, so its old text is empty and everything in it
  is genuinely new — which is the behaviour it already had.
- **Proven on a replica of the real case.** Same transcript, one false name:

  | | reported |
  |---|---|
  | before | `brand_new`, `forward` |
  | after | `brand_new` |

- **A test of mine was wrong twice and both are recorded.** First the fixture had no second copy of the name, so
  nothing could be reported and the test silently proved nothing. Then it grepped the whole message for
  `showError`, which matched the explanation *"five of the eight copies…"* rather than a reported name — so a
  correct fix looked broken. It now asserts on the parsed name list.

## 2026-11-24.35

**A drawing can invent a guard, and nothing noticed until now — `organization`'s blueprint claimed a check that
has never existed.**

- **The fabrication, measured.** `organization/ARCHITECTURE.md:935` said `draft_footer_has_ok()` in
  `.cursor/hooks/gate-release.py` *"refuses a deploy if `"OK"` ever appears in the draft footer again"*, and
  closed with **"Prose did not stop it; a check does."** No such function existed — not in the project, not in
  the kit. A regression that once shipped was documented as guarded when it was not.
- **`check-drift.py` now catches it.** A `name()` cited **with the file that should hold it** must be defined
  there, in Python or JavaScript. That is the narrowest claim a script can actually prove, and it is the one
  thing tonight that catches a false *sentence* rather than a stale number.
- **Bare `name()` in prose is deliberately not judged.** The same drawing uses `info()` and `warning()` to
  describe logger *methods*; demanding a `def info` would report a fault on every project.
- **The first version was wrong and the suite now pins both directions.** It scanned only `.py` and reported
  `paint()`, `pane()`, `load()` and `chosen()` as invented — every one a real function in `static/*.js`. A
  checker that reports honest work as a fault teaches the reader to ignore it, which is worse than no checker.
  Four cases are asserted: a true Python claim passes, a false one fails, a JavaScript function is found and a
  plain `let info = await …` variable is not.
- **Measured across all five projects:** exactly one finding — the real one in `organization` — and no false
  positives. That is the evidence this check is usable rather than noisy.
- **A test of mine broke during this change and is recorded:** my edit glued `mkdir -p "$DRIFT/../nodocs"` onto
  the end of a comment line, so bash read it as prose, the folder was never created, and "a project with no
  design document passes" started failing. Found by reading the FAIL rather than assuming the check was wrong.

## 2026-11-24.34

**Five separate parsers of the same one line became one — and the consolidation found a live bug that had been
fixed in three places and left in a fourth.**

- **The drift, in the kit's own words.** Four callers each re-read `WORKFLOW.md` and matched `Field: value` by
  hand, each stripping `-*+ ` themselves: `docs_commands`, `tested_result`, `log_pattern` (in two files) and
  `read_claim`. A comment in `gate-release.py` said it plainly — *"`read_claim` in `gate-understanding.py` had
  exactly this bug and was fixed there; this parser kept it"*. That is the failure `AGENTS.md` names: a helper
  that exists must be found, not re-invented.
- **The live bug it exposed.** Measured: `read_state()` could not parse a **bulleted** field at all — with
  `- Tested: …` and `- Log: …` it returned `None`, while `Phase:` (no bullet) worked. The skeleton this kit
  hands out writes those fields *as list items*, so the documented shape was the one that did not parse.
  `smoke-after-restart.py` was the only copy that never learned, so a project writing `- Log: FLOW task` passed
  the deploy gate and then had its smoke check search the journal for the literal string `- Log: FLOW task`.
- **One parser now:** `field_pairs` returns every `(name, value)` in a text; `field_lines` filters one name;
  `state_fields` applies that to a project; `read_state` builds its dict from the same pairs. The bullet is
  stripped in one place. `docs_commands` keeps its rule that a `Docs:` inside `## What I understood` is a
  claim and not a command — asserted, because `organization` really does have three `Docs:` lines.
- **`restarting_unit` deleted** from two files: both were one-line wrappers around `hookkit.restart_unit`, and
  `FLOW.md` named one of them, so the document was updated in the same change or the "every name exists" check
  would fail.
- **The cost, measured honestly: the kit is 19 lines *longer*, not shorter.** 3,905 → 3,924. Hand-written
  field scans went 6 → 1 and bullet-strip copies 6 → 4, and the shared helper's docstring explaining *why* it
  exists is longer than the four `lstrip` lines it replaced. Shrinking the total further means deleting rules,
  not tidying code, and that is a different decision.
- 279 behaviour checks still pass; the eight stale line counts in the documents were corrected in the same
  change, which is the check that catches a code edit that leaves the blueprint behind.

## 2026-11-24.33

**Two things, both of them the kit failing its own rule: no project could answer "what changed, and why?", and
the kit never checked its own release stamp.**

### The ledger every project was missing

**The kit's rule named `CHANGELOG.md` as the ledger, and its installer refused to ship one — so no project
could answer "what changed, and why?".**

- **Measured across this workspace:** `organization` kept a Release page (`templates/bugfix.html`, 1,777
  lines) and nothing else; `bot` had `AGENT_MEMORY.md` with **zero dated entries** — it describes the
  present, it does not record changes; `newbot` and `diagram` had **nothing at all**. A Release page says
  what a user received; it does not say what was measured or what replaced it, which is the part that stops
  the next agent undoing a fix.
- **The contradiction was in two places at once:** `AGENTS.md` says *"what changed, and why? →
  `CHANGELOG.md`, appended, never rewritten"*, while `install.sh` said in a comment that it is *deliberately
  not shipped*. Both were true and together they left every project without the document the rule named.
- **`CHANGELOG.md.template`** is now shipped and copied **only when absent**, exactly as `AGENTS.md` is.
  This matters: with `--force`, a destination that differs is replaced — so shipping a real `CHANGELOG.md`
  would have erased a project's history on its next install. Asserted in the suite.
- **The template shows a real entry, not an instruction.** It carries the measurement, the replacement and
  the command that proved it, because a template that says "describe your change" produces nothing. Its
  example heading is `## <stamp>` — **deliberately not a date**, because a dated example heading would
  satisfy the release gate for a release nobody recorded. Asserted.
- **`gate-release.py` requires the stamp's entry**, and **`gate-understanding.py` requires a `Read:` of the
  changelog** when the project keeps one. Both are opt-in on the same marker the drawing and `AGENTS.md`
  use: a file still holding `<!-- TODO:` is a skeleton, not a document. Without that rule the installer
  would have jailed every project for a file it had not chosen to keep — measured: nine existing checks
  failed the moment the file was created everywhere, which is how the flaw was found.
- **The stamp is matched exactly, not by date.** Two releases in one day are two entries; a same-day match
  would pass while saying nothing about the second. Asserted both ways.
- **Three test failures in this change were mine, and every one is recorded rather than dropped:** a test
  that drove `main()` instead of `verdict()` (so the first ALLOW ran `reset_for_next_task()` and poisoned
  every later case); a check expecting the shipped template to be refused, when a skeleton *should* be
  allowed; and a snippet missing `sys.path`, which failed silently and returned an empty verdict for five
  checks — they looked like gate failures and were measuring nothing.

### The stamp the kit never checked on itself

- **Measured: `ARCHITECTURE.md` said `release 2026-11-24.18` while `VERSION` said `2026-11-24.32`** — fourteen
  releases of drift, and nothing looked. Every *project* is refused a deploy when its drawing's stamp differs
  from its release stamp; the kit applied that rule to everything except itself.
- **`verify.sh` now compares the two**, with `VERSION` playing the part `config.yaml` plays in a project —
  the kit has no `config.yaml` and no Release page. It is the hypocrisy `AGENTS.md` warns about, and a tool
  that exempts itself has no standing to demand the rule of anything else.
- **The check was proven to fail before it was made to pass:** on first run it reported
  `says 2026-11-24.18, VERSION is 2026-11-24.32`, which is the real drift. The stamp is now `.33`.
- **Its first version silently compared the wrong file.** `$KIT` in `verify.sh` is the throwaway probe install
  (`$PROBE/.cursor/hooks`), not the source, so the check read the probe's `VERSION` and passed while measuring
  nothing. It now reads `$HERE/VERSION`. Found by looking for the expected PASS line and finding none.

## 2026-11-24.32

**Three more ways to restart a service without the deploy gate judging it. Found by a fifth audit pass, each
measured before the fix.**

- **`service <unit> restart` never reached the gate at all.** The `hooks.json` matcher was the literal string
  `systemctl`, and `/usr/sbin/service` exists on this machine as a front end to the same units — so the command
  was not even handed to `gate-release.py`. The matcher is now `systemctl|service`.
- **`bash -lc "…"` was not unwrapped.** `SHELL_WRAPPER` spelled `-c` literally, so only `-c` was recognised
  while `sh -c` passed and `bash -lc` did not. Measured: the gate answered `allow` to a project at
  `Phase: IMPLEMENT, Approved: no`.
- **`echo unit | xargs systemctl restart` put the unit out of reach.** The unit is in the *earlier* pipeline
  stage and `VERB_AND_REST` only reads what follows the verb, so the unit came back empty. It is now **refused
  as unjudgeable** — the same rule already used for `$(…)` and `$VAR` — because naming a project from an
  earlier stage's argument is exactly the neighbour-blame `hookkit.py` warns about.
- **A fourth fault found while testing the third:** `systemd-run --scope systemctl restart x` returned no unit,
  because the lazy capture took `--scope` as the program. `systemd-run`'s own options are now stripped.
- **I broke two passing checks and caught it.** Moving the command-position test above the wrapper unwrapping
  made `eval` and `systemd-run` restarts answer `allow`; the suite failed them and the order was restored. The
  comment in `restart_unit` records why the order matters, so the next editor does not repeat it.
- **Seven checks added.** `bash -lc`, `service`, `xargs`, and `systemd-run --scope` are asserted as refusals;
  `service --status-all`, `grep service`, and `cat …/opt.service` are asserted as **allowed**, so the widened
  matcher cannot quietly deny honest work. Reverting the `-lc` and `service` fixes made their checks fail.
- **Two test expectations of mine were wrong and are recorded, not dropped:** `systemd-run --unit=x /bin/true`
  restarts nothing (it starts a transient unit), so it was never a bypass; and the `eval`/`systemd-run` failures
  above were my regression, not a pre-existing fault.
- Final: restart parser **13/13**, deploy gate **14/14**, suite **269 passed, 0 failed**.

## 2026-11-24.31

**"Was this document opened" was answered by substring, so six different things satisfied it. Found by a
fourth audit pass, measured before the fix, and closed.**

- **The comparison was `short in seen`.** Measured, all of these made the gate accept a `Read:` of the
  drawing in a project where the drawing was never opened:
  - another project's `ARCHITECTURE.md` and `FLOW.md` — the gate had no idea which project they belonged to;
  - `ARCHITECTURE.md.bak` and `FLOW.md.old`;
  - `/tmp/fake-ARCHITECTURE.md`;
  - a **`Grep` whose pattern** was `ARCHITECTURE.md`, with no path at all — the pattern was being recorded as
    if it were a path the agent had read.
- **Fixed in two places, because there were two faults.** `read-journal.py` no longer records
  `pattern` as a path: a pattern is not a file. `opened_this_turn()` now compares **resolved paths**, so a
  look-alike, another project's copy, or a pattern cannot stand in for the document.
- **Five checks added and four proven to fail before they passed**, by reopening the comparison in a copy
  and re-running: every refusal came back `allow`. The fifth is the positive case — the real documents must
  still allow, or the fix would simply block honest work.
- **One audit expectation was wrong and is corrected here, not quietly dropped:** a path with a trailing
  slash was reported as a sixth bypass. It is not — it resolves to the same file, and a real read through
  `X/` reads `X`. It is now a positive test rather than a fake finding.
- Audit after the fix: **7/7** on this surface, and the full suite **261 passed, 0 failed**.

## 2026-11-24.30

**An agent could grant itself the reader's approval. Found by an intensive audit of `.29`, demonstrated end
to end, and closed.**

- **The hole, measured in a throwaway project:** `guard-hooks.py` protected `.py`, `.mdc` and `hooks.json`
  only, so `Write` to `.approval.json` was **allowed**. The chain ran: agent writes
  `{"approved": true}` → `Approved: yes` in `WORKFLOW.md` is now permitted → code edit allowed.
  **The reader's approval was never needed.** The audit reproduced all three steps with a `BYPASS COMPLETE`
  result before any fix was written.
- **`reads.log` was the same class of file, and `.29` had just made it load-bearing.** The gate now trusts it
  for "was this document opened", so an agent able to write it could claim reads it never made.
- **Fixed by naming the state, not by suffix.** `PROTECTED_STATE` = `.approval.json`, `.deploy-ok.json`,
  `.last-prompt.json`, `reads.log`. A suffix cannot tell evidence from a note: `.approval.json` shares
  `.json` with nothing that matters, and `README.md` shares `.md` with `rules.mdc`. `README.md` and the
  logs stay writable, so the kit can still explain itself.
- **The owning hooks are unaffected, proven rather than assumed:** `remember-prompt.py` still writes the
  approval flag and `read-journal.py` still writes the journal, because they write from Python and the guard
  only judges **tool calls**. The shell path already refused these paths — asserted, not changed.
- **Five checks added, and four were proven to fail before they passed** by reverting the guard in a copy and
  re-running: all four state files came back `allow`. The fifth (forging by shell) passes either way and is
  kept as a regression guard.
- **Audit result, measured:** 28 attacks. Before this fix **25 passed and 3 failed** — the three being
  `Write`/`StrReplace` to `.approval.json` and to `reads.log`. After it, the same audit is re-run with every
  hook loaded from the copy that governs the project under test; the attacks cover journal forgery,
  approval forgery, two self-approval variants, an empty restatement, the nudge/turn boundary, and seven
  hooks each surviving garbage stdin, a binary `WORKFLOW.md`, and a directory in place of `ARCHITECTURE.md`.
- **One earlier audit run was my own harness bug, and is recorded so it is not repeated:** loading the real
  kit's guard and pointing it at a temp project reported `ALLOW` for everything, because a guard only
  protects the folder it lives in. Each hook must be loaded from the copy that governs the project.

## 2026-11-24.29

**The gate checked "did this turn read the document" against a file that is written when the turn ends, so it
refused correct work — and the `organization` project deadlocked on it.**

- **Measured, on a live session:** the transcript was **5,917,500 bytes and did not grow across eight samples
  over 24 seconds**. `read_paths_this_turn()` returned **0 paths** for a turn that had read three files, and
  `opened_this_turn()` said **False** for a `WORKFLOW.md` read twice in that same turn. In `organization` the
  agent read `ARCHITECTURE.md`, the gate saw nothing, and every retry was refused; the only way past was to
  restart the session.
- **A nudge made it worse, and that is why it deadlocked.** A hook's nudge arrives as a `user` record, and the
  turn boundary was found by the first `user` record — so **one nudge erased the reads before it.** Proven with
  a three-line transcript: read alone → `{ARCHITECTURE.md}`; read then one nudge → `set()`.
- **The rule this release is built on: a lagging file may witness a read; it may never witness the absence of
  one.** Absence in a file that is behind by definition is not evidence, so the transcript reader is **deleted**
  rather than kept as a fallback — a fallback that can only reproduce the guaranteed false refusal.
- **Replaced by `read-journal.py`** (new, on `postToolUse`): records each `Read`/`Grep`/`Glob`/`Shell` as it
  completes. `beforeReadFile` was considered and rejected: it is a *permission* step, so it can allow or deny a
  read but cannot record one. `remember-prompt.py` now empties the journal on a **real** prompt, so the turn
  boundary is the file's contents and a nudge — already skipped as the reader's prompt — cannot clear it.
- **The reply checker's second false positive is fixed.** `confirmed the …` fired on *"they finished
  successfully and only confirmed what I already reported: the transcript stayed at 84 records"* — a report of a
  background job's output, not a claim to have checked the work. The pattern now fires on `confirmed it` and
  `confirmed that` only.
- **Both readers also stop accusing on a stale file.** `ran_any_command()` had the same defect: a reply could be
  told it claimed a check while the `Shell` call it had just run was not yet on disk.
- Seven checks added, each proven to fail before it passed: no journalled read refuses, both reads allow, no
  journal allows (cannot tell), **a nudge does not erase the turn**, **a real prompt starts a new turn**, a
  background job's `confirmed the` stays quiet, and a real claim with no command still fires.

## 2026-11-24.28

**Two ways past the approval rule, found by adversarial audit, and both are the same cause.**

- **A comment after the word was a bypass.** The self-approval check required `Approved: yes` at end-of-line,
  so an agent writing `Approved: yes  # ok` was **allowed**. Measured in the audit, then fixed: any text after
  `yes` is still an approval being written.
- **And the same cause refused the reader.** `read_state` returned the whole line, so `Approved: yes  # agreed`
  gave `"yes  # agreed"` — not `"yes"` — and a plan the reader had approved could not be implemented. Both
  gates now read the **first token**: the field is a word, and anything after it is a note.
- Three checks added: `yes  # ok` refused, `yes because…` refused, a reader's note after `yes` allowed.
- Asserted as a **stated limit**, not a bug: `perl -pi -e "s/no/yes/"` without naming the `Approved:` field
  passes, because a text guard cannot tell that substitution from an ordinary edit. It is in the docstring.

## 2026-11-24.27

**The deploy gate was logging to the reply hook's file, so `deploy.log` never existed.**

- `gate-release.py` now appends to `deploy.log`. Measured: a successful deploy left `deploy.log` **absent**,
  because the gate wrote to `stop.log` — the file the handbook describes as "each reply payload, and
  `NO-REPLY-FOUND`". The decisions were recorded under a name that made them unfindable: an audit of "what
  happened at that restart?" looked in `deploy.log` and found nothing.
- New check: `a deploy is recorded in deploy.log`, which runs a real release in a throwaway project and asserts
  the file exists holding the restart command.

## 2026-11-24.26

**The reset never ran, so the ledger lied about the last task — and the test evidence was destroyed.**

- `reset_for_next_task()` used `(.*?)(?=^## )`, which needs a `## ` heading **after** the section. `WORKFLOW.md`
  ends with `## What I understood`, so the substitution matched nothing: every release left the previous
  task's answer in place, and the next session read `Asked: round the total` as its own task. Measured on a
  real released project, then fixed and asserted — a release now wipes the answer.
- The same section holds `Tested:` and `Log:`, so wiping it destroyed the only record of what was run. The
  Release page records what a user saw, not what was tested. Those two lines are now carried forward under
  `### Last release (<stamp>)`, while the answer itself is replaced. Both behaviours are asserted.
- Two new checks: `a release wipes the previous answer`, `the test and log lines survive the release`.

**Still open, from the same audit:** `gate-release.py` writes its decisions to `stop.log` — the reply hook's
file — while `deploy.log` belongs to `smoke-after-restart.py`. A successful deploy therefore leaves `deploy.log`
absent, so the deploy ledger exists under the wrong name.

## 2026-11-24.25

**One command installs or upgrades every project in a folder, and the sheet is three steps shorter.**

- `install.sh <folder>` now installs into **every enrolled project under it** and prints one table. The same
  command upgrades them. Measured before: five projects meant five commands and five `--check` runs, which is
  where "which copy is stale?" gets answered by hand or not at all.
- `install.sh --check <folder>` prints one row per project — `current` or `N file(s) behind` — and exits 1 if
  anything is behind. Two bugs found building it: `set -euo pipefail` read "this copy is behind" (exit 1) as a
  crash and stopped after the first project, and taking `tail -1` captured the "Upgrade with…" hint, so five
  stale copies were reported as "All 5 OK".
- `install.sh` now writes `Docs: python3 .cursor/hooks/check-drift.py .` into `WORKFLOW.md` when absent, so the
  drift check is on without the reader editing a file. Only added when missing: a project's own choice is
  never overwritten.
- The sheet drops to seven steps: step 1 is one command for the whole folder, step 1b (upgrade) is gone
  because it is the same command, and step 7 no longer asks anyone to add a line by hand.
- Step 4 says **"Do not edit any file"** and asks for the word `approve` in the chat — the agent records the
  line itself. It contradicted `rules.mdc`, which has forbidden telling the reader to edit `WORKFLOW.md` since
  `.13`, and the guide is the document people actually read.
- The opening picture now shows the full flow in four stages and states **which document is the ledger**: the
  Release page and "Things that have bitten us" are appended; `WORKFLOW.md` is a state file and is wiped.

## 2026-11-24.24

**The instruction sheet no longer asks anyone to paste a prompt.**

- Step 3 now says *"You do not paste anything"*: `first-run.py` sends the survey task as
  `additional_context`, so a new window arrives already knowing what to read and what it may not do until the
  documents are filled.
- It lists what the reader should see happen, in order, and states what the installer **can never do** — write
  the documents. It has no idea what the code means; it creates templates and asks the AI to fill them.
- Prompts A and B are kept, labelled **fallback only**, for an older install or a session where the injection
  did not run.
- It tells the reader to check the drawing before accepting it: if `ARCHITECTURE.md` describes a program they
  do not recognise, that is a wrong drawing and every later change would be checked against it.

## 2026-11-24.23

**Two fail-open bugs in the guards themselves: a crash, and an allow.**

- **A binary `WORKFLOW.md` crashed the gate.** `read_text()` raises `UnicodeDecodeError`, which is not an
  `OSError`, so it escaped every `except` and the hook printed a traceback instead of a decision. All 19 bare
  `read_text()` calls now pass `errors="replace"` — a state file that cannot be decoded is read as text, not
  treated as a crash.
- **A drawing that existed but could not be read counted as filled.** Measured: with `ARCHITECTURE.md`
  replaced by a directory, `is_file()` was false, the name was skipped, and a code edit was **allowed**. The
  check now distinguishes *absent* (not asked for — the opt-in rule) from *present but unreadable or empty*
  (refused, because a drawing that says nothing is not a drawing that passed).
- Both are proven by new checks: a directory in place of the drawing is refused, and a binary `WORKFLOW.md`
  produces a decision rather than a traceback.

## 2026-11-24.22

**The first job is sent to the agent, not pasted by the reader — and the changelog is now read before the
blueprint is edited.**

- `first-run.py` returns `additional_context` on the session that creates the four documents. Cursor injects
  it into the conversation, so the bounded survey — entry point, route table, schema, other files by name only
  — arrives without anyone copying a prompt out of a text file. It fires once: a repeated instruction on every
  later session would be noise.
- `needs_documents()` now requires `CHANGELOG.md` in the `Read:` claim **where a project keeps one**. Measured
  in this folder: the journal nudge, the 45-line ceiling and the "enrol is ceremony" argument each came round
  twice, because what had been tried and rejected was written there and opened nowhere. An installed project
  keeps no changelog, so nothing changes for it.
- A **filled** design document is now gated like code: editing `ARCHITECTURE.md`, `FLOW.md`, `AGENTS.md` or
  `AGENT_MEMORY.md` once it holds real content needs the restatement. A document still holding `<!-- TODO:`
  stays writable, because a new project must be able to create its own documents.
- Editing the document itself needs no `Read:` of it and no `Docs:` claim — both would be circular, measured:
  opening the file you are about to save proves nothing.
- `projectHook` is **enrolled**: it carries `WORKFLOW.md`, so its own blueprint is protected by the gate it
  ships. Verified: with the restatement emptied, an edit to `ARCHITECTURE.md` is refused.
- `nudge-reply.py` refuses a reply that claims a verification (`N passed`, `0 mismatches`, `I verified`) when
  no `Shell` command ran in that turn. Measured: three such claims were made in one session — "0 mismatches"
  before the counts were compared, a changelog described before it existed, and "232 passed" while the
  blueprint was stale.

## 2026-11-24.21

**The gate now proves the document was opened, not just claimed.**

- `gate-understanding.py` reads the session transcript and refuses a code edit when the design documents it
  requires were never opened in that turn. Measured first: in one session both documents were written and
  then never reopened — zero `Read` calls — while the hooks kept being edited, and every check passed.
- `AGENTS.md` is exempt: Cursor injects it with no `Read` at all, so requiring one would refuse correct work.
- No transcript means "cannot tell", which allows. A guard must not block on a file it cannot see.

## 2026-11-24.20

**Three checks now guard the kit's own documents, and a silent failure in the drift check is closed.**

- `verify.sh` runs `check-drift.py` against the kit's own folder, and asserts every line count the documents
  state — in **both** forms, a table row and a prose sentence. The first version read only the table, and six
  stale counts in `ARCHITECTURE.md` were invisible.
- Every `` `name()` `` in the documents must have a `def name` in the code. Measured: `FLOW.md` named
  `first_run()`, which does not exist — the real functions are `project_for()` and `main()`.
- **The drift check could be silently off.** `record_documents()` wrote to `<project>/.cursor/hooks/.doc-hashes`;
  when the hooks lived elsewhere the directory did not exist, the write raised, and `except OSError: pass`
  swallowed it. No baseline means the staleness check never runs and never says so. It now creates the parent
  and logs `DOC-HASH-WRITE-FAILED` when it fails.
- A restart whose unit resolves to no project is logged as `NO-PROJECT-FOR-UNIT`, which was previously
  indistinguishable from "not enrolled".

## 2026-11-24.19

**The journal nudge is deleted, after being measured.**

- `nudge-reply.py` no longer asks for the journal when a reply mentions a time. Across 417 real replies it
  fired 24 times; after the fault word list was tightened to system words, **eight of the last nine were the
  agent describing its own work** and none was a real bug report. A reader describes a symptom, not a clock.
- Principle 7 in `rules.mdc` still says to read the log for a reported fault. What was removed is the guess
  that a time word meant the log mattered.

## 2026-11-24.18

- The instruction sheet's first prompt now asks for a **bounded survey** — entry point in full, route table,
  schema, other files by name only — and allows `unknown — <what you would need to check>` as a correct entry.
  Measured: installed onto 37,173 lines, the template said "this is the first job in a new project" and
  demanded every heading be filled before any work.

## 2026-11-24.17

- `first-run.py` writes templates that speak to a codebase that **already exists**, instead of claiming the
  project is new.

## 2026-11-24.16

**A plan agreed is not a deploy agreed.**

- `approve` agrees the work; `deploy` authorises the restart. Two words, two flags, neither able to do the
  other's job. Measured: one `approved` covered both, and a plain `proceed` shipped release 185.

## 2026-11-24.15

- The approval word accepts every form a person uses — `approve`, `approved`, `approves`, `I approve` — while
  still refusing `approval`, `unapproved`, `not approved`, `yes`, `ok` and `go`. Measured: a reader typed
  `approve` and nothing happened, because only `approved` was accepted.

## 2026-11-24.14

- **The approval survives later messages.** It lives in its own file and is spent only when the gate uses it.
  Measured: a reader typed `approved`, then `thanks`, and the approval was gone before the agent could use it.
- A hook's own complaint is never recorded as the reader's prompt — it used to overwrite the word.

## 2026-11-24.13

- `rules.mdc` states how approval is given, and forbids telling the reader to edit `WORKFLOW.md` by hand. The
  rule and the hook had disagreed: the gate accepted the chat word while the rule sent the reader to an editor.

## 2026-11-24.12

- The reply ceiling is **70 lines**, not 45. Measured over 52 real replies: 45 refused 19% of them, including
  four answers of 46–50 lines that had to show a change, its test and a caveat. At 70, 11% are refused and
  every one is genuinely long.

## 2026-11-24.11

- The chat approval is restored after being lost in a re-stage, with a test that fails if the whole feature
  goes missing again.

## 2026-11-24.10

- `gate-understanding.py` fails closed, and a malformed path is refused rather than crashing. Measured: a
  null byte in `tool_input.path` crashed the gate, and `failClosed: false` let the unchecked edit through.
- `read:` must name a section; `Docs:` must say what the change wrote into a document.

## 2026-11-24.9

- `remember-prompt.py` is executed by the suite; previously only its registration was checked, so a break in
  the hook that feeds the ambiguity rule would have gone unnoticed.

## 2026-11-22.8 and earlier

- Upgrades: `.kit-manifest`, `--check`, removal of files a kit no longer ships, `VERSION`.
- `FLOW.md` is written on first run and gated like the drawing.
- `check-drift.py`: file-map line counts and `file:line` citations compared against the code.
- The 45-line rule written into `rules.mdc` — it had been enforced while unstated.
- Three false-positive defects fixed in `nudge-reply.py`: any prompt under 12 words counted as ambiguous (89
  of 169 real prompts), a quoted phrase counted as a fault report, and the hook read the agent's private
  reasoning instead of its reply.
- `install.sh` merges into an existing `hooks.json` instead of replacing it, keeps the firm's own entries, and
  drops its own stale registrations.
