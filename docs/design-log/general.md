## Usefulness ablation: gyakuten-ddd, kurae-bash, kanpeki-fp

The author asked which skill looked least useful. The guess was
`gyakuten-ddd`: mostly textbook DDD that a current model already knows, with
`kanpeki-fp` and `kurae-bash` as runners-up. The author said to test before
deciding. The first eval cases for all three were written, each targeting a
rule a model without the skill could plausibly miss, and run on Sonnet with
3 runs per arm and the no-skill ablation on ($2.26 total). Per-case details
are in each skill's `evals/README.md`.

| Skill | Cases | Skill effect |
|---|---|---|
| `gyakuten-ddd` | 4 | **None.** 1.00 with and without on every case. |
| `kurae-bash` | 2 | **Narrow.** Pattern 1 (`bind -x` + `read`): 1.00 vs 0.00. Patterns 6/10: no effect. |
| `kanpeki-fp` | 1 | **Strong.** 1.00 vs 0.00. Without the skill the model doesn't choose the house Vavr style. |

The guess held for `gyakuten-ddd`: on Sonnet the baseline reached every
targeted rule without it, including the contested-term split, the explicit
conform-or-wrap choice, and challenging the senior-staff allocation away from
the Core Domain. The caveat is the one `objection-conception`'s `done-gate`
taught: the prompts state the conflicting facts plainly, so they may make
the problem too visible. Learning mode also has a non-behavioral argument
for keeping it, since the author is learning DDD. The eval can't measure
that. No decision taken yet; this entry records the evidence the decision
will rest on.

### Decision: fold gyakuten-ddd into chottomatte-archi, trim kurae-bash

The author chose the recommended option for each skill.

- **`gyakuten-ddd` is now `chottomatte-archi/references/ddd-strategic.md`,**
  and the skill is retired. The content was moved word for word apart from
  "this skill" wording, following "relocate, never delete". It loads only
  when `chottomatte-archi`'s pointer table sends a reader there: a second
  model, team or external system, or a request to explain a strategic term.
  **Accepted loss:** `chottomatte-archi`'s description is Java-specific, so a
  plain "what's a bounded context" question in a non-Java session no longer
  triggers anything. The ablation showed the model answers that well without
  help.
- **`kurae-bash` keeps seven patterns.** Atomic writes, strict mode and
  `grep -vxF` (old patterns 6, 9, 10) moved to
  `references/everyday-hygiene.md`, because the baseline applied them
  unprompted. Pattern 1 (`bind -x` + `read`), the only one with a measured
  effect, stays first. The remaining patterns were renumbered: the old 7 and 8
  are now 6 and 7. `SKILL.md` went from 13.5KB to 11.4KB.
- **`kanpeki-fp` is unchanged:** it has a strong measured effect.

**Post-change check (Sonnet, 3 runs, 2026-10-04, $1.37):** `kurae-bash`
results were unchanged after the trim (`bind-x-prompt` 1.00 with vs 0.00
without, `bookmark-remove` 1.00/1.00). `chottomatte-archi`'s three cases
scored 1.00 3/3 each with the skill only, after its Related-skills note and
pointer table were edited. That is no regression against its earlier
calibration (0.76–1.00).

## Cross-skill eval: do chottomatte-archi, igiari-tdd and kanpeki-fp load together?

The author asked whether `chottomatte-archi` implies `igiari-tdd`, which
implies `kanpeki-fp`. Skills have no dependency mechanism (the portable
frontmatter has no "requires" field). Each skill's "Related skills"
paragraph tells the model to load the others, so the links are
instructions, not guarantees, and no eval measured them.

**New: root `evals/` + `scripts/eval_skill_chain.sh` + `make eval-chain`.**
A skill's own `evals/` runs against a one-skill plugin, so a cross-skill
case needs a plugin holding all three. The repo root isn't one: a first
attempt with `claude plugin eval .` loaded no plugin (`plugins: []`) and
was discarded ($0.38). The script copies the three skills into a temporary
plugin (`.claude-plugin/plugin.json` + `skills/`) and runs the cases there.
Graders are `tool_used` checks on `Skill` with `input_match` on the skill
name, so the cases run with `--ablation none`.

