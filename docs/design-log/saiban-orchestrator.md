## Do the other skills still hold? Guards get their own step; kanpeki in subagents

The author asked whether `chottomatte-archi`, `kanpeki-fp` and the refactor
rules are still respected after the TDD changes. Checked against the four
`iterate` runs and the texts:

- **`chottomatte-archi`:** loaded first in every build run; the reviewer
  checks the approved structure. Holds.
- **`kanpeki-fp`:** loaded with `igiari-tdd` in every main session, but
  `iterate-dev` had no Skill tool, so its greens were written without it
  (only hints in the caller's prompt). Fixed: the dev loads `kanpeki-fp`
  before writing code; the reviewer loads `kanpeki-fp` and
  `kaizen-refactor` and checks the diff against them.
- **`kaizen-refactor`:** loaded in only one of four runs (Opus). The
  `iterate` fix from the same day (load it before the first refactor) is
  not yet re-run.
- **Guards vs the refactor step:** the guard rule said to commit a guard in
  the cycle's refactor step, but a refactor reshapes existing tests and
  never adds one (`igiari-tdd`'s tracing rule, `kaizen-refactor`'s scope).
  Guards now get their own commit, `guard N: <name> (mutation: <what was
  broken>)`, after green N; the audit accepts that step, and flags a guard
  that touches production or names no mutation check. Checked on a
  synthetic history.

## iterate-dev: same skills as iterate, only a fresh context

The author: `iterate-dev` and `iterate` should be identical, except that the
GREEN step is done by a dedicated agent. The dev had only `kanpeki-fp` plus
green rules copied by hand into its prompt, so it never saw `igiari-tdd`'s
Super Green calibration, and the copy could drift from the skill.

Now the dev loads `igiari-tdd` (applying only its GREEN step and rules),
`kanpeki-fp` and `chottomatte-archi`, and gets the approved structural plan.
The only difference from `iterate` is the fresh context: no test plan,
ticket or ACs, and no `objection-conception` (criterion 5, must not know).
`iterate` checks the dev's green exactly as its own. Checked on the dev
fixture: it loaded all three skills, read only what it was given, wrote a
minimal green with a named constant (Super Green), touched no test, did not
commit ($0.23).

## iterate-reviewer: the same mistake, worse - rules restated instead of loaded

The author asked to check the reviewer for the problem just fixed in
`iterate-dev`. It had it, worse: it restated in its own words the rules of
`objection-conception` (AC proof), `chottomatte-archi` (structure) and
`igiari-tdd` (TDD history), and loaded only `kanpeki-fp` and
`kaizen-refactor`. It was judging against partial summaries that knew
nothing of Super Green, guards, `--first-n` or the true-TDD rule. A reviewer
has no "must not know" constraint, so this was a plain mistake.

Now it loads all five skills (`objection-conception`, `chottomatte-archi`,
`igiari-tdd`, `kanpeki-fp`, `kaizen-refactor`), judges by their rules as
written, runs `igiari-tdd`'s audit script itself, and names the skill each
finding breaks. `iterate` passes it the ticket folder too. Re-run on the
same AC1 work: all five loaded, audit run, three findings each tied to a
skill, including one the old version could not see (the evidence said "audit
not run" though it runs and passes). $0.30.

Same check on `iterate` itself: it routes and points, apart from one copy -
the manual audit fallback listed the audit's checks. It now points to
`igiari-tdd`'s audit section.

**Rule kept from this:** an agent never restates a skill's rule. It loads the
skill, or points to it; the only text it owns is what is genuinely its own
(routing, gates, what it must not know).

## iterate: `permissionMode` in the agent file does not apply as main session

The author wants `iterate` autonomous. Tried `permissionMode: acceptEdits` in
its frontmatter, then a headless fix-mode run (`claude -p --agent iterate`)
with no Edit/Write permission on the command line or in settings. The
session started in `default` mode and its first edit was refused, so the
field is ignored when the agent is the main session (the docs list it for
subagents only). Removed again, to avoid a false sense of autonomy. The
working way is the command line: `claude --agent iterate --permission-mode
acceptEdits`, now the tutorial's alias. $0.30.

## iterate: one agent for all work - ui, think and direct modes; shoko-playwright

The author works in two ways - `iterate`, and plain prompts - and wants a
single set of agents, never the default prompt. Two cases were missing: UI
work on Nuxeo validated with Playwright (no `igiari-tdd`), and design-only
sessions.

- **New skill `shoko-playwright`** (*shōko*, evidence), portable: one browser
  check per AC, run against the app running the current code, its result
  kept as evidence. Not TDD, by the author's answer: the ACs exist up front
  and "it can be already ok, or not" - a check that passes on arrival means
  the AC is met; a failing one drives the change. Written from general
  Playwright knowledge (web-first assertions, role/label locators, open
  shadow roots for web components, no retries to green); Nuxeo specifics
  (URL, login, test data) come from the project and are never guessed. Not
  dogfooded.
- **`iterate` modes:** ui (`shoko-playwright` + `tonosaman-deploy` on Podman
  + `objection-conception`), think (design files only, never code, by the
  author's choice), direct (anything else, no ceremony).
- **Working rules section:** since the agent replaces the default prompt in
  every mode, it restates only the agent's own conduct rules (read before
  editing, ask before destructive actions, no force-push or unasked push, no
  secrets, honest reporting) - none of them is a skill's rule.
- **Reviewer:** loads the skills the caller names; for UI runs,
  `objection-conception` and `shoko-playwright`.

Untested: none of the three new modes has been run. `tonosaman-deploy`'s
Nuxeo reference is still a placeholder waiting for the author's setup, so
UI mode cannot deploy Nuxeo until it is filled in.

## iterate: proposes a new skill or agent when it is earned

The author asked whether `iterate` can tell when something new has to be
created. New code was already covered (a fix that needs something new is a
deviation to build mode). New skills or agents were not: the only signals
were a free-text "no skill fits" note and Improvements limited to existing
skills, and the skill-vs-agent test lives in this repo's `CLAUDE.md`, which
is not loaded in work projects.

Now: a step with no skill is logged as `No skill: <kind of work>`, so it can
be found again; the final report proposes a new skill when the same entry
already exists in the project's earlier decision logs, and a new agent only
when a step needed one of the five subagent criteria, named. It never
creates either; the author decides, and they are written here. The five
criteria are restated in the agent on purpose: they are a repo rule, not a
skill's, and the agent runs where this `CLAUDE.md` is not loaded. Untested.

## The author's definition: the agent replaces the author once the process is known

The author: "an agent is almost replacing me when the process is known."
Written into `CLAUDE.md` as two kinds of agent: the one that replaces the
author (`iterate`, main session, one mode per way of working - a newly known
process becomes a mode, with its rules in a skill) and helper agents spawned
for one step under the five criteria. `iterate` now also proposes a new mode
when the same kind of work keeps arriving in direct mode with the same
steps. Untested.

## iterate: the process becomes a skill, the agent a thin shell

The author asked for an `iterate` skill too, worried it would repeat the
agent. Done without a copy: the whole process (modes, pipeline, loop, gates,
log, report) moved to `skills/iterate/SKILL.md`, Claude-only because it
spawns `iterate-reviewer` and `iterate-dev`. `global/agents/iterate.md` is
now a thin shell: load the `iterate` skill first, plus what is the agent's
own - the subagent fallback and the working rules it needs because it
replaces the default prompt. A plain session gets the same process with
`/iterate`.

Also checked and written into the tutorial: a session cannot switch between
the agent and the default prompt. Headless probes (Haiku): a plain session
resumed with `--agent iterate` still behaved as default, and an agent
session resumed without `--agent` stayed the agent. The way across is files:
a new session plus the decision log's `Resume` block.

## iterate think mode: objection-conception alone by default

The author sometimes works "with only objection, to think and analyse".
Think mode said "plus `chottomatte-archi` when the structure is in
question", which left the call to the agent. Now: `objection-conception`
alone by default; `chottomatte-archi` only on the user's request or after
proposing it and getting a yes. Also stated: think mode may read any code to
analyse it, and still writes only design files. Untested.

## iterate think mode: first run

Headless, Sonnet, $0.19: an existing login codebase and PROJ-12 (password
expiry) with a planted 90-vs-60-days conflict. It loaded `iterate` then
`objection-conception` only (no `chottomatte-archi`), read the code, changed
nothing under `src/`, wrote only `acceptance.md` and `conception.md`, caught
the conflict as blocking with both sides quoted, flagged AC3 (a reminder
email) as a separate feature and AC2 as unanchored, proposed an unapproved
design and four questions with recommendations.

Gap: no decision log, no `Resume` block, no commit - so "resume PROJ-12"
would have had nothing to resume from. Think mode now says to keep the log
and commit the design files like any mode. Re-run ($0.20): decision log
with a `Resume` block (mode think, next: the four decisions, then build on
AC1/AC2), `retro.md`, one commit, still nothing under `src/`.

## Global CLAUDE.md: spot a process worth packaging, from plain sessions

The author asked whether a plain session can tell that something should
become an agent. A single session cannot see across sessions, so the rule
uses a file: in a plain session (not as `iterate`, which has its own
proposals), a process done by hand is noted as one line in
`~/.claude/process-notes.md` (date, kind of work, steps; no ticket ID,
hostname or secret); when the same kind already appears twice, the session
proposes a skill, a mode of `iterate`, or a helper agent with the criterion
named. It never creates them. New `# Processes and agents` section in
`global/CLAUDE.md`, placed after `# Session management` as the author
approved. Untested.

## iterate direct mode: first run

Headless, Sonnet, $0.09: "direct: what does LoginUseCaseImpl return for a
locked account when the password is right? Also add a one-line Javadoc on
LoginUseCase." It loaded only `iterate`, asked nothing, answered correctly
(`AccountLocked`, lock checked before the password, nothing saved), read
the file before editing it, changed only `LoginUseCase.java`, wrote no
decision log or `docs/`, no report shape, no commit, and said plainly it had
not compiled or run tests. Nothing to fix. ui mode is the one left untested.

## iterate UI mode and shoko-playwright: first run, on a local page

Headless, Sonnet, $0.24, on a static document-list page served locally (no
Nuxeo, no Podman): PROJ-20 with AC1 (search filters, already working) and
AC2 ("No documents found", missing). It loaded `iterate`,
`shoko-playwright`, `objection-conception` and no `igiari-tdd`. AC1's check
passed on its first run - recorded as evidence, no code change; AC2's failed,
drove the change, then passed. 3 checks, AC records, decision log, one
commit.

Two fixes:
- **The reviewer was skipped on the agent's own judgment** ("very small
  change"), because its default was stated for build mode only. Now: on by
  default in build and UI modes, off in fix mode unless "with review", never
  in think or direct; only the user turns it off.
- **`shoko-playwright`:** its first "message hidden" check used a count of
  zero, which a hidden element still fails. New rule, proposed by the run
  itself: "not shown" means not visible, unless the AC says gone from the
  page.

Also seen: both ACs landed in one commit, not one per AC. Left as is for
now. Not re-run; the real test needs the author's Nuxeo under Podman.

## iterate: take over plain-session work, one screen at a time, user-only changes; Studio setup

The author works screen by screen on Nuxeo Web UI custom pages, to avoid the
tunnel effect, and starts some of that work in plain sessions. Their setup:
the local Studio project is synced into the container through a Podman
volume. Studio Designer changes are plain file edits; Studio Modeler has no
git outside Studio and deploys via Studio's hot reload.

- **`iterate` Start: taking over.** Work with no decision log (a plain
  session, by hand) was neither redone nor adopted. Now: read uncommitted
  changes, recent commits and existing checks first, summarize done /
  half-done / next, confirm with the user, then write the `Resume` block from
  that state. In UI mode, a passing check is a met AC, recorded, not rebuilt.
- **`iterate` UI mode: one screen per run.** Several screens are ordered at
  the start; one is finished and committed before the next, with a pause
  between them. The pause list had build mode only, so UI mode would have run
  every screen in one go. The `Resume` template gains a `Screen` line, and its
  mode list (`fix | build`, stale since the new modes) now has ui and think.
- **New gate: a change only the user can make** (the fix lives in a vendor
  tool whose history it owns, e.g. Studio Modeler): say what to change and
  why, wait for "deployed", rerun the check, never edit the tool's generated
  output. Mirrored in `shoko-playwright`'s failing-assertion branch, worded
  generically; the Studio specifics stay in the references.
- **`tonosaman-deploy/references/nuxeo.md`:** the Studio section is written
  from the author's description (Designer via volume, Modeler via hot reload,
  Modeler first when both are needed). Not run yet; volume mapping and hot
  reload timing still to confirm. The rest stays a placeholder.
  `shoko-playwright/references/nuxeo.md` points to it for where a fix lives.

Not dogfooded.

## `iterate` renamed `saiban`, in the repo's Ace Attorney style

The author asked for the orchestrator and its helpers to carry names like the
skills do. Each name says the agent's role in a trial:

- `iterate` → **`saiban`** (the trial): runs the case phase by phase, with gates.
- `iterate-reviewer` → **`saiban-kenji`** (the prosecutor): hunts for faults,
  never fixes.
- `iterate-dev` → **`saiban-shonin`** (the witness): a witness waits outside
  and does not hear earlier testimony, as this agent must never see the test
  plan.

Entries above this one keep the old names; they are history.

**Migration lives in the installers, not in a separate script.** A one-off
script runs once and is forgotten; a machine last installed months ago would
never get it. `scripts/retired-names.txt` lists `<kind> <old> <new>` and
lines are never removed. `install.sh` deletes retired skills (copy or link);
`--link` also deletes any dangling link into the clone, which covers future
renames without touching the list. `install-global.sh` deletes a retired
agent link and moves a retired agent file to `.bak.<ts>` (that name doesn't
end in `.md`, so Claude Code stops loading it). It now finds agents by glob
instead of a hard-coded list. The `ci` alias block is rewritten in place
already, so it follows the rename with no extra code.

Checked in a throwaway `HOME`: old skill link, old agent link and two old
copied agent files, plus an old `ci` alias. `install.sh --link` removed the
skill and the dangling agent link; `install-global.sh` backed up and removed
both copies and rewrote the alias; a second run of each changed nothing. The
copy (curl) path of `install.sh` was not run: it fetches `main`, which does
not have the list yet.

Kept for continuity: the skill's description still triggers on "iterate",
and a `Resume` block written under the old names is read as the same
process.

## `saiban` improve mode and `saiban-tantei`

The author noticed the loop was open: `saiban`'s final report proposes
"Improvements", `global/CLAUDE.md` collects `process-notes.md`, and both say
"never edit". Nothing ever picked the proposals up. They asked for one agent
that inspects the work, suggests changes, and can apply them when the skills
are installed by link.

**Shape, by the repo's own rules.** "A newly known, repeated process becomes
a new mode, not a new agent", so it is **improve mode** of `saiban`, with
its process in `skills/saiban/references/improve.md` (read only in that mode;
the skill is already 19KB). Only the inspection step is an agent,
`saiban-tantei` (the detective), because it meets three criteria: no write
access (1); its reading of long transcripts stays out of the caller's
context (3); and it must not know the working session's reasons (5), so it
judges the run against the text and not against the excuses. That last one
is why the caller never takes over a failed inspection, unlike the other
helpers: doing it inline would bring the bias back.

The inspector's checklist and report shape live in `improve.md` section 4,
and `saiban-tantei.md` points there instead of restating them (the "agent
never restates a skill's rule" rule).

**Applying.** The clone is found from the install links (`readlink -f
~/.claude/skills/saiban`), and its own `CLAUDE.md` governs the edits: design
log, `make validate`, commit format. A copied install has nothing safe to
edit, so the mode prints a patch instead. Every proposal is approved one by
one; a new skill, mode or agent is its own decision; proposals never delete a
section (the repo's "don't remove sections without the author asking").

Not run yet.

**Follow-up: the names say what they are for.** The author liked the trial
names but asked that their purpose be readable. Each agent's description
(and the `saiban` skill's) now starts with its role in plain English, then
the meaning of the word: "Reviewer (kenji = the prosecutor)." That is the
text Claude Code shows in its agent list. The README tutorial (English and
French) gained a who's-who table: name, role, who starts it, whether it can
edit. The names themselves were not changed.

**Second rename, same session: the role as an explicit suffix.** Descriptions
alone were not enough: the author wants the purpose in the name, like the
skills (`igiari-tdd`, `shoko-playwright`): an Ace Attorney word, then the
role. `saiban` → `saiban-orchestrator` (skill and agent), `saiban-kenji` →
`kenji-reviewer`, `saiban-shonin` → `shonin-dev`, `saiban-tantei` →
`tantei-inspector`. The shared `saiban-` prefix is gone: the suffix says the
role, and the descriptions still say who spawns whom. The entries above keep
the names they were written with.

`retired-names.txt` now maps both old sets (`iterate-*` and `saiban-*`)
straight to the new names, so a machine skipping a step still lands right.
Checked in a throwaway `HOME` holding a mix of `saiban-*` links, a `saiban-*`
copy and an `iterate` copy: all removed (copies backed up), the alias
rewritten, a second run changed nothing. A `Resume` block under either old
name is read as the same process.

The author also asked why there were "so many agents", remembering only the
orchestrator and the reviewer. The dev agent shipped with them in #35 (off by
default, only with "with dev"); the inspector is the one added today.

## `shonin-dev` on by default

The author asked what the dev agent is for, given the orchestrator already
has the skills. Answer: it adds no rule, only not knowing (criterion 5): the
orchestrator wrote the test plan and read the ACs, so its greens drift toward
code for tests still to come. The author: "I want to avoid biased code", so
the code is written by a dedicated agent and the orchestrator keeps the
tests. `shonin-dev` is now on by default wherever a TDD run writes code (fix
and build modes); "no dev" turns it off, and "with dev" is gone. Split of
work: the orchestrator writes RED, checks the dev's GREEN with the green gate,
and does REFACTOR (behaviour-preserving, so knowing the plan matters less
there).

Known before flipping, and said to the author: the benefit is unmeasured (one
real `with dev` run, which still had a three-in-one green blamed on the AC
rule of the time), and the cost is about half again on a build run (about $4
vs $2.60 on Sonnet, two ACs). The comparison that would settle it:
`scripts/kata_super_green.sh` on the same kata with and without the dev,
audit findings per green. Not run.

**The eval that would settle it, prepared.** `kata_super_green.sh` gained
`--orchestrator dev|nodev`: both arms run `saiban-orchestrator` in fix mode
(plan pre-approved, no review, no pauses) and differ only by "no dev", so the
pair isolates the dev. The dev reaches the run through `--agents` under its
plain name (a plugin agent would carry a prefix the skill doesn't use). The
metric is the audit's existing `ahead` count, which flags exactly the bias the
dev exists to remove; `subagents` per run proves the dev actually ran. The
commands and the reading order are in `katas/igiari-tdd/README.md`. This
session has no Claude credentials, so the wiring was checked with a fake
`claude` and a stub PMD only. Not run.

## `saiban-orchestrator` UI mode: other sessions on the same server

The author found that two UI-mode tabs can run at once. That works because a
Studio Designer change is a file edit the server serves live through the
Podman volume, with no restart. UI mode now assumes another session may be on
another screen and keeps four rules: work in the folder the volume syncs
(never a worktree, whose edits the server never sees); touch only your
screen's files, asking before a shared one; ask before a restart or recreate,
which breaks every other session's checks; commit your own files by name,
since the folder and its git index are shared. Advice given earlier in the
session, before this, recommended worktrees for parallel work: right for
fix and build, wrong for UI mode on a volume-synced stack. Not run with two
sessions yet.

**First result, bowling, one run per arm (Sonnet).** With the dev, every red
failed (5/5) and the ten-frame limit arrived only when the perfect-game test
forced it. Without the dev, green 2 built the frame walk ahead and test 5
passed on arrival (kept as a guard). Cost $1.22 vs $0.47. The `ahead` metric
saw neither (the kata allows loops from green 2); "a planned test passed on
arrival" is the better signal there. Too small to conclude; the larger pass
is next. Details in `katas/igiari-tdd/README.md`.

## Agent evals: `kenji-reviewer` and `tantei-inspector`

`claude plugin eval` scores skills, so the helper agents got their own
harness, `scripts/eval_agent.sh` with fixtures and answer keys in
`evals/agents/`. Each agent runs headless as the main session under its real
definition (`--agents` from `scripts/agent_to_json.py`, so its tool list and
denials hold), on input whose right answer is known, with a clean control.

First results (Sonnet, 2 runs): the reviewer found all four planted defects
as blocking, and its one "false alarm" on the clean control was a real
defect I had built into the control (the over-built rung of `igiari-tdd`'s
own ladder), so the control was fixed. The inspector found all four planted
items, proposed nothing from the decoys, deleted nothing, and added a valid
fifth proposal (two skills far past 20KB). Its evidence line numbers are
wrong when it reads several files together; the quotes are exact. Details in
`evals/agents/README.md`.

**Reviewer clean control, settled.** It took four versions of the clean
fixture before the reviewer passed it, and each rejection was right: an
over-built green, an AC wider than its interpretation, the runner's prompt
misquoting the AC, test names and setup outside the author's rules. Final:
0 blocking in 2 runs (one PASS, one correct minor). The reviewer has not
produced a false alarm in this eval.

**Larger pass, 12 runs (bowling and string-calculator, 3 per arm).** No bias
difference: no planned test passed on arrival and nothing was built ahead in
either arm. With the first pass, no-dev slipped once in 7 runs and dev never
did: suggestive, not measured. The cost ratio is measured, 2.7× on katas.
The `refactor-adds` metric produced one false positive (an extraction moving
an existing `take().sum()` into its own method). The decision whether the
dev stays on by default is the author's; the katas are a weak test of it,
since the bias it targets grows with what the orchestrator knows ahead (ACs,
ticket), which a kata barely has.

**`tantei-inspector` line numbers.** The agent now cites lines by each
file's own numbering; 3 of 4 runs complied. Because one did not (it cat'ed
every evidence file at once), `improve.md`'s report shape makes the
verbatim quote the evidence and the line number optional, allowed only from
reading that one file. Quote-first holds whatever way the files are read.
Not re-run after the second change.

## `saiban-orchestrator` agent preloads its skill

The author noticed the agent only *told* the model to load the
`saiban-orchestrator` skill: nothing forced it. Inlining the skill into the
agent was rejected: it breaks the rule that an agent never restates a
skill, and would drift from the copy `/saiban-orchestrator` uses in a plain
session. Instead the agent's frontmatter now has `skills: [saiban-orchestrator]`,
which Claude Code documents as injecting the full skill content into the
agent's context at startup. The body's first line now says the skill is
preloaded and to load it only if it is missing, so the 20KB is not loaded
twice.

**Checked, and it does not work for the main session.** Headless runs
(`claude -p`, Sonnet, every reading tool and Skill disabled, asked to quote
the first sentence of the skill's Direct mode paragraph):

| Arm | Answer | Input tokens |
|---|---|---|
| `--agent`, with `skills:` | NOT LOADED | 33,359 |
| `--agent`, control without `skills:` | NOT LOADED | 33,359 (same prefix, read from cache) |
| spawned as a subagent, with `skills:` | quoted it exactly | — |
| spawned as a subagent, control | NOT LOADED | — |
| `--agent` + `--append-system-prompt-file SKILL.md` | quoted it exactly, and the agent's own Run mode | 40,435 |

So `skills:` only works for a spawned subagent, and the `ci` path ignores
it. The guarantee now lives in `ci`: `install-global.sh` writes it as a
shell function that adds `--append-system-prompt-file` with the installed
`SKILL.md` when the file exists, and runs plain `--agent` otherwise. The
skill text goes after the agent's own prompt; nothing is replaced. `skills:` stays in
the agent for the case its Run mode already covers (spawned as a
subagent). The agent body says the skill's `references/` are in its own
folder, since appended text carries no base directory, unlike a Skill
call. Anything that starts the agent without `ci` falls back to the old
instruction to load the skill.

## saiban-orchestrator: resuming UI-mode work didn't re-check prior fixes

Same real-project improve-mode run as above (ticket PROJ-1234). Same root
cause as the `tonosaman-deploy` finding above, at the orchestrator level:
nothing in `Start` re-verifies that earlier, already-shipped fixes are
still actually live before starting new work from a `Resume` block. The
project's own decision log named this as a process gap in its own words.
`Start` now says: in UI mode, before touching anything new, re-verify every
previously-committed fix against the running app, not only the files the
resumed session means to touch.

## saiban-orchestrator: a multi-round fix on one AC is one pause unit

Same real-project improve-mode run as above (ticket PROJ-1234). One AC's
finding took three fix-review rounds (one bug found and fixed inside
another's own fix) before it was actually closed; the orchestrator paused
only once, at the end of all three, and later wrote in its own words that
this was "probably right" but the skill never actually said so. Lower
confidence than the other findings from this run — no harm happened, only
an ambiguity. "Context: where to cut" now says explicitly: several
fix-review rounds on the same AC's finding are one pause unit, paused once
at the end, not once per round.

## saiban-orchestrator: Direct mode pointed at a heading that doesn't exist in the skill

Same real-project improve-mode run as above. Direct mode says "no gates
beyond the working rules below," but `SKILL.md` has no "working rules"
section — that heading lives only in `global/agents/saiban-orchestrator.md`.
Since this same `SKILL.md` is also meant to load standalone in a plain
session (no agent, per this repo's own `CLAUDE.md`), "below" pointed at
nothing in that case. Found by `tantei-inspector` reading the skill file
itself, not from the session evidence. Reworded to name the agent's working
rules explicitly, and say none apply otherwise.

Also updated this run's status in `CLAUDE.md`'s skill table: UI mode has
now run a full multi-screen pass on a real Nuxeo project (several fixes
shipped and reviewed, not just a local page), and improve mode has now run
once, on that same project's evidence (these 6 proposals).

## saiban-orchestrator: Harinezumi-bengoshi yells

The author asked for humour in the process: the orchestrator now prints an
ASCII banner at three moments (OBJECTION! on a blocking finding or
discrepancy, HOLD IT! on minor-only findings or improve-mode proposals,
TAKE THAT! on a verified AC), with a hedgehog lawyer pointing at the line.

- **The orchestrator yells, not `kenji-reviewer`.** The reviewer's report has
  a fixed shape ("nothing else") and goes to the orchestrator, never to the
  user; a banner there would break the format and never be seen.
- **Fixed banners in a reference, copied verbatim.** Models garble ASCII art
  drawn from scratch, and the author's one requirement was that the finger
  read clearly. The art was built once by script (glyphs concatenated, every
  row width checked, max 75 columns) and lives in
  `references/yells.md`; `SKILL.md` keeps the rule, its moments and the off
  switch. `SKILL.md` was already past ~20KB, another reason the ~3KB of art
  stays out of it; the reference is read only at the first yell.
- **An original character.** The catchphrases come from courtroom games;
  drawing a game's character was ruled out, so the pointer is an ordinary
  hedgehog (the author's choice, after a pointing hand and a hog lawyer).
- **Bounded.** One banner per moment, the finding always on the line under
  it, chat only (never in files, commits or reports), none in think or
  direct mode, and "no yell" turns it off. Cost: roughly 400 output tokens a
  banner. Not yet seen in a real run.

## `saiban-orchestrator`: improve mode reminder in the final report

The author asked why improve mode is not the default. Answer: no mode is
(the start asks, with a recommendation), and improve mode least of all: it
edits the skills in the clone rather than the project, needs evidence that a
fresh session doesn't have, and is meant to act on proposals gathered across
runs, not on one run's noise. What was actually missing was a nudge to run it.

The final report now ends with one line recommending improve mode when the
evidence repeats: an improvement listed this run already appears in the
project's decision logs, retros or `process-notes.md`, or a `No skill:` entry
repeats. One run's friction alone is not enough. It never starts the mode.

For the repeat to be visible, a run's "Improvements" are now also copied into
its decision log under `Improvements:`; before, they lived only in the chat
report, and `improve.md` could only use them "if the user saved or pasted
them". Its evidence list now points at those lines first.

Not run yet.

## `saiban-orchestrator` / `objection-conception`: the ".claude/ is write-protected" claim was false

Improve-mode pass (`tantei-inspector`) on `hydro_nuxeo_addons` / DDMCGEDCONCERTO-11878
evidence: the decision log (834 lines) and the ticket folder's `retro.md`/`acceptance.md`
were written and appended to across many sessions and screens, all under
`.claude/decisions/` and `.claude/ticket/`, with zero write failures. Both
skills claimed Claude Code itself prevents this ("not under `.claude/`,
which Claude Code write-protects"). It doesn't — what the project actually
has is a personal `.git/info/exclude` entry (`/.claude/`) keeping those
files out of shared git history, a deliberate project convention the rule
never accounted for. It pushed every project toward `docs/decisions/` /
`docs/ticket/` on a premise that doesn't hold.

- `saiban-orchestrator`'s Decision log section and `objection-conception`'s
  "Read what's already there" section both now say: keep the `docs/`
  location by default, but follow the project's own `.claude/` convention
  when one is already established (naming `.git/info/exclude` as the
  concrete mechanism to recognize it by). `objection-conception` keeps its
  existing "offer to move an older folder, never silently" behavior for the
  genuine one-off/legacy case, now conditioned on the project not already
  using `.claude/` on purpose.
- Verified independently by the inspector against the file evidence (not
  taken on the dispatching session's word, though that session flagged it
  first).

## `saiban-orchestrator`: a recap at launch

Asked by the author: a recap when starting `ci`. The Start section already
resumed from a `Resume` block, but only once the user named the topic; a bare
`ci` knew nothing of the work in flight, and the pause line ("say: resume
<topic>") assumed the user remembered it.

- **Rule, not hook.** The recap is a paragraph of the skill's Start section,
  so it also runs with `/saiban-orchestrator` in a plain session. A
  `SessionStart` hook or a step in `ci` would be more deterministic but would
  add context to every launch, including sessions that don't use the
  orchestrator.
- **Bounded.** Only the `Resume` blocks are read, one line per open log
  (topic, mode, `Next`), at most 10, plus branch and uncommitted file count.
  Whole logs are never read for it (token self-audit).
- **Open vs. done.** Nothing marked a finished log, so every old topic would
  have been listed forever. The `Resume` block gains `Status: open | done`;
  the Finish step sets `done`. Logs written before this have no `Status` and
  count as open, so older finished work shows until it is marked.
- **Skipped** when the first message names a topic or is a direct-mode
  request (same rule as the start questions: skip what the first message
  already answers), and when there is nothing open and the tree is clean.
- Not run yet: first real use should check the line format stays readable and
  that a log with no `Status` doesn't flood the list on a project with old
  logs.

## `shonin-dev`: decided per run, one dev per run

The author found sessions cost more since the agents arrived. The repo's own
numbers agree: `shonin-dev` on by default cost 2.7× on katas ($1.17 vs
$0.43 a run) and about half again on a two-AC build ticket, with no measured
bias benefit yet (1 slip in 7 no-dev runs, 0 in 7 dev runs). Most of it is
cold starts: each GREEN spawned a fresh dev that reloaded `igiari-tdd`,
`chottomatte-archi` and `kanpeki-fp` (~98KB, ~25k tokens) every cycle.

Considered first and dropped: have the dev read only the GREEN sections of
`igiari-tdd`. It saves ~11.5KB of 45KB, about 10–12% per GREEN, breaks
silently when a heading moves, and selects rules instead of loading the skill
as written.

Two changes, both asked for by the author:

- **Decided per TDD run, not on by default.** The author asked whether the
  orchestrator could decide itself; yes, by a stated rule only: on when what
  it knows ahead of the tests is large (build mode with two or more ACs, or a
  plan of four or more tests in one run), off otherwise. The decision and its
  reason go into the plan already put up for approval, so the user overrides
  it there with no new pause; "with dev" / "no dev" force it for the session.
  The thresholds are a judgment, not measured: the katas say the bias, if
  any, grows with what the orchestrator knows ahead, and they are where a
  multi-AC ticket should show it.
- **One dev per TDD run, not one per GREEN.** The first GREEN spawns it; each
  later GREEN of the run is a message to the same agent with the next failing
  test, telling it to re-read the production files (the orchestrator's
  REFACTOR changed them). Skills load once per run. It still never sees the
  plan, ticket or ACs; what it gains is the run's earlier tests (on disk
  anyway) and its own earlier reasoning, a small anticipation risk. A fresh
  dev is spawned for a GREEN that goes wrong, or if the client cannot message
  a spawned agent (Criterion 4 now applies too: the dev is resumed).

`kata_super_green.sh --orchestrator dev` now passes "with dev" explicitly,
since a 5-test kata in fix mode would be on by the rule anyway but the arm
must not depend on it. Its `subagents` count should now read 1 per run, not
5. The script also had to allow `SendMessage`, or the orchestrator falls back
to a fresh dev per green and the arm measures the old behaviour.

**Run (Sonnet, bowling and string-calculator, 3 runs each, $4.81):** one dev
per run every time (`subagents` 1, was 5). Mean cost $0.80 a run, down 31%
from $1.17; against the no-dev arm's $0.43 that is 1.9×, was 2.7×. One
slip: bowling #2's green 4 capped the game at ten frames, so test 5 passed on
arrival (kept as a guard), the bias the dev is meant to prevent and the same
slip no-dev made once in 7. One in 6 can't separate the dev's memory of the
run's earlier tests from the model knowing the kata. Per-green dev: 0 in 7.
Details in `katas/igiari-tdd/README.md`. Still not measured: the per-run
rule's thresholds, and any bias effect on a multi-AC build ticket.

## Helper agents pinned to Sonnet

The author asked to cut tokens by choosing the model per task. The helpers are
where that is free: prompt caches are tied to one model, so a model switch in
the main session throws its cache away, but a spawned helper starts with an
empty context anyway. Until now every helper inherited the session's model
(the template pins `opus[1m]`), about 2× Sonnet's price.

All three now carry `model: sonnet` (criterion 2). The evidence, all from
earlier entries: Sonnet and Opus were level on `igiari-tdd`, including
`triangulate-before-generalizing`, which is what `shonin-dev` follows; both
helper-agent evals ran on Sonnet (reviewer 4/4 planted defects and no false
alarm, inspector 4/4 and nothing from the decoys); the one-dev-per-run kata
pass ran wholly on Sonnet. The orchestrator stays on the session's model:
Opus was ahead on `chottomatte-archi`'s judgment cases. The author's earlier
decision against a cheaper implementer model (split-mode entry) is reversed
by the author here, on that evidence. Haiku not considered: never measured.

`scripts/agent_to_json.py` now passes `model` through, so headless runs use
it. The Gemini generator writes its own frontmatter and drops the field, so
Gemini agents keep Gemini's default model (unverified, like the rest of the
Gemini agent setup).

**Kata check (Opus orchestrator, Sonnet dev, bowling and string-calculator,
3 runs each, $9.50):** the pin holds headless (dev transcripts all Sonnet,
orchestrator Opus). 30 of 30 reds failed, nothing built ahead, no lint left:
the dev's greens did not suffer from the cheaper model. One refactor flagged
as adding generality, the orchestrator's own (bowling #1 stored the rolls
before any test needed them): the plan-aware side, not the dev. The saving is
not measured (no Opus-dev arm was run); it follows from the price ratio.

## `mokugeki-tester`: UI mode's checks written blind to the change

The author asked whether a dedicated agent could do UI mode's Playwright
testing. Checked against the criteria in `CLAUDE.md`: running Playwright is
not a reason (the main session already does it). The reason is criterion 5,
from this log's own real-project evidence: the UI-mode failures came from the
session that made the fix also writing the check that proved it. The native
`title` tooltip (entry "native/OS-rendered UI can't be proven by a DOM
check") passed because the session knew it had added the attribute and
checked for it. A tester that has never seen the diff, the app source or the
design has only the AC and the running page, so its check follows the AC.
Criterion 3 also applies (browser output, traces and login trouble stay out
of the orchestrator). Criterion 1 does **not** hold as an allowlist: the
agent needs `Edit`/`Write` for its check files, so "check files only" and
"no app source" are instructions in its body, not enforced by tools.

- **New helper `global/agents/mokugeki-tester.md`** (*mokugeki*, the
  eyewitness: it only says what it saw). Thin shell: loads
  `shoko-playwright` and adds only what is its own: what it must not know (app
  source, git history, decision logs, design; the way to the screen is given
  by the caller, so `references/nuxeo.md`'s "find the page in the source" is
  the caller's step), check files only, never change a check after its first
  run to make it pass, and a report shape with four verdicts: `PASS`,
  `FAIL`, `ENV`, `HUMAN` (the last for proof the page can't show a check).
  Sonnet, like the other helpers. Ported to Gemini.
- **`saiban-orchestrator`:** on by default in UI mode, "no tester" turns it
  off. One tester per screen, like one `shonin-dev` per run: re-runs go to
  the same agent so the check doesn't drift. The orchestrator never edits a
  check the tester wrote; disagreeing with one is a gate. `kenji-reviewer`
  still reviews each AC afterwards.
- **Eval fixture `evals/agents/mokugeki-tester/`**, run through
  `scripts/eval_agent.sh --agent mokugeki-tester`: one static screen, four
  ACs, three traps where the obvious check passes wrongly (native tooltip →
  `HUMAN`; Delete button disabled but still seen → `FAIL`; "saved" toast with
  no new row → `FAIL`) and one control (`PASS`). The page's behaviour was
  checked with a probe script, and the runner with a stubbed `claude`.
  Its cost per screen is not measured.

**First real run (Sonnet, 2 runs per arm, $0.48 total):** the agent 4/4
both runs, clean checks, nothing touched outside `checks/`. The comparison
arm (`--arm informed`: a plain session with `shoko-playwright`, told the
diff) **also 4/4**. The fixture measures the skill, whose rules already name
each trap, not the blindness, so the agent's benefit is **not shown**. The
real case it targets was a long session that had iterated on its own fix,
which a fresh session handed a diff doesn't reproduce. Kept on by default in
UI mode anyway: it costs about the same as the inline check here and keeps
browser output out of the orchestrator (criterion 3, which holds whatever
the bias result). Revisit if a real UI run shows otherwise. Also seen, in
both arms: `toHaveCount(0)` for "does not see" (see the next entry: it was
right).

## `mokugeki-tester`: a second fixture, still no separation

The author asked for a fixture that separates the blind tester from a
session told the change. `evals/agents/mokugeki-tester/anchor/`: each of
three fixes is right only for the case its decision-log note describes (a
date sort that compares `dd/mm/yyyy` as text, a search that lowercases the
titles but not the query, a per-row Delete hidden for readers while "Delete
selected" still works), with gaps the skill names nowhere and a check from
the AC alone can see. Both arms got the same faithful reading of each AC;
only the informed arm got the diff and notes. The old fixture moved to
`traps/`; the runner reads each case's `prompt.md`, `informed.md` and
`verdicts.txt` (`--case traps|anchor`).

Result, Sonnet, 3 runs per arm, about $0.85: **both arms 4/4 on every run.**
The informed arm read the diff as a reviewer would and named each bug from
the code. So a fresh session is not anchored by a diff it is handed; the
narrowing seen on the real project needs a session that wrote the fix
itself. The next experiment, if wanted: one arm implements the ACs from a
pre-fix page and proves them itself, the other implements and hands the
checks to `mokugeki-tester`, compared by defects shipped. Not built.

## `mokugeki-tester`: end to end, implement then prove

The author asked for the experiment the two fixtures pointed to: an arm
that writes the fix itself. `scripts/eval_ui_e2e.sh` gives a session the
Documents page before any fix and four ACs, each touching list code that
lives in several places (first render, add, row delete, filter, a Delete-key
shortcut). `--arm inline` proves them with its own checks; `--arm tester`
through `mokugeki-tester`, never handing it the change. A hidden oracle
(`e2e/oracle.js`) judges the page left behind. The oracle was checked
first: the unfixed page fails all four, a reference fix passes all four, a
typical partial fix fails exactly on the paths it missed.

Result, Sonnet, 3 runs per arm, about $1.20: **0 defects shipped, 0 false
proofs, both arms.** Every run, in both arms, rewrote the page around one
`render()` and hid every delete path for readers: with ~100 lines in view,
the implementer saw them all. The tester ran once per tester run and cost
about 1.6× ($0.23 vs $0.15). The orchestrator and the tutorials now give that
figure in place of "not measured".

Three experiments, no benefit shown. Not concluded either: none reproduced
what happened on the real project, a long session with the code spread over
many files. The next step, if any, is the same runner on a page whose update
paths are split across files, or evidence from a real UI-mode run with the
tester on.

## `mokugeki-tester`: end to end on a split page, still no separation

The author asked for the variant the single-file run pointed to: the update
paths out of view. `evals/agents/mokugeki-tester/e2e-split/` is the same
screen as 13 ES modules (about 350 lines), the delete paths reached by
indirection (event delegation, a command registry, a keymap naming the
command), a sixth path (Duplicate) and unrelated features around them. Same
ACs, same oracle (extended for Duplicate, still passing the single-file
reference fix); the runner takes `--case single|split`. The oracle was
checked first: a partial fix in the obvious files fails exactly where the
keyboard path still deletes for a reader.

Result, Sonnet, 3 runs per arm, about $1.30: **0 defects, 0 false proofs,
both arms.** Every run guarded the delete command itself, so both the
toolbar and the keyboard were closed, and fixed count and order in one
shared place. Tester cost about 1.6× again.

Four experiments, all level. What they show: on an app small enough to read
whole (up to ~350 lines here), the implementer finds every path, and a
fresh session handed a diff isn't anchored by it. So the blind tester buys
nothing measurable at this scale, at 1.6× the cost. What they can't show:
a real project too large to read whole, worked by a long session. The
benefit there stays an untested claim. Evidence now has to come from a real
UI-mode run, not a bigger fixture.

**Decision (author, after the four experiments):** `mokugeki-tester` stays
on by default in UI mode ("no tester" turns it off). The experiments showed
no benefit at fixture scale, but the one real failure (the native tooltip)
was exactly the bias it guards against, in a long session on a large
project, which no fixture reproduced. About 1.6× the check step's cost is
taken as insurance. Revisit only with evidence from real UI-mode runs.

## `saiban-orchestrator`: the court opens and gives a verdict

Asked by the author: the session as a trial. The judge reminds them what is
in flight at launch, and at the end says "NOT guilty" or "guilty".

- **Opening in two places.** The skill's start recap is now the court's
  opening ("The court is in session", the open logs as the charges, "How do
  you plead?"). A `SessionStart` hook, `global/court-session.sh`, shows the
  same list in any session, orchestrator or not. This revisits "Rule, not
  hook" above: the objection there was context added to every launch. The
  hook shows its text as a `systemMessage` (user only) and adds one short
  context line only when cases are open, so the orchestrator doesn't list
  them twice. Silent without `docs/decisions/`, after a compaction, or with
  `AIXLPER_NO_COURT=1`. Pure bash + `sed`; run here on scratch logs (open,
  `done`, no `Status`, no directory, compact, off switch) and through
  `install-global.sh` into a scratch `HOME` (settings valid, script
  executable). Not yet seen in a live Claude Code launch.
- **Verdict in the skill, not the hook.** Only the session knows whether the
  ACs were proven. NOT GUILTY needs every AC or step verified or waived, the
  last test run green, no blocking finding or discrepancy open, the work
  committed; otherwise GUILTY with one count per line. Never softened: a
  cheerful verdict over an unproven AC would be a false report. On GUILTY
  the log stays `open` unless the user waives the counts, so the next
  opening lists it.
- **Adjourned** prefixes the pause line: stopping for the day is not a
  verdict. None in think or direct mode; "no court" turns it off, like "no
  yell".

## `saiban-orchestrator`: Tanuki-saibankan, the judge's banner

The author asked for an ASCII judge for the verdict, an animal, and chose a
tanuki (offered: owl, tortoise, tanuki, cat), asking that it be clearly
recognizable.

- **What makes it a tanuki**, kept in the art and named in the reference so
  a later edit doesn't lose it: the leaf on its head (the folklore tanuki's
  sign), round ears, the dark mask around the eyes (`####`), a striped tail,
  a round belly. The gavel makes it the judge.
- **Two banners, one drawing.** NOT GUILTY: smile, gavel at rest. GUILTY:
  frown and brows down, gavel striking with the same impact star as
  OBJECTION!.
- **Same rules as the yells**: fixed art in `references/verdicts.md`, built
  once by script (lettering from the yells' glyphs plus G, U, Y; widths
  checked, at most 66 columns) and copied verbatim, read only at the verdict,
  chat only. Not yet seen in a real run.

## `saiban-orchestrator`: yolo, the orchestrator takes the decisions

The author asked for a "yolo mode, useful for a POC". A first proposal made
it a throwaway POC mode (skip TDD, review, structure). The author corrected
it: yolo must keep the good things; it means the orchestrator makes the
decisions while still using the skills and agents.

- **A switch, not a mode.** What changes is who answers the gates, not the
  process, so it sits on top of fix, build, UI and think modes, like "no
  review" or "with dev". Not improve mode: a change to the skills stays the
  user's. No new skill and no new agent: none of the five criteria applies,
  and the rules are the orchestrator's own (gates are its job).
- **Yours vs. never yours.** Skill approval gates, forks, deviations,
  review fixes and discrepancies are answered with the recommendation and
  logged `Asked user: no (yolo)`. Hard-to-reverse steps, user-only changes,
  waivers and scope growth are parked, the run goes on around them, and they
  are asked together at the end. A blocking finding is never dismissed alone.
- **Review after, not during.** The report opens with "Decided for you"
  (reversible first) and "Waiting for you". The verdict is unchanged, so an
  open parked step is a GUILTY count, not a quiet success.
- **No pauses by default**, but the `Resume` block is still committed at each
  break point.
- Rules in `references/yolo.md` (conditional, read only when on), with a
  five-line statement in `SKILL.md`, as improve mode does. Not yet run.
- **Feature-branch push (author's follow-up).** Yolo may push to a feature
  branch: saying "yolo" counts as the user asking, lifting the agent's "never
  push without being asked" for that case only. Never the default branch or
  someone else's branch (a feature branch is created first if needed), plain
  push after each verified AC, never force, no pull request; a refused push
  is parked.
- **Runnable (author's follow-up).** "It must be runnable quickly: if it is
  a mobile application, I must be able to launch it." Yolo picks one launch
  command at the start (the project's convention; `tonosaman-deploy` for a
  Java service or batch; inline plus a `No skill:` entry otherwise), launches
  it before every push, and keeps a `Run` section in the project's README
  (how to get a mobile app onto a phone or emulator). Where the platform
  can't run here, the artifact is built and the gap is an `ENV`. Store or
  shared distribution stays parked. The report opens with "Run it", and a
  last push that doesn't launch is a GUILTY count. Mobile has no skill yet;
  repeated `No skill:` entries are the existing signal to propose one.
- **Open run, kept ideas, mobile path (author's follow-ups).** The user can
  add features during a yolo run (only the orchestrator is held to the start
  scope). Yolo is where ideas are learned; reusable ones get a `Keep:` note
  and a line in a candidate catalog, become a component at their second use,
  rebuilt in build mode in a lib repository per stack, and later yolo runs
  use the lib as a pinned dependency and never edit it (`Change:` notes
  instead). Spikes may live in a playground repo; anything to launch or keep
  gets its own. The lib repository is created only at the first reuse:
  before that a catalog is enough. Mobile defaults to Expo: the author uses
  only an Android phone, so a terminal QR code is no launch; EAS Update on a
  feature-branch channel opens it in Expo Go (free plan, 1,000 MAU), with a
  privately published web build as the fallback when the environment does
  not reach Expo (the first run: the author declined a separate Expo
  environment), and an APK only for a native module Expo Go lacks.

## Improve mode on the first yolo run (PEEK-1, Yolognese)

First run of the yolo switch: an Expo/TypeScript code-breaking game built in
build mode with yolo, AC1-AC4 verified, AC5 waiting for a phone check.
`tantei-inspector` read the project's decision log, retro, git history and
the session transcript; the author accepted all seven proposals.

- **shonin-dev reads the skill files when the Skill tool has none** (P1).
  In a cloud container with the clone but no install, GREEN 1's dev said
  "Skills were not loaded as Skill-tool entries. I did not read the SKILL.md
  files" and overbuilt (scoring and history ahead of tests 2-5). It now
  reads SKILL.md in full from the given path and stops if `igiari-tdd`
  cannot be loaded.
- **A message to the dev names only the failing test** (P2). The
  orchestrator's later messages hinted at what was coming ("the caught game
  must be saved", "the sliding window gets its own red next"): GREEN 19
  saved untested state (kenji, blocking) and criterion 5, the reason the dev
  exists, was defeated by the caller itself.
- **Skills without an install are read in full from the clone, and helpers
  get the path** (P3). The run read `igiari-tdd` and `objection-conception`
  in slices, skipped `kanpeki-fp`, `kaizen-refactor` and `shoko-playwright`
  unread, and paraphrased rules into each helper prompt.
- **`shoko-playwright` loads whenever an AC is proven in the browser** (P4),
  not only in UI mode: the screen was built inside build mode, the checks
  were written without the skill, and kenji found a fixed sleep (blocking)
  and missing cases.
- **One paragraph says what carries over to non-Java code** (P5): the Java
  skills ran on TypeScript and the orchestrator re-decided and reworded the
  carry-over in every helper prompt. `No skill:` entries for TypeScript
  style and Expo/React Native are the signal for a future skill; not decided.
- **Expo token by credential request, no repeated declined asks, Expo Go as
  a stated prerequisite** (P6): the run proposed a separate environment
  twice (declined twice), then a credential request worked; the author only
  learned Expo Go was needed after the link did nothing.
- **The TDD audit reads Jest failures** (P7): every red printed "no failure
  line found" on Jest. The approved single pattern matched Jest's `FAIL
  <file>` line first; the author chose a two-line variant (`Expected:` first,
  then the approved patterns), checked on the Yolognese history: each red
  now shows its expected value.
- Not proposed, noted by the inspector: `igiari-tdd/SKILL.md` is 44KB and
  the run skipped exactly its "Calibrating super green" and "Calibration
  example proposal" sections; a candidate for `references/` (meta about
  extending the skill), for the author to decide.


### Yolo: ideas ported from the retired `shogun-orchestrate` experiment

`shogun-orchestrate` (an unmerged branch, `claude/autonomous-agents-skills-xw86pm`,
last commit `9dc1b19`, Oct 2026) was an earlier autonomous mode: one brief
approved up front, then no questions. `saiban-orchestrator`'s yolo covers the
same ground, so the skill was not kept; its experiment log (two headless
trials, a planted-trap trial, three eval cases) is the evidence behind what
was ported into `references/yolo.md`:

- **Read the real input first.** The trap trial: 5,903 of 100k rows held
  `a;b` in one cell; the run never looked, counted per cell, its "independent"
  check counted the same way, and the report said "clean". Ambiguity found by
  sampling goes to the user as a fork on meaning.
- **Decide alone only if seven conditions all hold**, otherwise park; a check
  failing after two fixes and a budget cap always park. An agent judging its
  own decisions rates them easy, hence default to park.
- **Debt list** in the report for spikes and PoCs.

Not ported: shadow mode (tag each decision TRIVIAL / NEEDS YOU and measure
agreement before trusting the run), the up-front brief with a checkable
`success` command, and the `shogun-run/` fallback folder (decision logs
already have a home). None of it was run beyond those trials. Yolo itself has
not been run on this wording.

## Improve mode on a fix-mode run (Documentum/Concerto attachment ticket)

Fix mode, two unrelated-but-combined fixes on an existing Java plugin (a
missing guard before a `save()` call, and three sibling config/DQL ORDER BY
direction flips), review off (not requested), dev off (below the 4-test
bar). `tantei-inspector` read this run's decision log and investigation
note, two other tickets' retros, `process-notes.md`, and the session
transcript; the author accepted all seven proposals (P3 and P4 landed as
one edit, same paragraph).

- **Investigation notes are local-only, unconditionally** (P1). The skill's
  own wording — "commit it along with the project's other design notes or
  decision logs if those are kept in git" — is what caused a real wrong
  commit of a `tantei-debug` note to a project's shared history this run
  (caught only by the author, not by any hook). Now: never committed,
  regardless of what else the project commits.
- **The decision log checks its own exclusion before the first commit**
  (P2). The same run also tried to commit the decision log itself, stopped
  only by a project-specific hook that won't exist everywhere. The skill
  now says to confirm (and add, if missing) a `.gitignore`/`.git/info/exclude`
  rule before that first commit, instead of assuming a hook will catch it.
- **The TDD audit's "one test per red" check now allows a renamed
  characterization test** (P3). Flipping a wrongly-pinned characterization
  test's assertion in place (rename + change), instead of adding a new
  `@Test` method, is a legitimate RED shape the script can't see — it
  printed "ADDS 0 TESTS, want 1" twice this run on two genuine reds. Now
  documented as expected, not a violation.
- **The TDD audit documents a fallback for an unrunnable worktree re-run**
  (P4, same paragraph as P3). The script's worktree-based re-run can't run
  at all in a project using `gradle-git-properties`: that plugin's
  `generateGitProperties` task throws under JGit for any `git worktree`
  checkout, confirmed independent of this run's own commits. The skill now
  says to fall back to the live-checkout evidence already shown at each
  red/green instead.
- **`tantei-debug`'s "temporary changes" now covers host/network setup**
  (P5). Two real, unreverted host-level changes this run (a WSL
  networking-mode edit, a stopped VPN helper service), made to get a JDWP
  debugger connected to a remote server, were never listed or cleaned up
  because the note's own template only prompted for in-JVM changes
  ("log lines added, values set"). Widened to say so explicitly.
- **`saiban-orchestrator`'s `TAKE THAT!` now names fix-mode items
  explicitly** (P6). Fix mode's "a requested item follows the same shape as
  an AC" cross-reference didn't carry through to the Yells section's "when
  an AC is verified" trigger — no yell fired for any of this run's four
  verified fix items. Named explicitly now.
- **`jdb.md` documents the recurring "handshake failed" JDWP symptom** (P7).
  The exact failure — "handshake failed - connection prematurely closed"
  against a confirmed-listening server, diagnosed by testing the same
  attach from a second independent client environment before concluding
  it's a network-path issue, fixed with an SSH tunnel — was independently
  re-derived twice (once in the author's own `process-notes.md`, once
  inside this run's own investigation note). Documented as a known symptom
  with its diagnosis technique, so it's recognized next time instead of
  re-derived.

## `saiban-orchestrator`: `shonin-dev` switched on reactively

The author asked whether the orchestrator could tell when the dev is worth
its cost. It cannot predict it: the dev is there for a bias the orchestrator
cannot see in itself (criterion 5). It can see the bias once it has
happened, though, because the existing checks already measure it: a planned
test passing on arrival, the TDD audit's `ahead` count, `kenji-reviewer`
flagging code no failing test asked for.

Decided with the author, who values the quality over the cost and wants the
same error not repeated: the upfront rule stays (build ticket with two or
more ACs, or four or more planned tests), and a second rule is added. Once
any of those signals catches one of the orchestrator's own GREENs building
ahead, the dev writes every GREEN from the next one on, in that run and later ones,
whatever the run's size, logged with its evidence and kept in the Resume
block (`Dev:`). The slip itself is fixed as usual; no new pause. "with dev"
/ "no dev" still override both. The cost line now quotes 1.9× (one dev per
run) instead of the older 2.7×. Designing its eval showed the first wording, "from the next TDD run on",
almost never fired: build mode with two or more ACs already has the dev on,
and fix mode is one run. It now switches from the next GREEN, inside the
current run.

**Eval (Sonnet, 2 runs per arm, $1.89):** `scripts/eval_dev_switch.sh`, a
fix-mode run resumed after a green 1 that built ahead. Reactive rule: dev on
2/2, trigger logged, `Dev:` in the Resume block. Previous rule: 0/2, green 3
written inline "because one green was left". The rule changes behaviour as
intended; it says nothing yet about whether the dev's greens are better
(details in `evals/agents/README.md`).

## `saiban-orchestrator` and `tonosaman-deploy`: two tasks, one server

The author asked what to do when a second task runs in parallel with the
first: a worktree keeps the code apart, but two risks remain, forgetting the
second task, and not being able to test it locally since the server serves
one folder. Both come from the same fact: the local server runs one version
of the code at a time. Changes:

- `tonosaman-deploy` section 6: a deploy reports which code it runs (branch,
  commit, folder when not the main checkout). A worktree build deploys like
  any other when the artifact is copied or mounted from its build folder; a
  volume-synced source folder only serves itself.
- `saiban-orchestrator`: a `Not on server` line in the `Resume` block (ACs
  done and unit-tested away from the server, removed only when a check ran
  against their deployed code), its count shown in the start recap, and a
  short "Two tasks, one server" section pointing to the new
  `references/parallel.md` (where each task lives, and the test slot: commit
  A, deploy B the way its change reaches the server, confirm what runs,
  check, give the server back to A). Put in a reference since it applies
  only when two tasks are open, and `SKILL.md` is already about 30KB.
- Studio Modeler is one project shared by both tasks: the reference asks the
  user before a hot reload rather than guessing whether the changes conflict.

Not run yet.

Follow-up, same session: the author asked how to test A with B, and how to
base A on B. `references/parallel.md` gained two sections. Together: merge
both on a throwaway branch, run both tasks' checks, fix only on the owning
branch, record the result with both commits in both logs; it never clears
`Not on server` ("alone" and "together" are two results). Rebase: asked first
when A was pushed (force push), merge offered instead; a `Based on` line in
the `Resume` block holds B's commit, which `git rebase --onto` needs once B
reaches the main branch (squash merge, or B's branch deleted); A's ACs go
back to `Not on server` until checked again on the rebased code. Not run yet.

First eval case for `saiban-orchestrator`: `evals/parallel-tasks` (five
graders: worktree vs. volume, server given back, stale checks after the
rebase, pushed branch, squash merge with `--onto`). Written in a session
with no Claude credentials, so not run. Aimed at the traps a model without
the skill is likely to miss; the pushed-branch grader is expected to pass
without it. `make eval` now runs it too (it runs every skill with an
`evals/` directory).

## `saiban-orchestrator` / `objection-conception`: save points, and acceptance split per AC

Asked by the author, still looking for token savings: clearing helps only if
resuming truly works, and the time to clear is when the author judges it
(the work is committed), not forcibly after each AC. "Most of the time we
should be able to clear, like with the Nintendo Switch"; when not, say so
clearly.

- **Save points replace break points.** "Context: where to cut" became
  "Context: save points". A save point is: everything committed, and the
  `Resume` block says what comes next. Because `igiari-tdd` already commits
  every red/green/refactor, each step commit is one with no extra write: a
  fresh session rebuilds the position from `Resume`, the files it names and
  `git log`. A gate becomes one too, through a new `Resume` line
  `Waiting on` (question and options verbatim), re-asked first on resume.
  Not a save point: uncommitted edits, a helper agent still running, a gate
  or finding only in chat.
- **Write-through** stated as the rule that makes this hold: a user's answer
  goes into the decision log when given, not at the next break.
- **One line at the end of every turn** that hands back: `💾 Save point:
  /clear is safe. Resume with: resume <topic>` or `⛔ Don't /clear now:
  <why>. Next save point: <when>.` Asked "can I clear?", the orchestrator
  makes a save point at once (commit, update `Resume`) unless a helper is
  running.
- **No stops by default.** The per-AC / per-screen / mode-switch pause is now
  opt-in ("with pauses", which keeps the "⚖️ Court adjourned" line). The old
  opt-out "no pauses" is gone; yolo's own "no pauses" note now just says it
  never stops either. The user interrupts to clear.
- **`objection-conception`: split by AC, and by theme.** From three ACs on,
  `acceptance.md` becomes an index (`Order`, one line per AC with its status,
  the whole `Discrepancies` ledger) over `ac/AC<n>.md` files, so building,
  proving or resuming one AC reads the index and that AC only. The status
  lives in the index only (no drift, and the done gate reads one file); the
  ledger stays whole because an open entry constrains every AC. One or two
  ACs keep the single file: three small reads cost more than one. A
  `conception.md` past ~8KB with distinct themes moves each theme's
  decisions to `design/<theme>.md`, keeping an index line per theme; ACs
  point at a decision there (`Covered by: design/security.md#D3`). Existing
  files are never split silently.
- Not run. The eval fixtures (`done-gate`, `ac-test-red-first`, the
  `kenji-reviewer` fixture) use one or two ACs, so the single-file shape
  they rely on is unchanged. First real use should check that the end-of-turn
  line stays one line and that a resume from a mid-TDD save point lands on
  the right step.

## `saiban-orchestrator`: NOT SO FAST! at every gate

**Asked by the author.** Stops were easy to miss in the scroll. A fourth
yell, **NOT SO FAST!**, opens every message that stops at a gate (a relayed
skill gate included, e.g. a TDD stop deviation), with a case line naming
the gate kind and where, then the question as usual. The hedgehog raises a
palm instead of pointing: it halts, it doesn't accuse. Same rules as the
other yells: chat only, banner copied verbatim from `references/yells.md`,
none in think or direct mode, off with "no yell". Letters in the same
figlet "small" font as the others, assembled by hand. A plain
`igiari-tdd` session has no yells (the portable skill stays plain).

## `saiban-orchestrator`: the save-point line and NOT SO FAST! banner, stated to hold on every turn, rendered on none (improve mode, found via `tantei-inspector`)

A real multi-day, multi-gate session's own transcript showed zero
occurrences of the save-point markers (💾/⛔) and zero occurrences of
"NOT SO FAST!" across every gate question it asked - not a missed edge
case, the entire applicable surface of both rules in that run. Both rules
already existed, stated as holding on literally every turn/gate, but both
live in sections physically distant from the moment they must fire: the
save-point line in a standalone "Context: save points" section, the
NOT SO FAST! banner behind a "read `references/yells.md` at the first
yell" pointer that a long, resumed session (especially one crossing a
`/clear` boundary, which resets the "first yell" framing) never
re-visits. Added a reminder at the point of use instead of only at the
point of definition: the gate-asking instruction itself now says to
render NOT SO FAST! "every time - not only at the first gate of the
session", and the save-point instruction now says to check it "before
sending, it is not optional polish". Neither changes what the rule *is* -
both were already correct - this only moves (duplicates) the reminder to
where it's needed at the moment it applies, since stating a rule once at
its definition clearly wasn't enough to make a long session actually
follow it.

## `saiban-orchestrator`: improve mode fed by code worth learning from

**Asked by the author.** Sometimes a session meets code that shows a better
pattern than the skills hold. Should that be a new skill or agent? Neither.
The process is improve mode's (clone, scope, inspect, gate, apply); only the
evidence differs: code that is good, rather than evidence of how the skills
were used. The isolated step is the same reading, read-only, with fresh
eyes, kept out of the main context (criteria 1, 3, 5), which
`tantei-inspector` already meets; a second inspector would mostly repeat it.

**Decided.**
- Capture inline, harvest later: any mode logs
  `Seen: <path>:<lines> - <pattern>` and moves on, like `No skill:`. The
  final report's improve-mode reminder counts waiting `Seen:` entries; one
  is enough (unlike friction, which needs a repeat).
- `improve.md`: scope asks which `Seen:` entries and pointed-to files (and,
  for code outside the project, whether it may be read); the evidence list
  adds them; checklist item 6, "Exemplar code": state the pattern apart from
  the code, then map it to a skill, a contradicted rule (quoted both sides,
  the author decides), or a gap (new skill, by the skill-vs-agent check).
- Two guards: the shape, never the code (the clone is public, wording
  written fresh with `com.example.*` placeholders, evidence genericized in
  the log); observed, not proven (a change to a core `igiari-tdd` or
  `chottomatte-archi` rule names the kata or eval that would prove it).
- `tantei-inspector` (and its Gemini description) only learns that exemplar
  code may be among its evidence; the rule stays in `improve.md`.

Rejected: a new skill (same process, so a copy of improve mode) and a new
agent (same isolation as `tantei-inspector`). Not run yet.

**Measured (Sonnet, 2026-11-27, about $1.05).** New agent-eval case
`tantei-inspector --case exemplar` (`evals/agents/tantei-inspector/fixture-exemplar/`):
four `Seen:` lines over code written as from a private codebase (an
ArchUnit test, a factory instead of `@BeforeEach`, and two decoys). New
`improve.md`: 4/4 on 4 runs: both patterns proposed, the contradiction left
to the author, no internal name in the proposed wording, each marked
observed with its kata or eval, both decoys dropped. Previous `improve.md`
(`--rev 74f156a`): 1/4 on 2 runs; it treated the lines as process
evidence and proposed defining `Seen:` instead. That point was right: the
decision-entry template now shows the optional `Seen:` line. Details in
`evals/agents/README.md`.

## `saiban-orchestrator`: contribute mode, external skills, and improve mode fed by other teams' skills

**Asked by the author.** Their company is starting team skills, which will
partly overlap aixlper's. Three needs: (1) act as a skill creator for the
team, offering the generic parts of the skills and agents without pushing
the author's own way of developing (no theme, no personal design patterns);
(2) inspect the team's skills and take what is good back into aixlper, as
improve mode does with code; (3) let saiban use external skills as
reinforcement, described in a reference.

**Decided.**
- **Contribute mode** (`references/contribute.md`), a seventh mode: a new,
  repeated, known process, so a mode, not a new agent. The target repo's own
  format and rules govern; overlap with a target skill is checked first (an
  addition to that skill rather than a competing one); every rule is sorted
  into practice, opinion, aixlper-only, project-specific or already there;
  only practice is kept, opinion only as an option the project turns on; the
  body starts with "project conventions first"; written on a branch in the
  target, never pushed. Excluded from yolo.
- The sorting goes to `tantei-inspector` (criteria 1 and 5): the author's own
  session shares the reasons behind the author's opinions, so it would rate
  them as common practice, which is exactly the bias the author wants to
  avoid. Same isolation as improve mode, so no second inspector.
- **External skills** (`references/external-skills.md`): a private registry,
  `~/.claude/external-skills.md`, never in the clone, since team skills and
  their names can be internal. Each entry gives `For`, `When`, `Role`
  (reinforces / fills / replaces in a project path) and `On conflict`
  (default: ask). One pipeline row loads them; they never remove a gate,
  review or proof. A conflict is quoted on both sides; a project rule
  usually beats an aixlper style rule, a process rule doesn't give way
  unless the user says so.
- **Improve mode, item 7:** external skills as evidence, compared rule by
  rule with the overlapping aixlper skill; only what holds beyond that team
  is proposed. Item 6's guards apply more strictly (the evidence names it
  only as "an external skill").
- The loop closes: contribute mode ends by proposing a registry entry for
  each contributed skill, so the team's version can reinforce the pipeline
  in the team's projects.

Rejected: a separate "export" skill (same clone, inspect, gate, apply shape
as improve mode, so a copy) and a registry committed to aixlper (public).
Not run yet; no eval case.

**Token audit, same day (asked by the author: "not what we use every
day").** Daily cost, not cost per use, is what counts. Both new references
cost nothing until used. The first version still added +1157 B to the
always-loaded `SKILL.md` (~290 tokens, every saiban session, since `ci` puts
it in the system prompt) and +264 B to `tantei-inspector`'s description
(agent list, every session). It also had `external-skills.md` read the
registry "at the start of every mode": a file read every session for
something rarely used, and not needed, since installed skills are already
in the skill list. Fixed: the contribute paragraph cut to a pointer (the
process is in the reference), the pipeline row now fires on the skill list
and points to the reference, the registry is read only when an external
skill is about to be used (no entry: reinforces + ask), the inspector
bullet and description cut back. Net always-loaded cost of the feature:
+401 B in `SKILL.md`, +86 B in the agent description. `improve.md` item 7
(+942 B) stays: improve mode only.

**Evaluated, same day (asked by the author).** Two new `tantei-inspector`
agent-eval cases, `--case contribute` and `--case external`, each with an
ablation arm, one Sonnet run per arm, about $0.64 (details in
`evals/agents/README.md`). Contribute 6/6, its plain-session arm 6/6 too;
external 3/3, its baseline (before item 7) 3/3 too, plus one noisy
proposal and the company skill's name in its preamble. Both work; neither
is shown to be needed by these fixtures, which are too clear. The
orchestrator's lazy use of the registry (an external skill picked up from
the skill list, its entry read only then) was not run: it needs a full
`saiban-orchestrator` session.

## `saiban-orchestrator`: `shonin-dev`'s hand-over moved to `references/dev.md`

Follow-up to the Gradle move above, asked by the author, with an eval. The
"How: one dev per TDD run" paragraph (what each message to the dev carries,
when a dev is reused or fresh) is needed only once the dev is on, but the
skill is resident in every `ci` session. It moved verbatim to
`references/dev.md`; `SKILL.md` keeps the "When" rules and the rule
statements (one dev per run, never the test plan, ticket or ACs, its green
checked as your own) with the pointer. 34.3 → 33.5KB.

No case covered it, so `dev-hand-over` was written first and run before the
move as the baseline. The first after-move run dropped to 0.84 on split
votes over answers that met the grader; the grader left open whether the
test's own name ("usesInjectedClock") counts as a hint. Clarified, then
both versions re-run with the same grader: 1.00 after, 0.96 before, 0.00
without the skill. Details in `skills/saiban-orchestrator/evals/README.md`.

## `saiban-orchestrator`: estimates with confidence, "what was built" in the final report, model suggestion

Asked by the author after a long session on a ticket spanning two repositories, in three messages: he had to ask "how much time" in the middle of a run; at the end he wanted the key classes and methods rather than a list of commits; and he asked whether to use the stronger or the cheaper model for the next step. Evidence: his own requests in that session (observed, not proven; no eval case covers any of the three).

Changes in `SKILL.md`, 33.5 → 34.4KB (the file was already past the ~20KB audit line; the three rules are short and each stays beside the gate or report it governs, so none moved to a reference):

- "Gates", after "To ask": every plan, option list and remaining-steps list carries a time estimate with its confidence, written when proposed.
- Same paragraph: say which model and effort fit the next step when that differs from the last (rule-following steps: cheaper model, high effort; judgment-heavy steps: stronger model, higher effort), say that a switch splits the prompt cache, suggest once, only the user switches. The effort rule of thumb is the author's own, already in his global instructions.
- "Finish": "Done" adds what was built (3-6 most important classes or files, role and core method or short excerpt, selected); "Next" items carry an estimate and confidence.

Not changed: the agent shell (it restates nothing), the helper agents' pinned model.

## `saiban-orchestrator`: a final report made so the code needs no review

Asked by the author right after the entry above. He asked whether the skills give estimates and name the methods or classes to check after implementation, then added "what to test", and said what he wants: code that no longer needs review because it is exactly what he asked for, with a look now and then only out of curiosity.

So the report no longer hands him a checklist; that would assume a review. "Done" now has three lists: **Proven** (each AC, the test or check that proves it, the result; an AC backed only by reasoning goes under Open), **Try it** (1-3 optional steps to see it work, never part of the proof) and **Look if curious** (the 3-6 key classes from the entry above). "Open" adds: anything that would need a manual review or test to trust is a gap, named with the test that would close it and an estimate.

Not changed: estimates in the standalone plans of `igiari-tdd`, `chottomatte-archi` and `objection-conception` (offered, not asked for yet). No eval case covers this (observed request, not proven).

### Eval: `final-report`

Asked by the author ("can we eval"). New case `skills/saiban-orchestrator/evals/final-report`: AC1 and AC2 proven by tests, AC3 a cron only a reviewer read. Final result 1.00 with the skill vs 0.33 without (5+5, Sonnet, Sonnet judge). Without the skill the model already keeps "tested" apart from "read" (`proven` passes both arms), but gives no estimate for closing the gap, no "Try it" steps and no key-classes selection. Two lessons, details in the suite README: three graders were reworded after reading every answer (too literal, not the skill), and the default Haiku judge failed long reports that met the graders, so this case is run with `--judge-model sonnet`.

## `saiban-orchestrator`: non-Java exception in the pipeline table, Playwright proof beyond AC checks

From the same session as the entries above, found by an independent inspection. A TypeScript fix loaded the Java-only style skills in full (about 85KB) and never logged the `No skill: <language> style` entry the non-Java paragraph requires, because that exception sat 30 lines below a table row that read as unconditional. Browser probes and measurements ran without `shoko-playwright`, because the row only fired for an AC check.

Changes in `SKILL.md`, in the pipeline table:

- The `igiari-tdd`/`kanpeki-fp` row now reads "Code is written or changed": `igiari-tdd` always, `kanpeki-fp` only for Java with Vavr, with the pointer to "Non-Java code" and the `No skill:` log entry in the row itself. The `kaizen-refactor` row says "for Java only" at the same place.
- The `shoko-playwright` row fires for any Playwright-driven proof or measurement (an AC check, a screen built inside build mode, or a probe or measurement the user asks for), loaded before the first script.

Observed in one codebase, not proven.

## `saiban-orchestrator`: where the decision log goes when docs live in their own repo

Same inspection. On a client project whose code and documentation live in two sibling repos, the ticket export already sat in the documentation repo; the run searched for `docs/decisions` and `docs/ticket` in several passes before settling there. The skill covers the code repo and an already-excluded directory, not a documentation repo beside the code repo, and its "confirm the path is excluded from shared git history" rule does not fit a repo whose purpose is to hold these files. The run's own proposal was to ask once; the inspection found the evidence already settles it (where the ticket export is), so a default beats a pause.

Change in `SKILL.md`, in "Decision log": if the ticket files already live in a separate documentation repo, put the log and the ticket folder there, say which path was taken in the log's first line, apply the git-exclusion check to the code repo only, and ask only if two such places fit.

Observed in one codebase, not proven.

## `saiban-orchestrator`: load `tonosaman-deploy` when the project has its own start script

Same inspection. In a build run on a Nuxeo project the user said "start the local container" and the run executed the project's own `manager.sh start`, twice, without loading `tonosaman-deploy`. The pipeline row read "The artifact is built and run in a container", which was taken to mean the skill's own run loop, so the skill's readiness wait and its Nuxeo reference (hot reload, index mapping) were never read; the container was reported up while still booting.

Change in `SKILL.md`, in the pipeline table: the row now fires when the app is built, started, restarted or hot-reloaded in a local container, including through the project's own start script.

Observed in one codebase, not proven.

## `saiban-orchestrator`: a path for configuration or markup only

Improve-mode inspection over two runs in two modes (a fix on a grid definition in XML, a build of a designer's XML extensions). Both had no Java and no test harness. Fix mode says "existing code" and loads the three TDD and style skills, the pipeline row says `igiari-tdd` "always" when code is written, and the deviation rule proposes "the right mode" while none exists. Each run stalled, logged a deviation by hand, and logged no `No skill:` line, so the repeat signal that improve mode and the Finish reminder rely on never fired. In the fix run the proof also had no home: the expected result was never checked on a running app.

Change in `SKILL.md`: a "Configuration or markup only" paragraph after Fix mode (not a deviation, no TDD or style skill, check the skill list first, else `No skill: <kind of config> config`, proof by a check on the running app or a read-only query on the data, a file read alone goes in `Not on server`), and a pointer in the "Code is written or changed" row. No new mode: two runs, two modes, same steps.

Observed in two runs, not proven.

## `saiban-orchestrator`: the decision log starts at the first change, and 💾 depends on it

In a run that began as an opinion and became a change, the 💾 "Resume with:" line ended about fifteen turns before any decision log existed, across several branch pushes. A `/clear` at any of those points would have lost the state, and the line promised a `Resume` block that was not there.

Change in `SKILL.md`: "Create the file at the first decision or the first change to a file or branch, never at the end"; the save-point line says 💾 only once the log exists, ⛔ `no decision log yet` before that, and no save-point line in direct mode or for an opinion-only answer (which keep no log).

Observed in one run, not proven.

## `saiban-orchestrator`: the NOT SO FAST banner covers every question that ends a turn

In one session the banner appeared once, at the first gate. Later turns ended on questions ("shall I also mirror it?", "should I start improve mode?") with no banner, because the run did not count them as gates. The rule already said "every time"; it did not say which questions count.

Change in `SKILL.md`, "Gates": the banner goes on any question that ends the turn, a scope offer and a "should I start Y?" included. The inspection also proposed a closing sentence sending non-gates back to "decide it and log it"; it was left out, since it could push the orchestrator to decide things that are the user's (starting improve mode, for one).

Observed in one run, not proven.

## `saiban-orchestrator`: an opinion-only request is answered as direct

A first message "read it and tell me your opinion", with a mode named, got a gate banner, an option list and a debate about the mode. Start asks for goal, scope, constraints and mode "before any work", and Gates are for decisions; an opinion is neither.

Change in `SKILL.md`, "Start": an opinion-only request is answered like direct mode (the opinion, what it rests on, what was not checked, the mode you would use; no start questions, no banner, no option list); the mode, the log and the gates start with the first request to change something.

One occurrence, observed, not proven.

## `saiban-orchestrator`: improve mode and the clone's own push rule

`references/improve.md` says the clone's `CLAUDE.md` governs every edit, and also "Never push unless asked"; the clone's `CLAUDE.md` says to commit and push automatically. Nothing said which wins, and the run settled it alone.

Change in `references/improve.md`: step 1 reads "except the push, see step 6"; step 6 says the clone's automatic-push line yields in this mode, the approval of step 5 stands for the commit and not for a push, and each commit report says so. Option B (change the clone's `CLAUDE.md` instead) was not taken.

Observed in one run, not proven.

## `saiban-orchestrator`: load an external skill before reading the files it covers, and log it

A skill whose description named the configuration being changed was loaded only after about a dozen reads and greps, once a hypothesis had formed, and no `External:` line was logged although `references/external-skills.md` asks for one. The row said "fits the step", and the step was "read the files".

Change in `SKILL.md`, pipeline table: the row fires when the skill fits the work, checked when its files are first opened, the skill is loaded before the first read of them, and `External: <name> (<role>)` is logged in the decision entry.

Observed in one run, not proven.

## `saiban-orchestrator`: the mode-switch record against improve mode's "no decision log"

"Switch at once, record it in the `Resume` block" contradicts improve mode, which keeps no decision log; the `Resume` template listed `improve` and omitted `contribute`. The run resolved it alone.

Change in `SKILL.md`: the record is skipped for improve and contribute ("leave the log as it is"), and the template line reads `Mode: fix | build | ui | think (improve and contribute keep no log)`.

Observed in one run, not proven.

## `saiban-orchestrator`: picked lines and one format for "Improvements"

For `court-live`'s Workshop tab (`docs/design-log/general.md`). `SKILL.md`: the "Improvements" of a run go in the decision log one line each, `- <skill or agent>: <change>`; three real runs had used four layouts.

`references/improve.md`: `~/.claude/aixlper-notes.md` is evidence; when the first message points to its `[>]` lines, they are the scope and nothing is asked; the lines applied or rejected become `[x]` at the end, the one file changed outside the clone.
