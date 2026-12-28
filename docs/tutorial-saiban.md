# Tutorial: the `saiban-orchestrator` agent

*Version française : [tutorial-saiban.fr.md](tutorial-saiban.fr.md).*

`saiban-orchestrator` is a **Claude Code agent** (not portable to Gemini CLI) that runs
the [aixlper skills](../README.md#skills) for you, in the right order, and stops only when a decision
is really yours. It keeps a written trail of every decision, so you can follow
the work from anywhere, your phone included.

The names follow the skills: an Ace Attorney word, then the role. The words
come from a trial: *saiban* (the trial) runs the case, *kenji* (the
prosecutor) reviews each AC and never fixes, *shonin* (the witness) writes the
code without hearing the test plan, *mokugeki* (the eyewitness) checks a
screen without knowing what was changed, and *tantei* (the detective) investigates
how the skills were used. They were `iterate`, `iterate-reviewer` and
`iterate-dev` before; the installers clean up the old names.

| Name | Goal | Why it is a separate agent | Started by | Can edit |
|---|---|---|---|---|
| `saiban-orchestrator` | Orchestrator: picks the mode and the skills, runs the loop, asks you at the gates | It replaces you for a known process, so it must run as the main session to ask you questions | You (`ci`, or `/saiban-orchestrator`) | Yes |
| `kenji-reviewer` | Reviewer: checks each AC's work against the skills, reports, never fixes | Fresh eyes and no write access: it can't fix what it reviews | `saiban-orchestrator`, after each AC | No |
| `shonin-dev` | Implementer: writes one GREEN without seeing the test plan or the ACs | It must not know what tests come next, so its code can't be biased toward them | `saiban-orchestrator`, the GREENs of a large TDD run, one dev per run (fix, build) | Yes |
| `mokugeki-tester` | UI tester: writes and runs each AC's Playwright check, reports what it saw | It must not know the change (diff, app source, design), so its check follows the AC, not the code | `saiban-orchestrator`, UI mode, one tester per screen | Check files only |
| `tantei-inspector` | Inspector: reads how the skills were used, proposes changes to them | Read-only, and must not know the working session's reasons; its long reading stays out of the main session | `saiban-orchestrator`, improve and contribute modes | No |

The four helpers run on Sonnet whatever model the main session uses
(`model: sonnet` in their frontmatter): their work is following written
rules, where Sonnet measured level with Opus. The orchestrator uses your
session's model; pick Opus with `/model` when the planning needs it.

### 1. Install

```bash
./scripts/install-global.sh   # copies global/agents/*.md to ~/.claude/agents/
./scripts/install.sh          # the skills themselves
```

`install-global.sh` also adds the `ci` alias to `~/.bashrc`, in a block
marked `# >>> aixlper >>>`. Re-running replaces that block, never duplicates
it, and touches nothing else (`--no-shell` to skip it). Open a new terminal
afterwards.

To install only the agents: `cp global/agents/*.md ~/.claude/agents/` (then
add the alias by hand). Nothing changes in your projects until you ask for
the agent.

### 2. Start it

From your project folder:

| You want | You type |
|---|---|
| Agent mode (`saiban-orchestrator`) | `ci` |
| The normal assistant | `claude` |

`ci` is `claude --agent saiban-orchestrator --permission-mode acceptEdits`: it edits
files without asking each time; commands and pushes still ask. It also adds
`--append-system-prompt-file ~/.claude/skills/saiban-orchestrator/SKILL.md`
when that file exists, so the skill is in context from the start: the
agent's `skills:` preload is ignored when the agent is the main session
(checked).

`ci` also loads the `court-live` plugin, starts its page in the background
when it isn't running, and prints the link first: open it to follow the
session and answer from the browser. When Claude runs full screen (the global
config sets it), it covers that link: type `court` in another terminal.
`court` prints the link again, `court
down` stops the page, and `AIXLPER_LIVE=off` leaves both out. The
page shows one card per session: unfold it to read the conversation and reply.
It also shows the gateway budget, when one is configured, what each session
cost and today's total. Those costs are estimates at Anthropic's list prices:
`AIXLPER_LIVE_HIDE=budget,cost` (or only one of the two) hides them where your
company has its own display. If that display is Claude Code's status bar, the
installer keeps it, and the page shows its text in place of the budget bar. Set the variable before the page starts (`court down`, then
`ci`). The plugin is a
copy in `~/.claude/aixlper-plugins/`: re-run `install-global.sh` to update it.

Two opt-in cost settings, both read by `ci` itself:

- `AIXLPER_CI_EFFORT=high` (or any level) adds `--effort` to every `ci`
  session. Unset, the client's default applies. Not a measured saving: on
  two Sonnet eval runs, `high` cost more, not less.
- `~/.claude/ci-mcp.json`, when it exists, limits `ci` sessions to the MCP
  servers it lists (`--strict-mcp-config`). Every server's tools are re-sent
  on every call, so list only those the orchestrator uses (an IDE, a ticket
  tracker). Plain `claude` keeps all of them.

To see where a real ticket's money went, run `~/.claude/cycle-cost.py` in the
project after the session (or `--all` for the whole session).

It only applies to that session: plain `claude` stays the normal assistant,
though its direct mode covers questions and quick edits too. Tip: `alias ci='claude --agent
saiban-orchestrator --permission-mode acceptEdits'` lets it edit files without asking
each time (commands and pushes still ask). The mode has to be on the command
line: `permissionMode` in the agent file is ignored when the agent is the
main session (checked). Avoid `"agent": "saiban-orchestrator"` in a settings file unless you want
every session there to start as `saiban-orchestrator`, since it replaces the default
system prompt.

Then describe the work in your first message. Two examples:

- **Fix mode** (a clear change to existing code):
  *"Bug: an account created as `alice` cannot log in as `Alice`. Usernames
  must be case-insensitive."*
  It uses `igiari-tdd` + `kanpeki-fp` (+ `kaizen-refactor`), nothing else.
- **Build mode** (something new):
  *"Ticket PROJ-8: lock an account after three failed logins. AC1: ...
  AC2: ..."* It uses `chottomatte-archi` first, then `objection-conception`
  for the ticket and its acceptance criteria (ACs), then TDD.
- **UI mode** (a web front end, for example Nuxeo): each AC gets a
  Playwright check (`shoko-playwright`), run against the app redeployed
  with Podman. Already passing: the AC is met. Failing: it changes the code
  until it passes, or, for a change only you can make (Nuxeo Studio
  Modeler), tells you what to change and waits for your hot reload. One
  screen at a time, each finished screen a save point. No unit-test TDD here.
  Two tabs can work two different screens at once, in the same folder (not
  a worktree: the server only sees the folder its volume syncs). Each tab
  touches and commits only its own screen's files, and asks you before
  restarting the server, since that breaks the other tab's checks.
- **Think mode** (thinking and analysis only): `objection-conception`
  alone; `chottomatte-archi` only if you ask for it (or agree when it
  proposes it). It reads the code it needs, writes only the design files,
  never code.
- **Improve mode** (the skills and agents themselves): *"improve the skills
  from my last runs"*. `tantei-inspector`, read-only and fresh, reads your
  decision logs, retros, process notes and session transcripts, and proposes
  exact wording changes with the evidence. It can also feed the skills from
  good code: any mode logs a `Seen:` line when it meets some (or point to a
  file yourself), and improve mode turns it into a genericized proposal
  marked "observed, not proven". You accept or reject each one;
  accepted ones are applied and committed in your aixlper clone, never in the
  project. Needs the skills installed with `./scripts/install.sh --link`,
  otherwise it only prints the patch. It can also learn from another team's
  skills (*"compare our team's review skill with mine"*): only what holds
  beyond that team, rewritten, never copied.
- **Contribute mode** (give a skill to another team's skill repo):
  *"contribute tantei-debug to the team skills in ~/work/team-skills"*.
  It checks the target for an overlapping skill first, has
  `tantei-inspector` sort each rule into shared practice or your own
  opinion, asks you to confirm the sorting, then writes a neutral version
  (no theme, the project's conventions first, opinions only as options) on
  a branch in the target, in its format. Never pushes.
- **External skills** (any mode): list a team's skills in
  `~/.claude/external-skills.md` (private, never in this repo), each with
  what it is for, when it applies and its role (reinforces an aixlper
  skill, fills a gap, or replaces one in a given project), and the
  orchestrator loads it at that step. Format:
  `skills/saiban-orchestrator/references/external-skills.md`.
- **Direct mode** (anything else): a question, a small edit, a command. It
  just does it, with no ceremony, so you never need plain `claude`.

It proposes the mode; you confirm. Options you can add to that first
message:

| Say | Effect |
|---|---|
| `pre-approve TDD plans` | No approval per AC plan. |
| `yolo` | The orchestrator takes the decisions itself (plans, forks, deviations, review fixes) with the same skills and agents, logs each one, pushes to a feature branch (never the default branch, never force, no pull request), keeps the result launchable with one command at every push (a mobile app included, with a `Run` section in the README), and lists them for you at the end. Other pushes, deleting and other hard-to-reverse steps are still asked, all together at the end. Like every mode, it does not stop at save points unless you add `with pauses`. `yolo off` ends it. |
| `with pauses` | Stop after each AC, screen and mode switch (by default it keeps going and only marks save points). |
| `no review` | No `kenji-reviewer` after each AC (build mode). |
| `no tester` | In UI mode, the orchestrator writes and runs the checks itself instead of `mokugeki-tester` (on by default; about 1.6× the cost on a small screen, benefit not yet shown). |
| `with review` | In fix mode, a `kenji-reviewer` pass on the fix (off by default; about $0.30). |
| `with dev` / `no dev` | Force `shonin-dev` on or off. Without either, the orchestrator turns it on by itself: for a build ticket with two or more ACs or a plan of four or more tests (said in the plan you approve), and for every later green as soon as one of its own greens is caught building ahead of its test (a planned test passing on arrival, the audit's `ahead` count, or the reviewer). Off otherwise. With it, the code is written by one agent per run that only sees the failing tests, not the plan; it costs about 1.9× on katas, benefit not yet measured. |

### Which mode?

Pick it before you write the first message, by asking these in order; the
first "yes" is the mode. Name it at the start of the message ("fix: ...",
"build: ...") or let it propose one and confirm.

1. **Is it about the aixlper skills or agents themselves?** → improve.
2. **Do you want analysis or a design, no code yet?** → think.
3. **Is it proven in a browser (a screen, a web front end)?** → ui.
4. **Does it need new structure: a new class, interface, collaborator or
   boundary?** Or a ticket whose ACs must be traced and proven? → build.
5. **Does it fit inside the existing classes** (a bug, a missing branch, a
   small behaviour change)? → fix. If you don't know yet *where* the bug
   is, say so: fix mode starts with `tantei-debug` to find it.
6. **Anything else** (a question, a one-line edit, a command) → direct.

Bug or feature does not decide fix vs build; structure does. A missing
behaviour that is one more branch in an existing method is a fix; a bug
whose real cure is a new retry component is a build. Rule of thumb: if you
need to draw a new box on the architecture, it's build.

Wrong guess? Say the new mode at any time ("now build it", "think mode"):
it switches at once, records it in the `Resume` block and loads the new
mode's skills. If it sees the mode is wrong itself (a fix that needs
something new), it stops and proposes the switch; it never switches
silently.

### Agent or plain session?

- **You know the process** (a ticket, a fix, a UI change, a design): start
  straight with the agent, `ci`. It is autonomous from the first message.
- **You don't yet** (exploring, a one-off): plain `claude`.
- **You can't switch a session** between the two: the prompt is fixed when
  the conversation starts and stays on resume (checked). Move between them
  through files instead: a new `ci` session and *"resume PROJ-8"* picks up
  from the decision log's `Resume` block.
- **Already in a plain session** and the process turns out known? Type
  `/saiban-orchestrator`: the same process loads as a skill, with the default assistant
  around it. The agent and the skill share one text, so nothing drifts.

### 3. What happens

1. **One approval up front** (build mode): the structural plan, the AC check
   and any contradiction in the ticket, quoted on both sides.
2. **One TDD run per AC**, true TDD rather than test-first: one test at a
   time, seen failing, then the least code that passes it, then a refactor;
   never a batch of tests written ahead. The run ends with the full build
   and an audit of the git history that proves each test was red first.
3. **A review per AC** by `kenji-reviewer`, which can read but never edit:
   is the AC really proven, does the structure hold, nothing extra?
4. **The AC record is updated** in `docs/ticket/<id>/acceptance.md` (from
   three ACs on, an index plus one `ac/AC<n>.md` per AC), then committed.
5. **A save point**: it keeps going, but you may `/clear` there.

It asks you only for hard-to-reverse actions, real forks, deviations from
an approved plan, out-of-scope work, or an unclear AC. Everything else, it
decides and writes down.

### 4. Follow it and save money

- `docs/decisions/<topic>.md`: every decision, why, and what was rejected.
  Its `Resume` block always says where the work stands.
- `docs/ticket/<id>/`: design, ACs with their evidence, difficulties met.
- Context gets expensive as it grows. Every turn ends with either
  *"💾 Save point: /clear is safe"* or *"⛔ Don't /clear now: <why>"*. Save
  points come often (each committed TDD step, each AC, each screen, even an
  open question once it is written down), and asking *"can I clear?"* makes
  one at once when it can. Interrupt, type `/clear`, then
  `claude --agent saiban-orchestrator` and *"resume PROJ-8"*: it continues from the
  `Resume` block instead of re-reading everything.
- Forgot the topic? Start `ci` with no topic (or ask *"where were we?"*): it
  lists the open decision logs, one line each with mode and next step, and
  asks which to resume. A log marked `Status: done` at the finish is no
  longer listed.
- Two tasks at once? Your local server runs one version of the code at a
  time. Keep the first task in the folder the server serves; give the
  second its own branch (and, outside UI mode, a git worktree) for code
  and unit tests. Each AC finished away from the server is listed as
  `Not on server` in its `Resume` block and counted in the recap, so it
  isn't forgotten. To check it, the orchestrator lends the server to the
  second task (redeploys its jars, or checks out its branch in the served
  folder for Studio Designer), runs the checks, then puts the first task
  back, saying each time which branch the server runs.
  To test both together, it merges them on a throwaway branch and runs
  both tasks' checks; fixes go on the task's own branch, never there. To
  base one on the other (rebase), it asks first if the branch was pushed,
  notes `Based on` in the `Resume` block, and runs that task's checks again.

It commits locally, never pushes, and never writes to Jira unless asked.

**Cost, measured** on a two-AC ticket: about $2.60 on Sonnet, $6.30 on
Opus without `shonin-dev`; with it (one spawn per GREEN, before it became
one per run) about half more, about $4 on Sonnet. A small fix-mode bug: about $0.30 without it, measured before
it was the default.

### 5. Improve it

The final report always ends with **Improvements**: friction it hit and the
exact wording it would change, in the agent or a skill. It never applies
them itself. Edit `global/agents/saiban-orchestrator.md` (or the skill) and reinstall,
or symlink `~/.claude/agents/saiban-orchestrator.md` to the repo file so edits apply at
once.

When your skills are linked to a clone (`./scripts/install.sh --link`), the live
page has a **Workshop** tab: it gathers these suggestions from all your projects,
takes your own quick notes, and gives the command that starts improve mode on
the ones you pick.