**Results (Sonnet, 3 runs, $0.83):**
- `skill-chain-natural`: a Java feature request that names no skill. **1.00**:
  all three loaded up front, chottomatte → igiari → kanpeki, before the
  structural plan and the approval pause.
- `skill-chain-from-archi`: the same request plus "use the
  chottomatte-archi skill". **0.33**: only `chottomatte-archi` loads. The
  model presents the structural plan and stops at its approval gate, and
  `igiari-tdd` / `kanpeki-fp` are never loaded.

**Reading:** they load together because each description matches, not
because one skill's text pulls in the next. Invoked by name,
`chottomatte-archi`'s "load the other one too when…" doesn't fire before
its plan gate. The plan the author approves then lacks the TDD test plan
and `kanpeki-fp`'s expression rules. In that run, the plan's public use case
returned `Either` where `kanpeki-fp` now asks for a sealed result at a
public API.

**Not changed yet.** The obvious fix is one sentence in
`chottomatte-archi`'s Related skills: when the task will write production
code, load `igiari-tdd` and `kanpeki-fp` before presenting the structural
plan. But `chottomatte-archi` is the subject of the next planned study
(`docs/next-session-chottomatte.md`), so the change is left for the author
to decide, and `skill-chain-from-archi` is there to measure it.

**Fix applied at the author's request.** One sentence was added to
`chottomatte-archi`'s Related skills: "When the task will write production
code, load `igiari-tdd` and `kanpeki-fp` before presenting the structural
plan, not after its approval". It gives the reason: the test plan is written
against the structural plan, and the plan's signatures must already follow
`kanpeki-fp`. Re-run (Sonnet, 3 runs, $1.18): `skill-chain-from-archi` went
from 0.33 to **1.00**, and `skill-chain-natural` stayed at 1.00.
`chottomatte-archi`'s own three cases (skill arm only, $0.73) all scored
1.00, and `plan-structure-first` still pauses for approval, so the extra
loads didn't weaken the gate. Note for the next chottomatte study: this
sentence is new and co-designed only lightly. Review it with the author like
any other rule.

## Both clients: Gemini CLI copies of the helper agents, lighter README

