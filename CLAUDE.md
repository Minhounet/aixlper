# aixlper

## Goal

A repository of generic, reusable AI agent skills, written once and usable
in multiple AI coding assistants — primarily **Claude Code** and
**Gemini CLI**. Skills follow the open **Agent Skills** standard
(`SKILL.md` + YAML frontmatter, optional bundled scripts/references), which
both clients read natively.

Portability rules for every skill in this repo:
- Frontmatter is limited to the shared subset: `name`, `description`
  (and other fields only if confirmed supported by both clients).
- No Claude-only fields (e.g. `allowed-tools`) unless the skill is
  explicitly Claude-only, in which case say so in the skill's description.
- Instructions in the body stay tool-agnostic — describe *what* to do, not
  a specific client's tool names, unless a step genuinely differs per
  client (call that out explicitly).

## Skill vs. agent: is this even a candidate?

Before writing a new `SKILL.md`, check whether the thing being asked for
actually fits the Skill shape. A Skill is packaged, on-demand
*instructions* — declarative, portable, loaded into the calling session so
the main Claude follows them itself with its own context and tools. If
what's being described instead needs its own isolated context, its own
tool allowlist or model, or genuinely separate/parallel execution
(delegated work, not followed instructions) — that's a Claude Code
**subagent** (`.claude/agents/*.md`), a different mechanism entirely.
Subagents never go in `skills/`. The helper agents also have a Gemini CLI
copy, generated into `agents/` from `global/agents/` (see "Keeping both
clients working"). The orchestrator is Claude-only, flagged in its
description, and installed user-level to `~/.claude/agents/` by
`scripts/install-global.sh` — e.g. `saiban-orchestrator`, the orchestrator that routes
between the skills and asks the author at the gates. This repo doesn't run
them itself. Skills stay portable; agents don't have to. An agent never
restates a skill's rule in its own words: it loads the skill (or points to
it) and works by the rule as written. Its own text is only what is truly its
own: routing, gates, and what it must not know.

**Two kinds of agent, in the author's sense.** The **agent that replaces the
author** runs a process that is already known, on its own, and asks only for
the decisions that are truly the author's. There is one: `saiban-orchestrator`, started
as the main session, with one mode per way of working. Its whole process
lives in the `saiban-orchestrator` skill (Claude-only, since it spawns the helpers); the
agent only loads that skill and adds its own working rules, so the same
process also runs as `/saiban-orchestrator` inside a plain session, with no copy. A newly known,
repeated process becomes a new **mode** of `saiban-orchestrator` (with its rules in a
skill), not a new agent. **Helper agents** (`kenji-reviewer`,
`shonin-dev`, `mokugeki-tester`, `tantei-inspector`) are spawned by `saiban-orchestrator` for a single step, and only when that
step meets one of the criteria below. Skills hold the processes in both
cases.

The agents in `global/agents/`, what each is for, and which criterion
below makes it an agent rather than a step the orchestrator follows inline:

| Agent | Goal | Criterion | Started by |
|---|---|---|---|
| `saiban-orchestrator` | Runs a known process for the author, mode by mode, asking only at the gates | The agent that replaces the author (main session, so it can ask) | The author (`ci`) |
| `kenji-reviewer` | Checks one AC's run against the skills; reports, never fixes | 1 (no Edit/Write), 5 (fresh eyes) | The orchestrator, after each AC |
| `shonin-dev` | Writes one GREEN from the failing test alone, so the code isn't biased by the plan | 5 (never sees the test plan, ticket or ACs) | The orchestrator, the GREENs of a large TDD run in fix and build (one dev per run) |
| `mokugeki-tester` | Writes and runs one screen's Playwright checks, one per AC; reports what it saw | 5 (never sees the diff, app source or design, so a check follows the AC, not the code), 3 (browser output kept out) | The orchestrator, UI mode, one tester per screen |
| `tantei-inspector` | Reads how the skills were used and proposes exact changes to them | 1 (read-only), 3 (long reading kept out), 5 (not the working session's reasons) | The orchestrator, improve and contribute modes |

The four helpers pin `model: sonnet` (criterion 2; the orchestrator uses
the session's model). Gemini copies drop the field and use Gemini's default.
Each is evaluated on a fixture with a known answer (`evals/agents/`), except
`shonin-dev`, measured on katas (`katas/igiari-tdd/README.md`).
`mokugeki-tester` scored 4/4 on both its fixtures (`traps`, `anchor`), but so did a session told the change; end to end (`scripts/eval_ui_e2e.sh`, one file and 13 modules) neither arm shipped a defect, the tester costing about 1.6×: its benefit is not shown yet.

Most requests are the "recipe" case: the whole thing is a Skill, and the
decision is per-*step*, not per-skill — does any individual step need to
be delegated rather than followed inline? A step needs an actual subagent
when it hits one of these, not on vibes ("this feels agentic"):
1. It needs a tool allowlist narrower or different from the calling
   session's (e.g. a reviewer that must never get `Edit`/`Write`).
2. It needs a different model (cheaper/faster for one narrow job).
3. It needs to run in parallel or in the background without its
   intermediate noise polluting the caller's context.
4. It needs to be addressable on its own — resumed later, messaged,
   named independently of whoever invoked it first.
5. It must *not know* something the caller knows — e.g. an implementer
   that mustn't see the test plan, so it can't build ahead of the tests.
   A single context can't be told to forget; only a fresh one starts
   without it.

None of these apply → the step stays inline, followed by whichever Claude
is running the skill. One or more apply → the skill's own instructions can
still tell it to spawn a subagent for just that step — e.g. "draft this in
the background when nobody's watching, then continue inline once it
reports back" — without the skill itself stopping to be a portable
`SKILL.md`. Spawning the subagent is one instruction inside the recipe,
not what the recipe *is*.

When a request is ambiguous, say which shape it looks like and why before
starting, rather than force-fitting it into a `SKILL.md`.

## Active work: skills still being designed

Twelve skills are listed below. Most are in active design and are **not** stable. For each, the
`SKILL.md` is the source of truth for its current rules, and
`docs/design-log.md` holds the session-by-session history — every rule
addition, correction and worked example, with the reasoning behind it.
Read the `SKILL.md` when you need the rule; read the log when you need the
*why*. Don't restate either here: this section is a map, not a summary.
Keep the log updated whenever a skill changes.

For the active ones: expect them to keep growing from ongoing conversation with
the author. Don't treat any as complete, and **don't remove or "clean up"
sections without the author asking.**

| Skill | State | Notes |
|---|---|---|
| `kanpeki-fp` | Strong in its ablation (1.00 vs 0.00 without the skill) | Vavr functional style for Java. Pure guards, Either/Option, named pipelines. See the ablation in `docs/design-log.md`. |
| `kurae-bash` | Narrow in its ablation | Bash hardening patterns. Only pattern 1 (`bind -x`) showed a measured effect; patterns 6 and 10 did not. |
| `igiari-tdd` | Co-designed across many sessions | One-test-per-step TDD framed for an AI: baby steps for *containment*, not design-discovery. Red / Super Green / Refining Refactor. |
| `chottomatte-archi` | Co-designed across many sessions | Dependency inversion via interfaces; everything else follows from it. |
| `mujitsu-documentum` | **Unverified** | Written from general DQL/API knowledge, never run against a real docbase. Treat every pattern as a draft; don't cite it as settled. Known-weak spot: pattern 4's `get_type_attr_count` is a named placeholder, not confirmed DQL. |
| `kaizen-refactor` | New, not dogfooded | Refactoring code that already *exists*, surfaced by an IDE inspection. Two tiers: mechanical (no gate) vs. judgment-call (trigger-gated + test safety net). Owns the syntax-level checklist as single source of truth, moved here from `igiari-tdd`. |
| `objection-conception` | New, not dogfooded | Ticket-scoped design kept on disk (`docs/ticket/<id>/`: `conception.md`, `retro.md`, `acceptance.md`; from three ACs on, `acceptance.md` is an index over one `ac/AC<n>.md` per AC, and a large design splits into `design/<theme>.md`, so a resumed session reads only what its AC needs). Acceptance criteria are checked before design (or right after `chottomatte-archi`'s structural plan when it is loaded, in the same approval), traced to decisions during design, and proven after implementation. A hard gate blocks `status: done` until every criterion is verified or waived and no blocking discrepancy is open. A discrepancy ledger in `acceptance.md` pinpoints conflicts between the Jira description, the ACs, the design and the built code, each quoted verbatim on both sides. |
| `tonosaman-deploy` | New, partly dogfooded | Build a Java project, then run the fresh artifact in a local container (Docker or Podman): stable image, artifact bind-mounted and swapped, image rebuilt only when the runtime changes. JDK batch and Spring Boot paths checked once with Docker; Podman not run here. `references/nuxeo.md` and `references/nuxeo-podman/` are written from the author's real Podman setup (genericized, not run from this repo), including the Studio half (Designer synced through a Podman volume, Modeler hot-reloaded from Studio). One eval case, `nuxeo-dev-loop` (status in `evals/README.md`). |
| `shoko-playwright` | New, not dogfooded | Validates a web UI change against its ACs with Playwright: one check per AC, run against the app running the current code, the result kept as evidence. Not TDD: a check that already passes means the AC is already met. Written from general Playwright knowledge. Layout ACs are checked at each viewport they name. Nuxeo specifics (URL, login, test data, breakpoints) come from the project; `references/nuxeo.md` lists the questions for custom Web UI pages, answered from the project each time (no reference setup exists). `saiban-orchestrator`'s UI mode uses it. |
| `yusaburi-mutation` | New, dogfooded once (Maven) | Mutation testing (PIT), scoped to the code a task touches: end of a TDD run (survivor = code no red asked for) and before relying on existing tests to change existing code (survivor = hole in the safety net). Never per cycle, never a score. Verdict per survivor; "equivalent" ones checked by `kenji-reviewer`. Maven path of `references/pitest.md` run once on two katas; Gradle not run. Two eval cases: `survivor-verdicts` weak (1.00 vs 0.80), `survivor-verdicts-hard` moderate and stable (1.00 vs 0.60, Sonnet, 9+5 runs); the Δ comes from the skill's own conventions (independent check of equivalent verdicts, guard numbering, audit re-run), the baseline already gives most verdicts right. |
| `tantei-debug` | New, partly dogfooded | Finds *where* a Java bug is when the cause is unknown (webservice or batch, local or remote): logs first, then bisection with a JPDA debugger, every split written to an investigation note with a `Resume` block; ends at a `Found` block handed to a characterization test and a TDD fix. `scripts/jdb_session.py` (keeps one `jdb` attached across shell calls) was run here against a toy webservice and batch; the method itself not yet used on a real bug. `references/intellij-mcp.md` is untested. Fix mode of `saiban-orchestrator` starts with it when the cause isn't known. |
| `saiban-orchestrator` | New, partly dogfooded | **Claude-only.** The known-process runner: seven modes (fix, build, ui, think, improve, contribute, direct), a fixed skill pipeline per mode, gates, decision log with a `Resume` block, per-AC review by `kenji-reviewer`, `mokugeki-tester` writing and running UI mode's checks blind to the change (new; its benefit not shown in four experiments), `shonin-dev` writing the GREENs of large TDD runs, one dev per run (on for large runs, and automatically for every later green once one is caught building ahead; "with dev"/"no dev" override); a "yolo" switch on any mode but improve and contribute lets it answer the gates itself with the same skills and agents, keeping the result launchable with one command at every push, pushing to a feature branch and parking the other hard-to-reverse ones (`references/yolo.md`, not yet run); improve mode has `tantei-inspector` inspect how the skills were used (or code worth learning from, logged as `Seen:` lines in any mode, or other teams' skills) and applies the approved changes in the aixlper clone; contribute mode (new, not run) writes a neutral version of a skill into another team's skill repo, `tantei-inspector` sorting practice from the author's opinion first; external skills (a team's or company's) reinforce the pipeline from a private registry, `~/.claude/external-skills.md` (`references/external-skills.md`). The `saiban-orchestrator` agent in `global/agents/` is a thin shell that loads it. UI mode works one screen at a time, each finished screen a save point; every turn ends with "💾 Save point: /clear is safe" or "⛔ Don't /clear now: <why>" (write-through `Resume` block, `Waiting on` for an open gate; no stops unless "with pauses"); a change only the user can make (Studio Modeler) is a gate. Work started in a plain session can be taken over. Build and fix modes ran headless several times; think and direct ran once each; ui mode ran a full multi-screen pass on a real Nuxeo project (several fixes shipped and reviewed); improve mode ran once on that same project's evidence, 6 proposals, see `docs/design-log.md`. Two tasks on one server (`references/parallel.md`): one eval case, `parallel-tasks`, not run. |

**Next session:** study `chottomatte-archi` (kata dogfood, contradictions one
by one with the author, evals checked against the no-skill baseline). The
brief, with the method and lessons from the `igiari-tdd` study, is in
`docs/next-session-chottomatte.md`. Read it first, and delete both it and
this paragraph when the study is done.

`igiari-tdd` and `chottomatte-archi` are deliberately **two** skills: TDD
governs *how you write code over time*, Clean Architecture governs *how the
code is structured* — orthogonal and composable, and you shouldn't need
architecture rules to fix a bug in an unstructured script. Both
cross-reference each other. DDD's strategic patterns (formerly the
`gyakuten-ddd` skill) live in `chottomatte-archi/references/ddd-strategic.md`.
When both are loaded, the clean-architecture structural plan comes first
and the TDD test plan is written against it rather than re-derived. Each allows exactly one further
pause after its plan is approved: a genuine deviation discovered during
implementation, shown and re-approved — never silent substitution.

### Testing method

- **The two Java skills: dogfood via kata.** Beyond `make validate` /
  `make eval`, pressure-test them by actually using them — pick a small
  kata, set it up in a throwaway scratch directory (not committed), and
  solve it following the skill's rules literally, showing real command
  output at every red/green checkpoint. Numeric/parsing katas for
  `igiari-tdd`; something with real collaborators for `chottomatte-archi`.
  Treat any friction as a signal to fix the `SKILL.md`, not just the kata
  code. Three runs so far, each surfacing a real gap now documented — see
  `docs/design-log.md`.
- **`mujitsu-documentum`: real docbase, not kata.** There's no
  throwaway-project equivalent; the author validates it against a real
  Documentum environment and reports friction back. Corrections land as an
  edit to the `SKILL.md` plus a log entry, same discipline as above.
- **`kaizen-refactor`:** nothing decided yet beyond
  `make validate`.
- **`tonosaman-deploy`:** dogfood with a throwaway project per runtime, run
  for real against the engine (Docker here; Podman still to do). The Nuxeo
  reference is written from the author's own work config, not from memory.

## Repository layout

```
skills/<skill-name>/SKILL.md      # one skill per directory
skills/<skill-name>/references/   # optional supporting files
skills/<skill-name>/scripts/      # optional scripts the skill runs
skills/<skill-name>/evals/        # claude plugin eval cases for the skill

global/                           # author's global ~/.claude config
global/litellm-budget.py          # statusline + SessionStart-hook budget script
global/court-session.sh           # SessionStart hook: the judge lists open saiban-orchestrator cases
global/cycle-cost.py              # tokens + $ of one implementation cycle, from the transcript
global/settings.template.json     # public-safe; secrets injected at install
global/agents/                    # Claude Code agents: source of truth (saiban-orchestrator Claude-only; the 4 helpers are also ported)
agents/                           # Gemini CLI copies of the 4 helper agents, GENERATED: edit global/agents/, then make gemini-agents
scripts/gemini_agents.py          # generates agents/ from global/agents/ (--check runs in make validate)
scripts/install-gemini.sh         # Gemini CLI installer: skills (minus gemini-exclude.txt) + agents
scripts/gemini-exclude.txt        # Claude-only skills install-gemini.sh skips (checked by make validate)
scripts/retired-names.txt         # names a rename retired; the installers (install-gemini.sh too) remove them

plugins/court-notify/             # Claude Code plugin: court-style desktop popup (Notification/Stop hooks)
.claude-plugin/marketplace.json   # makes this repo a plugin marketplace (court-notify only, so far)

docs/design-log.md                # session-by-session history for active-work skills
evals/                            # cross-skill evals (scripts/eval_skill_chain.sh, make eval-chain)
katas/igiari-tdd/                 # approved kata plans for scripts/kata_super_green.sh (not eval cases)
```

### Keeping SKILL.md small: progressive disclosure

A `SKILL.md` is loaded **in full** the moment the skill triggers, and stays
resident for the rest of the session. `references/` files are not — they're
read only if and when the body points at one. That difference is the whole
token budget, so it decides what goes where.

Keep in `SKILL.md` the rules that apply *whatever* the framework, plus a
short pointer table saying which reference to read and when. Move out
anything conditional or lookup-shaped:

- framework- or vendor-specific material (Spring wiring, Nuxeo packaging,
  a particular SDK's seams) — it's dead weight on every session that
  doesn't use that framework;
- exact command invocations and their troubleshooting ladders;
- meta-sections about extending the skill itself, which aren't needed while
  *applying* it.

Rules of thumb: never split a rule from its own statement — a reference
shows how to satisfy a rule in one environment, it never holds the rule;
write each reference to stand alone, with a title and a one-line "read this
when..."; and make the pointer specific enough to decide from without
opening the file. A `SKILL.md` past ~20KB almost certainly has a reference
hiding in it.

The inverse matters just as much: a reference opened on almost every
trigger costs *more* than inline — the tokens arrive via the tool result
anyway, plus an extra turn to decide to read it and a lost prefix cache.
And a step that runs a command owes the same discipline to its **output**,
which is charged per run and kept for the session: suppress progress and
debug noise, and bound what gets echoed. Every `SKILL.md` carries a "Token
self-audit" section stating these; `docs/design-log.md` has the full
reasoning, including the two cases where this repo got it wrong first.

## Build / CI

There's nothing to compile — skills are plain markdown+YAML read directly
by the client — but there is a validate/test pipeline, the equivalent of
`mvn verify` for this repo:

- `make validate` — runs `scripts/validate_skills.py`, which checks every
  `skills/<name>/SKILL.md` has well-formed frontmatter, exactly one
  `SKILL.md`, and frontmatter limited to the portable subset (flags
  Claude-only keys like `allowed-tools` unless the skill's description
  says it's Claude-only).
- `make eval` — runs `claude plugin eval` for every skill that has a
  `skills/<name>/evals/` directory (`case.yaml`/`prompt.md` + grader
  files), including a no-skill baseline comparison.
- `make ci` — both, in order.
- `make eval-chain` — the cross-skill cases in `evals/` (do the Java skills
  load together?), run through `scripts/eval_skill_chain.sh`, which bundles
  the three Java skills into a temporary plugin. Not part of `make eval`.
- `scripts/kata_super_green.sh` — runs an `igiari-tdd` kata headless
  (`claude -p`, plan pre-approved, prompt silent about the measurement) in a
  throwaway Maven project, then audits the history with PMD per green
  (`skills/igiari-tdd/scripts/super-green-pmd.xml`); `--baseline` is the
  no-skill arm. Costs money (~$0.45 a run on Sonnet) and needs a PMD 7
  launcher (`--pmd`). Results and their reading: `katas/igiari-tdd/README.md`.

**GitHub Actions runs `make validate` only, deliberately.** `make eval` spends
real API money — roughly $17 for the eight Java-skill cases across two models at
`--runs 5` (scaled from a measured $13 for the first six), and a single
case on one model is about $0.50–0.60 — and needs credentials CI does not
have. It used to be a no-op,
because no skill had an `evals/` directory; that stopped being true once the
suites landed. Don't "fix" the workflow to call `make ci`. Run evals by hand,
scoped with `--case` and `--runs`, and bound them with `--max-cost-usd`.

### When to add an eval case

Not every skill or rule needs one — see "Testing method" above; most skills
in this repo have none, and that's the normal state, not a gap to fill by
default. Add a case when one of these actually applies, not as a routine
step after writing a rule:

- A real question needs settling with evidence instead of a guess (e.g.
  "does this rule still hold on a cheaper model").
- Dogfooding or real use surfaced a rule that's ambiguous, got
  mis-implemented, or regressed — pin it down so it can't regress silently
  again.
- An edit moves or rewords something (a token-cutting cut to `references/`,
  a rewritten rule) and the change needs verifying, not just assuming, it
  didn't alter behavior.

A passing score only proves that case's own scenario, on the model and run
count it was run with — see `docs/design-log.md` for the grader-defect
history before trusting one blindly. Run the no-skill ablation before
trusting a good score (a case any model passes without the skill proves
nothing), and treat a suspiciously easy pass as a reason to re-read the
grader, not as confirmation the skill is right.

## Testing

- **Claude Code**: skills can be exercised live in a Claude Code session,
  or scored with `make eval` (see above).
- **Gemini CLI**: no live check here, since Gemini CLI can't be run from
  this environment. `make validate` covers the portable frontmatter and that
  `agents/` is up to date. A skill that follows the portability rules is
  assumed to work in Gemini CLI, but **the Gemini status is unverified until
  someone runs the extension install and loads the skills and agents**.
  Record that first live run in `docs/design-log.md`.

## Distribution

Skills are packaged for install/update via each client's native mechanism,
both sourced from this same repo:
- **Claude Code**: skills through `scripts/install.sh` (curl one-liner or
  from a clone, `--link` on a development machine). The repo is also a plugin
  marketplace (`.claude-plugin/marketplace.json`), added with
  `/plugin marketplace add Minhounet/aixlper`; it lists only `court-notify`
  so far (a hooks-only plugin, shareable without the author's global config).
  The skills are not in it yet.
- **Gemini CLI**: `scripts/install-gemini.sh` (curl one-liner or from a
  clone) copies `skills/` minus `scripts/gemini-exclude.txt` into
  `~/.gemini/skills/`, and `agents/` into `~/.gemini/agents/`. The
  alternative is the `gemini-extension.json` manifest
  (`gemini extensions install <repo-url> --auto-update`), which ships every
  skill and the generated `agents/` (the extension convention for agents is
  assumed, not verified).

There is one copy of each skill, not a fork per client. The Gemini agents are
generated, never hand-maintained.

## Keeping both clients working

Claude Code is the reference client; Gemini CLI is kept working too. Every
change is checked against both as part of the change itself:

- **Skills**: frontmatter stays the portable subset (`make validate`). The
  body says what to do, not which client's tool to call. A step that really
  differs per client says so explicitly ("where the client can spawn a
  subagent, e.g. Claude Code, ... otherwise inline"). A Claude-only skill says
  so in its description.
- **Helper agents** (`kenji-reviewer`, `shonin-dev`, `mokugeki-tester`,
  `tantei-inspector`): edit
  only `global/agents/<name>.md`, run `make gemini-agents`, and commit the
  regenerated `agents/*.md` in the same commit. `make validate` fails if they
  are stale. The tool-name mapping in `scripts/gemini_agents.py` (`TOOL_MAP`)
  is unverified: check each name on a live Gemini install and fix it there.
- **`saiban-orchestrator`**: Claude-only. It runs as the main session and
  spawns helpers. Do not port it. Its description says so. Without it, the
  Gemini main session is the helpers' caller, so their Gemini descriptions
  (`GEMINI_DESCRIPTIONS` in the generator) say when to delegate and what to
  hand over; keep them in step with the Claude bodies' "You are given" lines.
- **Claude-only skills**: listed in `scripts/gemini-exclude.txt`, which
  `scripts/install-gemini.sh` skips. `make validate` fails if a skill whose
  description says "Claude Code only" is missing from the list, or the list
  names a skill that doesn't exist. The extension install can't exclude
  anything: it ships all of `skills/`.
- **Docs**: `README.md`, `CONTRIBUTING.md` and the tutorials under `docs/`
  describe both clients. A change to behaviour or install for either client
  updates them in the same commit.
- **Status**: any claim about Gemini in docs says whether it was verified.
  Right now, the Gemini install and agent loading are unverified.
- **New feature check**: before adding one, ask whether it needs a
  Claude-only mechanism. If yes, say so in the skill description and in the
  README table; if no, keep it portable.

## Global config

`global/` holds the author's own `~/.claude` config — the global `CLAUDE.md`
and the `java.md` / `nuxeo.md` it `@`-imports, `litellm-budget.py` (the script
`settings.template.json` wires into `statusLine` and the `SessionStart` hook
for the gateway budget display), `court-session.sh` (a second `SessionStart`
hook: opens the court with the project's open `docs/decisions/` cases; the
verdict stays in the `saiban-orchestrator` skill), `cycle-cost.py` (run by hand after an
implement/fix cycle: reads the session transcript and prices it — see
`docs/design-log.md`), `agents/` (user-level agents such as `saiban-orchestrator`, started
per session with `claude --agent saiban-orchestrator`), and `settings.template.json` itself.
`scripts/install-global.sh` installs them onto any machine, chmod'ing
the scripts back to executable since content-only comparison would
otherwise leave a restored or hand-copied file non-executable. It also
manages the `ci` command (`claude --agent saiban-orchestrator --permission-mode
acceptEdits`, plus the `saiban-orchestrator` skill appended to the system
prompt when installed) in a marked `# >>> aixlper >>>` block of `~/.bashrc`, replaced
in place on every run so it is never duplicated; `--no-shell` skips it.

**Renaming a skill or agent:** add a line to `scripts/retired-names.txt`
(never remove one). `install.sh` removes retired skills, and with `--link`
also any dangling link into the clone; `install-global.sh` removes retired
agents (a link deleted, a real file backed up first). `iterate` became
`saiban-orchestrator` this way (`iterate-reviewer` → `kenji-reviewer`, `iterate-dev` →
`shonin-dev`); the design log keeps the old names as history.

`settings.template.json` also pins `model`. A re-install overwrites whatever
model is currently configured (including a runtime downgrade some other
mechanism persisted to `settings.json`) back to that pinned value — expected,
since the template is the single source of truth for this key, but worth
knowing before running the installer mid-session.

Rules for anything added here:
- **This repo is public.** No credential, no internal hostname, no real ticket
  ID or internal package name. The committed copies are genericized versions of
  the author's real files (`PROJ-1234`, `com.example.*`) — keep it that way.
- Secrets live only in `~/.claude/aixlper.env` (gitignored, `chmod 600`) and
  reach `settings.json` through the `@@ENV_BLOCK@@` marker at install time.
  Never add a real value to `settings.template.json`.
- The installer stays separate from `scripts/install.sh` and must never write
  to `~/.claude/skills/` — development machines symlink those into this repo.
- `jq` and `envsubst` are not assumed present; the script is pure bash + `sed`.

## Skill editing

`~/.claude/skills/<skill-name>/SKILL.md` is a symlink to `skills/<skill-name>/SKILL.md` in this repo. Edit the repo copy — the local install updates automatically. No manual copy needed.
`./scripts/install.sh --link` creates those symlinks (skills, plus the agents in `global/agents/` into `~/.claude/agents`), replacing any existing copy.

## Git workflow

Commit message format: `<gitmoji><semantic>|<message>`

- `semantic` is one of: `feat`, `fix`, `refactor`, `docs`, `chore`, `test`
- Pick the gitmoji from [gitmoji.dev](https://gitmoji.dev) to match the change

Examples:
- `✨feat|add ikuzo-nav skill`
- `🐛fix|correct frontmatter validation`
- `♻️refactor|reorganize skill directory structure`
- `📝docs|update igiari-tdd worked example`

### Auto-commit policy

After completing any change, commit automatically — never ask for permission first.
Tell the user the commit message used so they can request a change if not satisfied.
Then push automatically to the session's designated branch (`git push -u origin <branch>`); never push to any other branch, and never open a PR unless asked.