Gemini CLI added custom subagents (Markdown + YAML frontmatter, in
`.gemini/agents/` or an extension's `agents/`; announced April 2026). So
"subagents aren't portable" no longer held for the helper agents.

- **One source, generated copies.** `global/agents/*.md` stays the source.
  `scripts/gemini_agents.py` writes `agents/*.md` for Gemini, and
  `make validate` fails if they are stale. The alternative, hand-kept
  copies, would drift.
- **The orchestrator is not ported.** It runs as the main session and spawns
  helpers, which is Claude Code behaviour. A first version of the port kept
  the Claude descriptions ("saiban-orchestrator spawns it, not for direct
  use"), so in Gemini nothing would ever call the helpers. Each Gemini copy now
  has its own description: when the main session should delegate, and what to
  hand over.
- **Unverified:** the frontmatter fields, the tool-name mapping (`TOOL_MAP`)
  and the extension's `agents/` discovery come from the announcement and
  third-party guides. The Gemini docs site was unreachable from the session.
  The first live Gemini install should check each one and be logged here.
- **README** went from 28 KB to about 4 KB: install, quick start, the 12
  skills. The saiban tutorials (EN, FR) moved to `docs/`; testing, layout and
  global config to `CONTRIBUTING.md`. The README listed 10 of the 12 skills,
  and CLAUDE.md's table also missed two.

### Follow-up: an exclusion list for the Gemini install

The extension install ships all of `skills/`, so the Claude-only
`saiban-orchestrator` skill reached Gemini too. No exclude option could be
confirmed for the manifest, so the exclusion lives in our own installer:
`scripts/install-gemini.sh` copies skills into `~/.gemini/skills/` minus
`scripts/gemini-exclude.txt`, and agents into `~/.gemini/agents/`. It also
removes an excluded or retired skill already there. `make validate` ties the
list to the descriptions: a skill flagged "Claude Code only" must be listed,
and a listed name must exist. Run here into scratch directories (fresh install,
re-run, stale copies of an excluded and a retired skill removed); not run
against a live Gemini CLI. The extension stays as the alternative.

## court-live: a live page beside the terminal

Started from another developer's dashboard. The author wants an alternative
way to follow the work, not a replacement for the harness. So the page is
read-only: it can't answer a gate, and nothing it does reaches Claude's
context.

- **A plugin, like `court-notify`.** Hooks append one line per event to
  `~/.claude/court-live/<session>.jsonl`; `court_live.py serve` replays the
  files. The same files can later feed statistics (gates, skills loaded, cost).
- **Three panels:** what waits for the user, who has the floor (session and
  subagents, with the current tool), and the docket (the `Resume` blocks).
  Cost and red/green steps are left out of this version.
- **Tool events are async**, so they don't slow a tool call (about 45 ms per
  hook otherwise). They can land out of order; the replay allows for it.
- **Commands are never recorded**, only their description: a command can hold
  a secret. The start of a prompt is recorded.
- **Found by running it for real, not by the first tests:** a refused call
  gets no end event, so it stayed "running" once retried; Esc fires
  `Interrupt`, never `Stop`, so a session stayed "working".
- **Run here** on Linux: one headless session with a subagent, one interactive
  session (a permission refused with Esc, an answer interrupted), and the page
  in Chromium on sample data. **Not run:** a real `saiban-orchestrator`
  session, a real `AskUserQuestion`, macOS, WSL, native Windows.
- **Known limit:** the docket reads `docs/decisions/` in the session's own
  project, so logs kept in a separate documentation repo don't show unless a
  session runs there.

### Follow-up: answering from the page

The author wants to answer Claude from the page too, so it is no longer
read-only by default (`--read-only` gives that back).

- **How.** A second hook, `court_live.py answer`, leaves a request in
  `asks/` and waits for the page. On `PermissionRequest` it returns
  allow, deny, or a question's `answers`; on `Stop` it is an `asyncRewake`
  hook, whose exit code 2 wakes Claude with the user's next message. Measured
  first: the terminal prompt stays usable while the hook waits, so the first
  answer wins.
- **Nothing waits without a running server**, nor in a headless run. The
  entrypoint variable alone missed a nested `claude -p` (it held the run back
  until its timeout), so the parent's arguments are checked too.
- **A refusal uses Claude Code's own wording.** With "refused from the
  court-live page. <reason>", Haiku took the reason for an error text and
  ignored it (1 of 1); with "To tell you how to proceed, the user said:" it
  followed it (3 of 3).
- **Security.** The page can approve commands, so: loopback only, local Host
  names only, a secret per start in the link's fragment, sent in a header
  another site can't send, and no framing. Not a barrier against a program
  already running as the user, which could write the answer file itself.
- **The full tool input is on disk while it waits**, because the user must see
  what they approve; it is deleted once settled. The event log still never
  holds it.
- **Terminal only:** a plan approval (its choices also set the permission
  mode), "always allow", and the next message after Esc (no `Stop` fires).
- **Run here** on Linux, real interactive sessions answered by clicking the page
  in Chromium: allow, refuse with a reason, a question, a next message, and
  one answered in the terminal instead. **Not run:** a real
  `saiban-orchestrator` session, a subagent's permission, a multi-select
  question, macOS, WSL, native Windows.

### Follow-up: the courtroom style

The page looks like a courtroom game: dialogue boxes with the project on the
name plate, a "HOLD IT!" burst on what waits, "OBJECTION!" on a refusal and
"TAKE THAT!" on any other answer, the docket as a paper court record.

- **Only this repo's characters**, as `yells.md` asks: Harinezumi-bengoshi and
  Tanuki-saibankan, drawn in SVG inside the page. No game image or font.
- **The style never replaces the words that matter:** the buttons still say
  "Allow once" and "Refuse", and the bursts are hidden from screen readers.
- `AIXLPER_NO_COURT=1` on the server gives the plain page, light or dark.

## court-notify: the popup shows the repo's own hedgehog

`assets/objection.png` showed a character from a TV series, in a public repo.
Replaced by Harinezumi-bengoshi, drawn from the `court-live` scene.
`assets/objection.svg` is its source: render it at 256x256 with a transparent
background. The drawing stays inside a circle, because the native toast crops
the image to one. The old image is still in the git history. Checked on light and
dark backgrounds and at 48 and 64 px; not seen in a real Windows toast.

### Follow-up: `ci` brings court-live with it

The author wants the page without a separate install or a second terminal.

- `install-global.sh` copies the plugin to `~/.claude/aixlper-plugins/`; `ci`
  adds `--plugin-dir` and runs `court_live.py up`, which starts the server in
  the background, or finds the running one, and prints its link on stderr (so
  `ci -p` keeps a clean stdout). `court` prints it again, `court down` stops it.
- **Not through `/plugin install`:** the installer regenerates `settings.json`
  whole, which drops `enabledPlugins`. Having both is harmless: Claude Code
  loaded the plugin once (checked: one event each, not two).
- **An update restarts the server:** `up` compares a hash of the script, so the
  page can't run older code than the hooks. The link changes then.
- The secret is now also in `server.json`, for the owner only, while the server
  runs: `up` needs it to print the link.
- Run here in a throwaway home on Linux, with a stub and with the real client.
  Not run on WSL or macOS.

### Follow-up: the installer keeps the machine's plugins

`install-global.sh` regenerated `settings.json` whole, so each run turned off
what `/plugin install` had turned on (`court-notify`). It now carries over
`enabledPlugins` and `extraKnownMarketplaces`, and nothing else: the template
stays the source for the rest, the pinned `model` included. Read with `sed`,
since `jq` isn't assumed: a layout it can't read gives a warning, never a silent
loss. `ci` still loads its own copy of `court-live`, which needs no
marketplace.

### Follow-up: the gateway budget on the court-live page

- **One source.** `litellm-budget.py --json` gives the figures and the level
  (60% and 85%, the status line's own limits); the page only draws them. The
  gateway key stays in that script, never on the page or in its data.
- **Asked for only while a page is open**, in a thread of its own, so a slow
  gateway can't freeze the page. The script's 60 s cache is shared with the
  status line; the page rereads it every 15 s.
- No script or no gateway: no bar. A gateway that stops answering: the last
  figures, with "gateway silent since" after five minutes.
- It is the key's budget, for every session and tool using that key, not the
  cost of one session. Checked against a fake gateway, not the real one.

### Follow-up: costs on the court-live page

- **One source again:** `cycle-cost.py` prices the transcripts (`Meter`, which
  reads only what was added); the page draws the figures. Subagents count.
- **The price table was wrong for new models.** It matched by prefix, so Opus
  5.6 took Opus 5's higher price and Fable 5.2 took Fable 5's, and Haiku 5.5 had none. Models now match exactly: an
  unlisted one shows as unknown. Rates checked on Anthropic's pricing page on
  2026-12-26, Haiku 5.5's higher price over 100K tokens included.
- **Checked against Claude Code's `cost-state`:** equal on six short sessions,
  9% under on a long one (background calls aren't in the transcript). The page
  takes the higher of the two, as `cost-state` comes late.
- "Today" is every chat on the machine since midnight, page or not, each
  response once even when a fork repeats it. A card is the whole session, so
  the cards don't have to add up to it.
- Costs are written beside the cards' data, so a new figure never redraws a
  card while an answer is being typed.
- **A company may have its own budget display.** It is the reference then:
  `AIXLPER_LIVE_HIDE=budget,cost` hides either or both.

### Follow-up: a company's status bar feeds the page

- The author's company shows its budget in Claude Code's status bar, from an
  API. A status bar is a command that prints text, so the page runs the same
  command (managed settings first, then the user's, with their `env`) and shows
  its text. No knowledge of the API, and no credential in the plugin.
- At most once a minute, and only while a page is open. It gets the latest
  session's id, folder and cost; the model and the context used are not known
  to the page, so those parts of the line may be empty or generic.
- `install-global.sh` used to replace that status bar with its own. It now
  keeps any status bar that isn't `litellm-budget.py`. The `env` block still
  comes from `aixlper.env`: a variable the company's script reads from
  `settings.json` has to be added there.
- Checked with a fake script and API, not the company's.

### A real FizzBuzz on the court-live page: a free message has no authority

- Sonnet, `igiari-tdd`, eight tests, 19 step commits, about $0.35. The six
  permissions were given from the page and all worked.
- **"Plan approved", sent from the page at the end of a turn, was refused.** It
  arrives as Stop hook feedback, and Sonnet doesn't take that as the author's
  approval. The earlier check used Haiku, which did. A line in the user's own
  `CLAUDE.md` saying these messages are theirs changed nothing (one try).
- That caution is right: any hook could write the same text. So no stronger
  wording. A question asked with the question tool is different: the page's
  answer comes back as that tool's result. Asking for the plan approval that
  way is the likely fix, to try on `igiari-tdd` with the author's agreement.

### Follow-up: cards that fold

- The author found the page too close to a chat and asked for a high-level
  view. A global switch between two views was built first; they preferred a
  fold **per session**, so it replaced the switch. Folded is the default.
- The folded card answers "where is it, and does it need me": the task (Claude
  Code's own title for the chat, else the first prompt), the current step, a
  time bar on one axis for all sessions (last hour at most), time worked and
  time held for an answer, cost, actions, helpers, skills in order.
- What waits for an answer stays in its own section on top, never folded.
- The question card keeps line breaks, so a plan asked as a question (see
  `igiari-tdd`) stays a readable list.
- It all comes from events and transcripts already there; nothing new is
  written.

### Versions on the court-live page

- Asked by the author: the board's version, and one per skill and agent if
  relevant. It is: skills change often, and are linked on one machine, copied
  on another, so "which text did this session follow" had no answer.
- The number is not written in the skills: the portable frontmatter has no
  field for it, and a hand-kept number goes stale. `versions.json`, in the
  plugin, lists the fingerprints of each skill and agent, oldest first; the
  position is the number. `make versions` adds one, `make validate` fails when
  it was forgotten. Numbers start at v1 today; earlier texts have none.
- The hook takes the fingerprint when the skill or agent loads, so an update in
  the middle of a session doesn't change what the page says it ran. `evals/`
  doesn't count. Skills that aren't from this repo show no version.
- Limit: a skill put in the context without the Skill tool (`ci` does that for
  `saiban-orchestrator`) leaves no event, so only the agent's version shows.
- Gemini CLI is left out of the page for good unless it becomes easy: the page
  is built on Claude Code's hooks, and there is no Gemini install to test on.

### The prosecutor on the court-live page

- Asked by the author: a rival facing the hedgehog. Kitsune-kenji, a silver fox
  in a wine-red coat and a ruffled cravat. The costume nods to the genre; the
  character is this repo's own. `kenji` is already the prosecutor here
  (`kenji-reviewer`).
- While a `kenji-reviewer` works in any session, he points and shouts
  OBJECTION!; he stops when the review ends. It means "being checked", not
  "a fault was found": the page doesn't know the verdict.

### A working helper is not "Your turn"

- Found on the first real `saiban-orchestrator` run on the page (Roman
  numerals, started with `ci`): the session ends its turn while a background
  `shonin-dev` works, and the page then said "Your turn". It now shows
  "Working" until the helper ends; the reply box stays, since a message can be
  sent. If a helper dies without its end event, the card stays on "Working"
  until Esc or a new session.
- A cost of zero, before the first answer, is no longer shown.

### First full `ci` run on the page: Roman numerals

- Installer, `ci`, `saiban-orchestrator` in build mode, 19 `shonin-dev`, one
  `kenji-reviewer`, all answered from the page (Sonnet, about 10 minutes, about
  $3.06). One question held the structure and the 18 tests. 20 tests pass, and
  a separate check of -9..4099 finds no wrong result.
- It surfaced the two "wrong state" fixes: "Your turn" with a helper at work
  (above), and an old refused command shown as "Now" during the review.
- 91 permissions were asked, mostly `./test.sh` and `git -C <path> status`
  from the dev helper: neither is in the template's allow list. Not changed.
- The skills' own suggestions from the run, not applied: check that the test
  command exits non-zero on a failure before the first red; no dev helper when
  each test only adds a table row; a refactor from branches to a table must
  not change untested inputs (`refactor 7` did).
- Still raw on the page: Claude's Markdown, and the final report starts with
  the ASCII banner, so the result is below the fold.

### Several chats: colour, emoji, pulse, one frame per repository

- Three real chats at once on one page, two of them asking the same question:
  each answer reached its own chat, and text being typed was kept.
- Each chat has a colour (name plate and left edge), the same on its question
  card, and kept in the browser while the chat is listed. Six colours that pass
  the colour-blindness check for neighbours in the list and are no state's
  colour; a seventh chat reuses one. Emoji and title are there too, so colour is never the only sign.
- The emoji comes from words in the title and first message (English and
  French), no model call: 💬 when nothing matches, and it can be wrong.
- A question card now shows the chat's title: two chats of one project had the
  same name there.
- A dot pulses while a chat works; steady with the reduced-motion setting.
- Chats share a frame only when they are surely together: same git repository,
  worktrees included, or same folder without git; never the home folder.
  Similar titles are not used: a wrong group would mislead.

### The animals really shout

- Asked by the author: a shout must be visible. Before, the fox's OBJECTION!
  was small and at the top only, and the hedgehog had no shout on the page.
- Now a new question or permission makes the hedgehog shout NOT SO FAST! over
  the whole page, and a starting `kenji-reviewer` makes the fox shout
  OBJECTION!, 1.8 s each, one after the other. A small shout stays in the
  courtroom, mouth open, for as long as the chat waits or the review runs.
- It never takes a click. It waits while the page is hidden or the author is
  typing, and is skipped for 10 s after an answer given on the page: 91
  permissions in one run would otherwise mean 91 shouts. No sound.
- The card's HOLD IT! became NOT SO FAST!, the phrase the popup and
  `saiban-orchestrator` already use for a stop.

### Three real `ci` sessions at once: a Windows-like calculator

- One repository, a contract on `main`, three worktrees (engine, number
  display, Swing window), all in `saiban-orchestrator` build mode with Sonnet,
  answered from one page, then joined by one session. About 25 minutes, about
  $11, 50 helpers, 63 tests. No conflict in the merge, because no session
  changed the contract.
- The page held: one frame for the three worktrees, each answer in its own
  chat, both big shouts on real events, up to three requests open at once.
- `kenji-reviewer` earned its place: with 13 planned tests green, it found a
  crash on a second decimal point and wrong results after `=`. After the six
  added tests, 34 sums of my own were right and 20,000 random key sequences
  gave no crash.
- 217 permissions. Maven didn't lower the number: `cd X && mvn ...`,
  `git -C <path> ...` and commands chained with `;` don't match the allow
  list's `Bash(mvn:*)`. Not changed.
- New work sent from the page's message box was again not trusted (Stop hook
  feedback, see the FizzBuzz entry): the session asked for a "yes", typed in
  the terminal. The box now says so.
- A finished card said "Save point: /clear is safe"; it now shows the status
  line of `saiban-orchestrator`'s report.
- Suggested by the runs, not applied: `igiari-tdd`, for an object with state,
  cross each input with each state when planning; `saiban-orchestrator`, one
  short line and no Resume update when the dev helper runs in the background.

### One card per chat

- The author saw each waiting chat twice: under "The judge is waiting for you"
  and in its project's frame. The question or permission is now inside the
  chat's own card, and that section is gone.
- Cards keep their place (by start time) instead of moving up when they wait:
  with a permission every few seconds they would jump all the time. To find
  the one that waits, the counts stay at the top of the window while
  scrolling, and "waiting for your answer" leads to the first waiting card.
- The card and its open questions are kept across refreshes, so text being
  typed is never lost. Checked with three real chats.

### Janken: two `ci` sessions on the one-card page

- Rules and Swing window in two worktrees, then joined: about 12 minutes,
  about $4.74, 27 tests, 98 permissions. 20,000 simulated matches against a
  separate rule table: no difference.
- First real run of v0.12.0: no chat shown twice at any refresh, plans
  approved inside their own card, and finished cards show the result line.

### `git -C <folder> status` allowed in the settings template

- Asked by the author: the dev helper runs it at each step, and it was about
  a quarter of the permissions of the janken run (`Bash(git status)` doesn't
  match it).
- The allow rule alone is unsafe. `*` matches any text, so on Claude Code
  2.1.358 `git -C X push origin status`, `git -C X branch -D status` and
  `git -C X -c core.fsmonitor=<program> status` ran without a question.
- So it goes with an `ask` rule, `Bash(git -C * * status*)`: one more word
  between the folder and `status` asks again (`ask` wins over `allow`).
  Checked with real commands: the two status forms run, the three above, a
  tab in place of a space and a `$(...)` folder all ask. Keep the two together.

### Short titles, and permissions read in one line

- A session started with `--agent`, as `ci` does, gets no title from Claude
  Code (none in its transcript), so its card showed the raw first message. The
  page now makes one: the first clause, 64 characters at most. A real title
  wins when there is one. Unfolded, the card gives the first message; 500
  characters of it are kept instead of 120.
- A permission shows one line: Claude's description, or else how the command
  starts, without the leading `cd` and with long paths cut. Of 436 real
  commands from two runs, only 104 had a description.
- The whole command is one click away, open at once when it is short or holds
  a risky word (`rm`, `git push`, `sudo`, `curl`...), which is also named in
  red. 3 of the 436 did. No warning is not a promise that it is safe: the
  list is short, and the description is Claude's own words.

### A public page on GitHub Pages

- Asked by the author. One hand-written file, `docs/index.html`, served by
  GitHub Pages from `main`, folder `/docs`; `.nojekyll` so files are served as
  they are. No build, no workflow, no outside font or script.
- It follows the banner's style, and gives each skill's real state (tested,
  new, draft) and what is unverified (Gemini CLI, `court-live` off Linux).
- `make validate` fails when its list of skills differs from `skills/`. The
  states are written by hand: update them with `docs/skill-status.md`.

### MIT licence

- Asked by the author: the repo is public and says "install it", but had no
  licence, so nobody could legally reuse it.

### Writing to Claude from the page, as an option

- Asked by the author, with a limit: the page is for following and simple
  answers, it doesn't replace the terminal. So it is off by default
  (`AIXLPER_LIVE_WRITE=on`), adds no new control, and only changes how the
  existing end-of-turn box delivers its text.
- The waiting `Stop` hook types the message with `tmux` instead of exiting 2.
  Claude gets a real prompt, not a "Stop hook feedback" it is told not to
  take as the user's words. No change in the server.
- Not chosen: Remote Control (another page, no gateway or API key) and
  channels (preview, and an outside event, not a prompt).
- It types only in an empty input box. The first real run proved the need:
  Claude Code was showing "Make auto mode your default?" with Yes selected,
  and an Enter would have accepted it. A draft is kept too. Both cases fall
  back to the old way.
- A leading `!` gets a space (it would run a shell command), control
  characters are removed, a last space closes the `@` menu.
- Run for real through the installed `ci` (Linux, Haiku): page and terminal in
  turn, several lines, accents, `!`, `@`, a draft. Not seen: a grey suggested
  prompt in the box. Not tested: Mac, WSL.

### The public page in French

- Asked by the author, with the rule that both languages stay up to date
  (`CLAUDE.md`, "Public page"). Two hand-written files, one shared style and
  script; no translation tool, no language redirect: a link on each page.
- `make validate` compares their structure (tags, classes, ids, skills in
  order), so a block added in one language only fails. The text isn't compared.

### The Workshop tab: what to improve, for the author

- Asked by the author: a second tab to improve aixlper easily. Mocked up first,
  then approved: "What to improve" and "Quick note". "My versions" is for later.
- It adds no process: `ci` already ends with "Improvements" in the decision
  log, and improve mode already harvests them. They were only easy to forget.
- One text file, `~/.claude/aixlper-notes.md`, is the whole state: the notes,
  the picked lines `[>]`, the settled ones `[x]`. The page, improve mode and a
  text editor all use it. Decision logs are never written.
- The page starts nothing and changes no skill: it gives a command for the
  terminal, always the same one, since the picked lines are in the file.
- Shown only when the skills are linked to a clone: improve mode needs one,
  and other users of the plugin never see the tab.
- Nothing recognises two wordings of one idea: suggestions are grouped by
  skill, and spotting repeats stays the inspector's work.
- The real logs of three runs used four layouts for "Improvements": the reader
  takes them all, and the skill now asks for `- <skill>: <change>` lines.
- `workshop.py` is apart from `court_live.py` and loaded by the server only,
  so the hooks stay as fast and can't fail on it.

### The page moves to Vue, without a build step

- The author's rule: "if you are not here I must be able to do something". One
  file of 660 lines that built its HTML in JavaScript didn't allow it.
- Vue 3 from one file kept in the repository: works offline, no npm, no build.
  `.vue` files would need a build, so each component is a plain `.js` file with
  its template on top. One job per file, `app.js` first.
- Vue's development version, though bigger (580 KB, local): the production one
  says nothing useful on a typo. Its warnings are written on the page.
- What you type is kept by request, outside the components: a card that moves
  to another frame can't lose it.
- Checked against the old page: same data, 42 views, identical to the pixel but
  for a gap that is gone on the empty page. That comparison was thrown away.
- The server gives only the `.html`, `.css` and `.js` files of `page/`, by name.

### A message being written survives Claude going on by itself

- Seen in a real run (Minesweeper, two `ci` sessions): the orchestrator stops
  while a helper works, then goes on when it reports. The message form goes away
  with the pause, and the text half written went with it. The old page did it too.
- The text is now kept by chat, not by request: shown while Claude works, back in
  the box at the next pause, emptied only once sent. Lost if the page is reloaded.

### A waiting request must never be hidden

- Found in the Minesweeper run: `mokugeki-tester` asked to read five pictures at
  once, and the page showed "Thinking" for 19 minutes while the terminal waited.
  A call starting 0.5 s after a request was taken as proof that it was settled.
- Timing can't tell: in the real logs, calls of one message start up to seconds
  apart, and those of the next one as little as 0.84 s later.
- What Claude Code does when you answer in the terminal, tried for real: "Yes"
  gives the end event of the tool; "No" or Esc stops the waiting hook (SIGTERM);
  "No" with a comment gives nothing, except the result in its own record of the
  conversation. The hook now uses these four signs, and no guess.
- A helper's record is written in order: a refusal can stay shown until the
  requests before it are answered. Too long is better than hidden.
- The guess stays where no hook waits (`--read-only`), with whole batches: calls
  with less than a second between their starts were asked together.

### The page explained with drawings

- Asked by the author, to understand the Vue page: `docs/court-live-page.md`. A
  picture of the real page with the component and file on each part, then the
  components, the way of the data, and one click from start to end.
- The three diagrams are Mermaid: text the author can edit, drawn by GitHub.
