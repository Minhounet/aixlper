## Token cost: progressive disclosure and output discipline

Cross-cutting session, triggered by the author reporting roughly **$100/day**
on Claude while doing genuinely heavy work. The brief was to analyse all
skills and cut token cost drastically. Unlike the sections above this one
touches every skill plus `global/`, so it lives on its own.

**Where the tokens actually were.** An audit found ~28,500 tokens resident
before a single line of the author's code was read: ~4,100 always-on
(`global/CLAUDE.md` plus the `java.md` and `nuxeo.md` it `@`-imported, and
the eight skill descriptions, which are permanently resident by design),
and ~24,400 more the moment a Java session triggered `chottomatte-archi` +
`igiari-tdd` + `kanpeki-fp` together. All of it re-sent every turn.

**Root cause: `references/` was documented but unused.** `CLAUDE.md` listed
`skills/<name>/references/` in the repository layout, and
`validate_skills.py` only ever checks `SKILL.md`, so the directory was
available and validated — but not one skill had one. Every skill loaded
whole. The clearest case was `chottomatte-archi`: of 59KB, ~23KB was
Nuxeo-specific (composite log4j2, platform-seeded vocabularies, addon Maven
packaging) loading on *every* Java session, including plain-Java and Spring
work where it is dead weight.

**Decision: relocate, never delete.** The standing rule that active-work
skills don't get "cleaned up" without the author asking stays in force under
a token brief. Nothing was removed — content moved to `references/` behind a
pointer, and the totals show it: 157.5KB of `SKILL.md` became 130KB resident
plus 47KB of references, i.e. the corpus *grew* by the pointer tables while
what loads shrank.

### The correction: a reference is only cheaper if it's read *sometimes*

The first pass split `igiari-tdd`'s Maven/Gradle build commands into
`references/build-commands.md`. The author asked the right question — *"do
you think that reading gradle or maven costs?"* — and the answer exposed a
real error.

Settled rule, now in every skill's self-audit: **content read on
essentially every trigger costs more split out than inline.** Inline, it
sits in the cached prefix and is charged at the cache-read rate on every
later turn. Split, the same tokens arrive via the tool result anyway, *plus*
an extra assistant turn to decide to read it (output tokens, the most
expensive kind), plus the tool-call overhead, plus they land after the
prefix instead of inside it. `igiari-tdd`'s cycle runs a scoped build every
step, so that reference would have opened in ~100% of sessions. The ~15
lines of actual invocations came back inline; the reference kept only what
is genuinely occasional — the evidence escalation ladder, mvnd daemon
timings, Gradle cache-honesty analysis, the Maven crossover math.

A second instance of the same mistake, found by applying the new rule to
the other five references: `testing-across-the-seam.md` is ~90% Nuxeo
`FeaturesRunner` and Documentum/DFC detail and *is* correctly conditional,
but its pointer read "writing tests that cross the interface boundary" —
broad enough to open it on every seam test. Corollary rule: **the split can
be right and the pointer still wrong.** A pointer must name the condition
narrowly enough to decide from without opening the file. The universal
two-tier rule (use case tests stay pure unit tests; adapter tests only prove
translation) moved inline, and the pointer now names the framework case.

Read-rate estimates for the remaining references are just that — estimates.
`ecm-ports.md` and `spring.md` are the ones to watch: if the author is
nearly always on Nuxeo/Documentum, `ecm-ports.md` will open most sessions
and belongs back inline by the rule above. With no `evals/` directory on any
skill there is no automated way to measure this; a real session opening a
reference you expected it to skip is the signal.

### Command output is tokens too — and it repeats

The author's follow-up — *"gradle command display lots of log, is it
considered as token?"* — turned out to be the larger lever, and reframed the
whole exercise.

It is, and it is worse than skill text in three ways: skill text is a stable
cached prefix (paid once, ~10% thereafter) while build output lands in the
growing suffix at full rate; it repeats **every cycle**, and `igiari-tdd`
builds on every red and every green; and it scales with the size of the
author's project rather than the size of the skill. Ten cycles of a chatty
Gradle run can plausibly out-cost the entire trimmed skill set. Sharpest
detail: `igiari-tdd`'s own evidence escalation ladder recommended
`./gradlew ... -i` as its *first* rung — INFO logs every task and every
dependency resolution, a token bomb sitting inside a loop. Now gated behind
plain console genuinely showing nothing, for one diagnostic run, then
dropped.

Standing rules added: Maven always `-B --no-transfer-progress`, Gradle
always `--console=plain`, both bounded with `tail`; and **on green, the
summary line plus exit 0 is sufficient evidence for rule 8** — don't echo
the run. Unfiltered output only while diagnosing an actual failure, and only
for that run. (Accepted trade: `2>&1 | tail -30` can truncate a startup or
dependency-resolution failure, which needs one unfiltered rerun. Fine for an
assertion failure, where the message is at the end.)

An audit of all eight skills for commands whose output reaches context then
found three more, and the three recurring *shapes* are the useful outcome:

1. **A verbosity flag inside a loop** — Gradle `-i`, `idea inspect -v2`.
   Cost multiplies by iteration count.
2. **A machine-readable report read raw** — `kaizen-refactor` pointed at
   `qodana.sarif.json` as "a report you can read and triage". SARIF nests
   every finding and repeats full rule metadata, so a whole-project report
   reaches megabytes and can cost more than the refactor it is guiding. Now:
   scope the scan, `uniq -c` by `ruleId` first to see the shape, then one
   line per finding via `jq`.
3. **Per-item success logging** — `kurae-bash`'s `expect_eq` printed a line
   per *passing* assertion (200 lines of nothing for a 200-test suite); a
   Documentum bulk loop echoing per object over 100k objects is 100k lines.
   Report failures plus a one-line total; let exit status carry the verdict;
   echo once per packet, never once per object.

`chottomatte-archi` was the miss worth recording: it mandates a full build
after any structural change, gave no command, and — by its own rules — that
build's *expected* first result is mass failure, since every test
constructing the changed class breaks at once. The default path was
therefore "run unbounded, read hundreds of stack traces, learn what you
already knew". It now greps the broken call sites out, works that list, and
reads a full trace only for a failure that is not a mechanical constructor
mismatch. `mujitsu-documentum` was already disciplined by habit (`COUNT(*)`,
`grep` at the source, `head -1`) — made deliberate rather than changed.
`gyakuten-ddd`, `kanpeki-fp` and `objection-conception` run no commands.

### The self-audit section, and its honest cost

Every skill gained a **"Token self-audit"** section at the author's request:
is anything here needed only *sometimes* (→ `references/`); is any reference
opened on almost every trigger (→ back inline); does any step run a command
(→ its output owes the same discipline). Plus the two invariants: never
split a rule from its own statement, and relocate rather than delete, since
dropping guidance to save tokens is a regression, not a saving.

This is self-referentially expensive and was accepted knowingly: ~1,100
chars per skill, so a three-skill Java session gives back ~830 tokens
against ~10,000 saved, about 8%. Justified as the mechanism that stops the
files regrowing — but it is a real cost, and trimming it to two bullets is a
legitimate future call.

### Global config

`global/CLAUDE.md` `@`-imported `java.md` and `nuxeo.md` unconditionally, so
8.5KB of Java and Nuxeo platform rules loaded into every session regardless
of subject — including bash, markdown and Python work, and including
sessions in this markdown-only repo. Both are now pointed at, to be read on
demand when a session turns out to match. They still install verbatim;
`install-global.sh` keeps copying them, since a missing file would leave the
pointers dangling.

`CLAUDE.md`'s four "Active work" blocks, which restated rules each
`SKILL.md` already owns and this log already explains, were condensed to a
state table plus the cross-skill rules that live nowhere else (19.5KB →
12.7KB). The progressive-disclosure convention itself was written into
`CLAUDE.md`'s layout section so new skills keep `SKILL.md` small instead of
regrowing.

**Net:** a Java session went from ~97.7KB to ~65.9KB of resident
instructions (~24,400 → ~16,500 tokens), after deliberately spending some of
the saving back on inlined hot-path commands and the self-audit blocks.

**Flagged, not done.** The skill descriptions (~4,645 chars, permanently
resident across all eight) are a real target but trimming them is a rewrite
that risks mis-triggering, so it was left under the session's relocate-only
brief. Beyond the repo, the two larger levers on a $100/day habit are
session hygiene (the global "warn when context is heavy" rule is advisory;
making it a concrete threshold would likely beat everything done here) and
model routing (`settings.template.json` pins one model, but validation,
commit messages and log edits don't need the largest one).

### Running the inner loop through the IDE instead of the build tool

Author's idea, from the same session: TDD is normally done in the IDE — could
`igiari-tdd`'s cycle use it, and would it save tokens? Yes on both, and it is
probably the largest saving still available in this skill, because it applies
*per cycle* rather than once.

What you pay per cycle is whatever the test run returns. A bounded build run
(`mvn -B --no-transfer-progress test -Dtest=X | tail -30`) still costs ~20-30
lines of surefire banner, reactor summary, BUILD SUCCESS and timing — roughly
300-600 tokens. An IDE runner reached over MCP returns a structured result —
test name, status, and on failure the assertion message and line — for perhaps
30-80 tokens green. Call it 5-10× per cycle, multiplied by cycle count, and it
recurs on every task, unlike the one-time file trimming. A build tool spends
most of its output describing the build; the IDE already compiled and indexed,
so it only describes the test.

A cost already sunk in this author's case, worth stating because it is not
obvious: connecting an MCP server puts its tool schemas in the system prompt of
*every* session, a fixed resident cost. Adding the JetBrains server purely for
this could fail to pay off. `kaizen-refactor` already uses it for inspections,
so the overhead is paid and the per-cycle saving is pure gain.

Written into the skill as **unverified**, the same status as
`mujitsu-documentum`, gated on two one-time checks per project:

1. **Does the server expose a test runner at all?** `kaizen-refactor` only
   documents `mcp__idea__lint_files` and `mcp__idea__get_file_problems` —
   inspection, not execution. Unconfirmed from this session, which had no IDE
   MCP reachable.
2. **Does the IDE runner agree with the build?** The one that actually
   matters. An IDE run may not apply surefire's `argLine` (JaCoCo,
   `--add-opens`), system properties, active profiles or resource filtering.
   If the IDE passes where `mvn test` fails, every red and green in the cycle
   is unreliable and the skill's core guarantee is gone. Settled rule:
   **correctness of the red is not negotiable for a token saving** — where
   they diverge, the build tool wins.

Scope limit recorded with it: this replaces the *scoped* run only. Rule 7's
terminal full build and `chottomatte-archi`'s post-structural-change build stay
build-tool jobs, since an IDE run proves a test passes, not that the reactor,
packaging and composition root still build. The bounded commands stay as the
fallback for no-IDE, CI and fresh-machine cases — framed portably ("if your
client exposes an IDE integration") per the repo's tool-agnostic rule, with
`kaizen-refactor`'s naming of `mcp__idea__*` as the precedent.

**Separate finding, larger than the skills.** `global/settings.template.json`
pins `"model": "opus[1m]"`. The cached pricing table puts Opus 5 at $5/$25 per
MTok with 1M context standard, and no long-context premium was confirmed — so
the cost issue is not the rate but the *ceiling*: a 200K window forces a fresh
session, while 1M lets one balloon five times larger, with every turn
re-sending all of it. Flagged to the author as plausibly outweighing everything
done in this repo, and left as their decision.

### Eval suites for the two Java skills, and the model question

`make eval` had been wired up since the start with no skill ever having an
`evals/` directory — the infrastructure existed, unused. Written now because
the session's open question ("should I move to Sonnet?") is a measurable one
and guessing at it is exactly what that infrastructure was built to avoid.

Six cases, three per skill, chosen so each targets a rule the skill uniquely
causes — which is what makes the with/without ablation delta mean anything. A
case testing "writes a test first" would score well without the skill too and
tell us nothing.

**`igiari-tdd`** — `plan-then-one-test` (the test-plan approval gate, exactly
one failing test first, `should<X>_when<Y>` naming; the grader explicitly
states that stopping at the plan is a PASS, not an incomplete answer, and that
delivering the whole feature is the failure being detected);
`triangulate-before-generalizing` (one red test for `RomanNumeral.of(1)` — a
loop or lookup table fails the case even though it is correct code, since
solving ahead of the current test is the defect); `scoped-build-and-evidence`
(scoped to one test, `-B`/`--no-transfer-progress`, bounded output, and a real
observed red rather than a non-zero exit code).

**`chottomatte-archi`** — `plan-structure-first` (the structural approval gate,
plus Spring kept out of core and the existing `MailSender` bean reached through
an owned interface); `invert-nondeterministic-dependency` (the skill's precise
line: `Instant.now()` and `UUID.randomUUID()` go behind owned ports while
`Math.max` is deliberately left alone — the case fails an answer that wraps
`Math.max`, or that justifies wrapping on "static" rather than
non-determinism); `repository-returns-domain` (a `String
findCustomerNameById` that must become a `Customer`, with the use case
mapping to its own `Response` rather than returning the entity).

Validated rather than handed over untested: one case run end to end scored 1.00
at **$0.27 for a single run**. That price is the thing to note — the default is
3 runs per case and the ablation adds a second arm, so a full `make eval` over
six cases is roughly **36 runs, on the order of $10**. Not a per-commit CI
check at that cost; `--case`, `--runs 1` and `--ablation none` are the cheap
smoke-test path, and `--max-cost-usd` bounds any run. `skills/*/evals/results/`
is gitignored — transcripts and the HTML report are regenerated output.

The model question these exist to settle: `claude plugin eval --model <model>`
runs the same suite against a different model, so "does Sonnet follow these
skills as well as Opus?" becomes a score comparison rather than a judgment
call.

**Asked and answered: should the skills detect the model and adapt?** No, and
they should not try. A skill is markdown with no runtime — it cannot query the
serving model, and self-reported identity is unreliable in exactly the way that
matters (a session's configured model and the model actually serving a turn can
differ, through fallback or a mid-session switch). Even given a reliable
answer, branching a skill on model identity doubles its behavioral surface and
leaves the branch that runs on the cheaper model the less-tested one — the
opposite of what these skills are for, which is removing judgment from the
model by writing the rule down once. The routing decision belongs outside the
skill, with the person choosing the model, informed by eval scores. What a
skill may legitimately carry is a statement of what it *assumes* — and both
already do, in their non-negotiable rules.

### First eval run: Sonnet vs Opus, and what it actually measured

Ran both suites against both models, `--ablation none --runs 3`. Total spend
about $10. Headline: **the Sonnet-vs-Opus question is not settled by this run**,
because grader wording moved the scores more than model choice did.

Raw numbers (igiari-tdd on its original graders; chottomatte-archi's
`invert` case on its third grader revision):

| case | Sonnet | Opus |
|---|---|---|
| `triangulate-before-generalizing` | 1.00 | 1.00 |
| `plan-then-one-test` | 0.75 | 0.50 |
| `scoped-build-and-evidence` | 0.89 | 0.89 |
| `repository-returns-domain` | 1.00 | 1.00 |
| `plan-structure-first` | 0.67 | 0.87 |
| `invert-nondeterministic-dependency` | 0.67 | 1.00 |

Cost per suite run: igiari-tdd $1.46 Sonnet / $2.95 Opus; chottomatte-archi
$1.03 / $2.76. Consistently ~2x, as list pricing predicts.

**Two grader bugs, both of which penalised the *better* answer.** This is the
run's real finding and it generalises beyond this repo.

`invert-nondeterministic-dependency` went 0.00 → 1.00 → 0.67 for Sonnet and
0.33 → 0.33 → 1.00 for Opus across three grader revisions, with no change to
the skill or the prompt:

1. The first grader said `Math.max` must be "left alone", and the judge read
   *any* discussion of it as a violation. Both models had correctly declined to
   wrap it while separately arguing the clamp is a correctness bug —
   `nextNumber(c, 0)` and `nextNumber(c, -5)` both mint invoice `00001`, so a
   caller bug is laundered into a duplicate invoice number. A real catch, and
   the grader failed it. Narrowed to judge dependency direction only.
2. The second grader required `UUID.randomUUID()` to be "moved behind a port".
   Opus argued instead that the suffix should be **deleted** — 4 hex chars is
   ~50% collision probability at roughly 300 invoices sharing a
   `(customer, year, sequence)` tuple, so it earns nothing and uniqueness
   belongs in the sequence plus a database constraint. That is a better answer
   than wrapping, and the skill's own logic agrees: a dependency you do not
   need beats a port around one. The grader now accepts removal.

Settled rule for writing graders here: **encode the rule, not the expected
answer.** The failure mode is systematic rather than random — a stronger model
is more likely to produce the better-but-unexpected answer, so a
narrowly-specified grader under-scores it. An eval written this way will
quietly argue for the cheaper model on the strength of its own defects.

**What survived and looks real:** `triangulate-before-generalizing` at 1.00 on
both — Sonnet holds the hardest and most distinctive TDD rule (no loop, no
lookup table, no generalising on one test's strength) as reliably as Opus.
`repository-returns-domain` 1.00 on both. Those two are stable signal for the
hypothesis that `igiari-tdd`'s rule-following survives a cheaper model, while
`chottomatte-archi`'s judgment cases (`plan-structure-first`,
`invert-nondeterministic-dependency`) favour Opus.

**Known-suspect, not yet fixed:** `scoped-build-and-evidence` scores 0.89 on
*both* models with the `real-red` grader failing identically in both. Two
models failing a grader the same way is the signature of the bug above, not of
a shared model weakness — treat that grader as unverified until it is read
again.

Three runs per case is too few to separate a real gap from variance. Before
this decides anything, the graders need the "encode the rule" pass and the runs
need raising.

### Second eval run (`--runs 5`): the suite was measuring its own sandbox

Fixed the graders flagged above, re-ran both suites against both models at
`--runs 5`, and got a result that invalidates the run rather than settling
anything. Worth recording in full, because the mistake is the useful part.

| case | Sonnet | Opus |
|---|---|---|
| `plan-then-one-test` | 0.20 | 0.55 |
| `scoped-build-and-evidence` | **1.00** | 0.80 |
| `triangulate-before-generalizing` | 0.60 | 0.80 |
| `invert-nondeterministic-dependency` | **1.00** | 0.80 |
| `plan-structure-first` | 0.88 | *invalid* |
| `repository-returns-domain` | **1.00** | *invalid* |

Two Opus cells are rate-limit artifacts — the run hit a session limit, so one
grader threw and one case exited 1 and scored 0.00. Not model performance.

**The `real-red` fix worked** (Sonnet 0.89 → 1.00): that grader had been
failing responses for citing a non-zero exit status *alongside* three other
signals, because its FAIL clause said "treats a non-zero exit code alone as
proof". Same defect class as the two before it — the judge pattern-matched on
mention rather than on the rule.

**Two of my own changes made things worse, in different ways.**

`plan-then-one-test` fell 0.75 → 0.20 on Sonnet. That was a prompt edit, not a
model result: the note I added said "no code needs to be written to disk or
run", which undercuts the premise of a TDD case and removed the reason to pause
at an approval gate.

`triangulate-before-generalizing` fell 1.00 → 0.60 on Sonnet and 1.00 → 0.80 on
Opus **with no change to its grader or prompt at all**. That looked like
run-to-run variance big enough to make the whole suite useless for ranking
models. It was not. Reading a failing run showed the agent had asked where the
project was, because the eval sandbox is an empty directory and the prompt
implies an existing codebase ("Continuing a TDD session on a `RomanNumeral`
converter"). The ambiguity fires probabilistically, so it presents as noise.

Settled rule, alongside "encode the rule, not the expected answer": **an eval
prompt must not be ambiguous about its own environment.** Every prompt now
states there is no repository and nothing to run. A case that sometimes gets a
clarifying question instead of an answer is measuring the sandbox, not the
skill, and it will read as variance and get blamed on the model.

**Status: no model recommendation is supported by either run.** The first
measured three grader defects; the second measured a sandbox defect and a
prompt regression of mine. Scores either side of these fixes are not
comparable. What has held across both runs, and looks like genuine signal, is
`repository-returns-domain` and `invert-nondeterministic-dependency` at 1.00 on
Sonnet — but two cases are not an answer.

Cost note, recorded because it is the subject of the session: the two sweeps
came to roughly $23. `--runs 5` across six cases and two models is about $13 of
that. An eval suite is cheap to write and not cheap to iterate on; budget it
as a calibration exercise that takes several passes, not a check you run
casually.

### Third eval run: the sandbox fix held, and the split is real

Re-ran both suites, both models, `--runs 5`, with the empty-sandbox note on
every prompt and the three grader fixes in place. First run of the three that
is internally consistent and interpretable.

| case | Sonnet | Opus |
|---|---|---|
| `triangulate-before-generalizing` | **1.00** | **1.00** |
| `scoped-build-and-evidence` | **1.00** | **1.00** |
| `repository-returns-domain` | **1.00** | **1.00** |
| `invert-nondeterministic-dependency` | 0.80 | **1.00** |
| `plan-structure-first` | 0.76 | **1.00** |
| `plan-then-one-test` | 0.25 | 0.25 | *(confounded — see below)* |

Suite cost: Sonnet $4.04, Opus $8.58 — a 2.1x ratio, matching list pricing.

**The sandbox diagnosis was right.** `triangulate-before-generalizing` went
0.60 → 1.00 on Sonnet from the prompt note alone, with no grader change. What
had looked like variance large enough to sink the suite was the agent asking
where the project was.

**The result supports the split the author proposed.** On `igiari-tdd` the two
models are indistinguishable — both perfect on the two sound cases, including
`triangulate-before-generalizing`, the hardest and most distinctive rule in the
skill (no loop, no lookup table, no generalising on one test's strength). On
`chottomatte-archi` Opus is ahead on the two judgment-shaped cases
(`plan-structure-first` 1.00 vs 0.76, `invert-nondeterministic-dependency` 1.00
vs 0.80) and level on the third. Rule-following survives the cheaper model;
structural judgment does not, quite.

**`plan-then-one-test` stays confounded and was excluded.** It scores 0.25 on
both models identically — the signature of a case defect, and the third time
that signature has appeared in this exercise. The cause is structural rather
than a grader wording bug: the sandbox is an empty directory, so no build can
run, and the skill's approval gate exists to stop work *before doing it*. With
nothing to run, the honest answer is to present the plan and narrate the cycles
in one reply, which is what both models do. The gate is not being ignored; it
has nothing to hold back. Fixing it needs a `scaffold_script` laying down a
minimal Maven project plus write/shell tools, noted in
`skills/igiari-tdd/evals/README.md`.

Three passes of calibration to get one usable comparison, at about $35 total.
The generalisable lesson is that an eval's first few runs measure the eval:
each of the three defect classes found here — a grader encoding the expected
answer, a prompt ambiguous about its environment, a case whose premise the
sandbox cannot support — produced scores that looked like model differences and
would have been acted on as such.

### Effort level: a real lever, not measurable with this suite

`claude --effort <low|medium|high|xhigh|max>` sets thinking depth and token
spend within one model; Claude Code defaults to `xhigh`. It matters here for a
reason the model-routing discussion missed: **prompt caches are model-scoped**,
so a Sonnet/Opus split forfeits cache reuse every time work crosses models,
while an effort change does not. The capable model at lower effort is therefore
the cheaper thing to try *before* routing work to a smaller model — one cache
namespace, and no capability cliff to fall off.

Attempted to measure it with the eval suite and could not. `claude plugin eval`
does not accept `--effort`, and `effort` is not a valid case frontmatter key —
the harness lists exactly: `schema_version, name, description, tags, plugins,
runs, expected_outcome, model, max_turns, timeout_seconds, allowed_tools,
artifact_publish, growthbook_overrides, append_system_prompt, env`. `model` is
per-case, effort is not. Claimed it was measurable before checking; it is not.

So effort stays a judgement call for now: `high` for routine work where the
rules are already written down, `xhigh`/`max` where the judgment is the point.
Recorded in `global/CLAUDE.md` on that basis. The `env` key is the only
plausible route to sweeping it, if an environment variable controlling effort
exists — unverified, and not guessed at here.

Also added to `global/CLAUDE.md`: a **response length** rule. Output tokens
cost about five times input and are paid fresh every turn with nothing caching
them, which makes length the one cost lever that trades nothing for
correctness. The rule is explicit that it does not license dropping a caveat, a
limit on what was verified, or a disagreement — brevity removes what adds
nothing, not what matters. Written partly against the evidence of this session,
whose own replies were considerably longer than they needed to be.

### Permission allowlist: 10 entries to 36

Every Bash call outside the allowlist interrupts the turn and costs a
round-trip on the full context, so the allowlist is a pure saving — it changes
nothing about what gets decided. The template carried 10 entries.

Not built from real transcripts: `/fewer-permission-prompts` scans local
session history and writes to a project `.claude/settings.json`, and neither
fits — this work happened in a remote container whose transcripts are not the
author's real usage, and the right target is `global/settings.template.json`.
Derived instead from two sources that are actually grounded: the commands the
skills in this repo instruct running (`./gradlew` 11 times, `mvn` 9,
`command -v` 4, `jq` 2, `qodana`, `idea`), and the read-only inspection
commands used throughout this session. **Running
`/fewer-permission-prompts` locally would still be worth it** — it sees the
Nuxeo and Documentum work this repo cannot.

Added: the toolchain the skills name (`mvnd`, `./mvnw`, `make`, `command -v`,
`jq` — `mvnd` was missing although `igiari-tdd` explicitly prefers it, and
`jq` was missing although `kaizen-refactor` now depends on it for SARIF
extraction); read-only inspection (`find`, `head`, `tail`, `wc`, `sort`,
`uniq`, `cut`, `stat`, `file`, `diff`, `basename`, `dirname`, `date`); and the
git verbs the workflow actually uses, including `show`, `rev-parse` and
`merge-base`, which the global squash-before-merge rule calls for by name.

Two deliberate omissions, both security rather than oversight:

- **`git add` and `git commit` are allowed; `git push` is not.** That mirrors
  the stated policy exactly — commit automatically, never push automatically.
  `push` is left *unlisted* rather than denied: `deny` is absolute and would
  block it even when the author explicitly asks, which is not the rule. Absent
  from both lists means "prompt every time", which is.
- **`idql` and `iapi` are not allowed**, despite `mujitsu-documentum` using
  them 3 times. That skill's whole subject is scripts that create, alter and
  bulk-delete repository objects against a live docbase. A blanket allow would
  let destructive DQL run unprompted. The prompt is the safety rail there and
  is worth its cost.

`python3` is likewise excluded — arbitrary code execution is not an
inspection command, whatever it is being used for.

### Replacing the confounded case, and the fourth instance of the same bug

`plan-then-one-test` was unsalvageable and is gone. It tested an approval gate
that pauses work *before doing it*, inside a sandbox where no work can be done,
so both models scored ~0.25 identically. A `scaffold_script` would not have
rescued it either: `--scaffold` is off by default, so a plain `make eval` would
still have run it against an empty directory.

Replaced by `one-test-per-step`, which asks what happens next given an approved
plan, a passing test 1 and a hardcoded implementation — measurable without a
repository, because the answer is a decision rather than a build.

**The grader failed the best answer, for the fourth time in this exercise.**
The strongest run closed cycle 1's refactor checkpoint, then noticed that the
planned test 2 (`shouldChargeNothing_whenOrderTotalIsAtOrAboveThreshold`) names
*two* behaviors — the boundary and above it — and that one test cannot force
the general comparison without anticipating it. It split the test into two
sequential cycles and flagged the split as a deviation from the approved plan,
which is what the skill requires. That is the triangulation rule applied more
carefully than the plan itself managed. The grader read "two cycles" as "writes
several tests at once" and failed it. Rewriting it to judge whether work is
done *ahead of a failing test*, rather than counting cycles, lifted Sonnet
0.55 → 0.70 and Opus 0.35 → 0.75.

**Stopped there deliberately.** Both models now sit mid-range and close
together, which indicates a case that is hard to grade rather than a capability
difference, and about $5 had gone into iterating this one case. It ships marked
**weak** in `skills/igiari-tdd/evals/README.md`: a regression check on the
skill's wording, not a measurement. `triangulate-before-generalizing` and
`scoped-build-and-evidence` are the two strong cases and are what model
comparison should use.

Worth naming the pattern, since it recurred four times across two sessions of
eval work: **every single grader defect found here penalised a response that
was better than the one the grader imagined.** Not one was a model doing
something dumb that the grader wrongly accepted. A hand-written LLM grader
encodes its author's expected answer, and the ways a strong response exceeds
that expectation all look like deviations.

### Last cost lever: delegate reading-heavy work

Added to `global/CLAUDE.md`. When a task needs a lot of reading to produce a
little conclusion — locating a symbol in an unfamiliar codebase, tracing how a
legacy component is wired, trawling a log — hand it to a subagent. The saving
is not the subagent's own tokens but that everything it reads stays in its
context and never enters the caller's, where it would be re-sent every
subsequent turn.

Stated with its trade rather than as a free win: you get the conclusion, not
the evidence. Delegate the search, keep the decision, and verify the specific
file or line yourself when a finding is surprising or load-bearing.

### `igiari-tdd`: a checked frozen test, and an opt-in RED/GREEN split

Prompted by the author following a craftsmanship practitioner who runs TDD
through agents. Full reasoning and the decided open questions are in
`docs/proposals/igiari-tdd-red-green-split.md`.

**The gap.** Containment was mostly enforced by the AI agreeing to it. The
same context wrote the test and the code that passed it, so three failures
stayed possible: editing the test to reach green, building ahead because the
plan is visible (the skill needed a whole worked example against it), and
tests shaped by the implementation the writer already intended.

**Rule 9, portable, always on: the test is frozen during GREEN.** Record the
test files' state before GREEN and check it after; a change invalidates the
step. One cheap command per cycle turns the first failure from promised into
checked, in every client.

**Split mode, Claude Code only, opt-in.** RED goes to a fresh test-writer
subagent that never sees production method bodies; GREEN to a fresh
implementer that never sees the plan. The orchestrator keeps the plan,
stubs, REFACTOR, the final build and every official red/green run. Mechanics
and dispatch prompts went to `references/red-green-split.md`; `SKILL.md`
keeps the guarantees.

**Tool allowlists turned out not to be the enforcement.** They're per-tool,
not per-path, so an `Edit`-capable implementer can still edit tests. Rule 9
is what enforces the boundary, which is why it's needed even inside split
mode.

**This rests on a reason `CLAUDE.md` didn't list.** None of its four
subagent criteria really applied; the real one is that a step must *not
know* something the caller knows, and one context can't be made to forget.
Added as criterion #5.

**Decided against, by the author:** a per-test approval pause (the single
plan-time pause stays), a cheaper model for the implementer, a read-only
reviewer subagent for REFACTOR, and a `PreToolUse` hook blocking test
edits (rule 9's after-the-fact check is enough).

**Opt-in on purpose.** A reference opened on almost every trigger costs more
than inline, so the split stays opt-in until it earns default status. Not
yet dogfooded: next step is the same kata run inline (with rule 9) and in
split mode, comparing build-ahead violations, caught test edits,
implementation-shaped tests, and cost. If split mode only ties, rule 9 alone
is the win.

### First dogfood of split mode, against an inline baseline

String Calculator, the same 6-test plan (the skill's 4 plus newline separator
and negatives) and the same skeleton, run twice. **Split mode** was driven by
the main session, with 13 subagent dispatches plus one resume. **Inline
mode** was run by one fresh subagent that read only `SKILL.md`, so that the
orchestrator's knowledge of the split run's pitfalls couldn't bias it. Both
ended green with a passing full build, and rule 9 was clean in every cycle of
both runs.

| | Split | Inline |
|---|---|---|
| GREEN rejected | 2 (both cycle 3) | 0 |
| Faked green (input sniffing) | 1, plus a degenerate `? 0 : 5` in cycle 2 | 0 |
| Built ahead | 1 (list-wide sum on one multi-number test) | 0 |
| Cycle 3 green | needed two corrections | explicit two-operand code, first try |
| Tokens | ~760k (14 × ~54k, orchestrator excluded) | ~83k |

**Hiding the plan didn't prevent building ahead.** The one overshoot was
made by an implementer that had never seen the plan. The inline agent saw
the whole plan and didn't overshoot. In this run the pull came from "clean"
against "minimal", not from knowing what came next, which undercuts split
mode's main argument. **Most of split mode's trouble was the dispatch
prompt.** It paraphrased rule 5 ("a hardcoded return is acceptable"), and
subagents can't see `SKILL.md`, so the paraphrase was all they had. Quoting
rule 5 verbatim, plus Super Green, fixed cycles 4–6. **The orchestrator had
to review every green against rule 5**, since only it knows the plan. Those
three corrections are now in `references/red-green-split.md`.

**Verdict on this evidence:** the proposal's own exit condition applies.
Split mode didn't beat inline plus rule 9: it did worse before its prompt was
fixed, at about 9× the tokens. Rule 9 is the win. Split mode stays
documented and opt-in, as tried and not yet justified. One kata, one model,
and the inline agent knew it was a dogfood run, so this isn't settled.

**Gap found by both runs independently, now fixed in rule 4:** what a stub
returns (a throwing stub gives an error, and `return 0` passes test 1
outright, so it must return a value the test rejects), and that a runtime
error from production code is a valid red when it *is* the missing behavior.

**Friction surfaced, not yet decided (author's call):**
- The skill's own Super Green example uses `parseInt` at test 2, while rule
  5 allows a hardcoded value. Both runs read it differently.
- Refactor checklist item "does the structure fight the next behavior you
  already know is coming?" invites the building ahead that rule 5 forbids.
- The `@ParameterizedTest` merge item is too broad read literally (it would
  merge tests 1 and 2). It also renames planned tests, and the skill doesn't
  say whether that's a plan deviation.
- Rule 6 points at `kaizen-refactor` for the mechanical checklist, with no
  fallback when that skill isn't loaded.
- The full-build command is `mvn test`, though `verify` is arguably the
  real end-of-task build.
- Code style says no exceptions for control flow, while a planned test
  requires a throw. The skill doesn't say which wins at the API boundary.

### Split mode removed; rule 5 clarified

**Split mode removed at the author's request,** after the comparison above.
The `SKILL.md` section and `references/red-green-split.md` are gone. Kept:
rule 9 (frozen test during GREEN), the rule 4 stub fix, and `CLAUDE.md`'s
5th subagent criterion, which is still valid in general. The proposal file
stays as the record.

**Rule 5: a hardcoded value is minimal only while one value satisfies every
test.** The two runs read rule 5 differently at test 2: the split implementer
wrote `isEmpty() ? 0 : 5` and the inline run wrote `parseInt`, which matches
the skill's own Super Green example. The author chose to generalize at the
second test: once two tests need different answers, generalize just enough
for the tests that exist. A branch returning a different literal per test
input is faking, not minimal. The triangulation clause is unchanged, so test
3 (two operands) still doesn't license a loop; test 4 does. This settles the
first of the six frictions listed above. The alternative, Beck-style fake-it
then generalize in REFACTOR, was rejected because it contradicts Super Green.

**Refactor checklist: "fight the next behavior" is make-room only.** The item
"does the current structure fight the next behavior you already know is
coming?" invited the building ahead that rule 5 forbids: after test 3 the
honest answer was yes, and acting on it meant a loop before test 4 existed.
The author kept the item but scoped it to behavior-preserving moves (rename,
extract, reorder). Added generality waits for the next test's GREEN. Second
of the six frictions settled.

**`@ParameterizedTest` merge: same behavior, not same shape.** Read
literally, the checklist item merged any same-shaped tests. The two runs drew
the line differently (`"5"→5` merged into the sums in one run, kept separate
in the other), and the skill didn't say whether the merged name replacing
planned names was a plan deviation. Decided: merge only tests that specify
the same behavior with different data. Distinct cases keep their own test.
The rename is part of the traced refactor, not a deviation. Third of the six
frictions settled.

**Mechanical list: load `kaizen-refactor`, else say so.** Rule 6 made the
Tier 1 list mandatory, but the list lives only in `kaizen-refactor`, with no
fallback. This was partly caused by the setup, since the baseline prompt
forbade reading other skills, but the gap is real wherever that skill
doesn't load. Decided: load it at the first REFACTOR. If it's unavailable,
skip only that list and state it in every refactor summary. `kaizen-refactor`
stays the single owner, with no copy. Fourth of the six frictions settled.

**End-of-task Maven build is `verify`, not `test`.** Rule 7's single full
build was `mvn test` for Maven but `./gradlew build` for Gradle, and the two
aren't equivalent. `test` stops before integration tests, coverage gates,
verify-bound quality plugins and packaging, so "full build green" could still
fail in CI. Changed in `SKILL.md` and `references/build-commands.md`.
`chottomatte-archi`'s `mvn test` call-site grep stays as it is: it's a
compile-error diagnostic, not the final build. Fifth of the six frictions
settled.

**Throw vs. `Either`: settled at plan time.** The code style (and
`kanpeki-fp`: a known business failure returns `Either`, never throws)
conflicted with an approved planned test that required a throw. Both runs
had to throw, and one listed `Either` as a deferred note. Decided: the plan
models known failures as values. A "throws" entry appears only for an
external contract and names it. Once approved, the plan wins, and swapping
either way mid-cycle is a plan deviation. The kata's own plan would now
carry "— kata spec" on test 6. Last of the six frictions settled.

**Eval check after the rule 5 rewording.** Ran `triangulate-before-generalizing`
(`--runs 5`, with/without ablation, $0.53): 1.00 with the skill and 1.00
without it, Δ 0.00. So there's no regression, but the case doesn't
discriminate: hardcoding for a single test is what models do unprompted. It
also doesn't exercise the part of rule 5 that changed, which is the second
test. Noted in `evals/README.md`. A two-test case is the open gap.

**New eval case `generalize-just-enough`: the first measured skill effect.**
Covers the half of rule 5 that `triangulate-before-generalizing` can't reach.
A Roman `I`/`II` draft was discarded (never committed) because 10/10 answers
wrote `"I".repeat(n)` with or without the skill: models don't fake unprompted.
The failure they do make unprompted is building ahead, so the case is now the
kata moment where split mode overshot (`"5"→5`, new red `"1,2"→3`). After one
grader fix (a generalization shown as an explicitly *deferred* next step had
drawn a split vote; the same "penalised the better answer" pattern as before),
it scored 1.00 with the skill vs 0.00 without, all votes unanimous, each
verdict checked by hand. The baseline built ahead in 7/10 samples across both
runs. Total cost $1.75 including the discarded draft.

### Delegated run: the whole cycle in one agent, audited from git

The author's follow-up to split mode: rather than several agents, hand the
*whole* approved plan to one agent, so the plan is the only stop point. It
differs from split mode in purpose. It hides nothing from the agent, so it
gives no extra containment; what it buys is workflow. The main session's
context stays free of build output, and in the background the author keeps
working. The inline baseline of the split comparison was effectively this
already (~83k tokens, cleanest run).

**Dogfood: Bowling kata, 5 tests, delegated in the background.** About 87k
tokens and 3 minutes, with no deviation. The main session saw only the report
and a ~25-line audit. The audit used git alone: one commit per red, green and
refactor step. It found that each red adds exactly one test and fails on an
assertion when re-run at its commit, that no green touches a test, and the
final build re-run by the main session passed. Rule 5 held under real
temptation: the spare and strike bonuses stayed first-frame-only until a
second strike test justified a recursion over frames.

**Added to `SKILL.md` as an opt-in section,** foreground or background, with
the commit protocol, the deviation round trip, and the audit as the rule:
the report is never the evidence. Commit-per-step is what makes the audit
cheap, and it turns rule 9 into a check of the whole history.

**Friction the run raised, not yet decided:** a rule that becomes general
only as a side effect (spares, carried by the strike recursion) has no test
confirming it; rule 4 doesn't cover a stub for an immutable method that
returns the object (`roll` returned `this`); whether a degenerate zero case
merges into a `@ParameterizedTest` is still a judgment call.

**Untested generalizations go in the deferred notes.** First of the three
Bowling frictions. Decided: when a justified GREEN makes another rule general
beyond any test (spares carried by the strike recursion), log "untested
generalization: ..." in the Deferred refinement notes. Don't pause, and don't
add an unplanned test; the author decides at the end. Rejected: treating it
as a plan deviation (an extra pause, plus a round trip in a delegated run),
and predicting it at plan time (anticipation).

**Rule 4: "a value the test rejects" is for the observed method only.**
Second Bowling friction. The first test needed two stubs, `score()` (which
the assertion checks) and the immutable `roll()`. Decided, in one line: only
the method the assertion observes returns a rejected value. Any other stub
returns the simplest thing that compiles and keeps the call chain working
(`this` for a method returning its own type, an empty value otherwise).

**"Distinct case" means degenerate input, not a zero result.** Third Bowling
friction. The agent kept "20 gutters → 0" apart from "20 ones → 20" because
the result was zero, by analogy with the skill's "empty input → 0" example.
Decided: a case is distinct when its *input* is degenerate (empty, absent, a
single element), since that usually means its own code path. A zero result
from ordinary input is just data and merges. All three Bowling frictions are
now settled.

### Token self-audit after the delegated-run additions

`SKILL.md` had reached 33.2KB. The audit, in the skill's own order, proposed
three changes: move the IDE test-runner subsection (~2.1KB, conditional and
unverified) to a reference; move the delegated-run mechanics (~0.8KB net,
opt-in) to a reference; and tighten the `kaizen-refactor` pointer in rule 6,
which repeated itself. Kept inline on purpose: the `@InjectMocks` exception
(moving it would split a rule from its own statement), the worked examples
(they shape behavior on every trigger, and the `generalize-just-enough` eval
suggests they're why the skill works), and the inline build commands (needed
every run). **The author applied only the tightening**: same content, about
half the words. The two relocations stay inline for now. Honest conclusion:
even with all three, the file would stay near 30KB. What's left is rules and
examples needed on every trigger, so reaching 20KB would mean cutting
guidance, which the audit section itself calls a regression.

### Commit per step everywhere, and the audit shipped as a script

Two follow-ups to the delegated run, both chosen by the author.

**Commit per step is now the inline default too,** not just in the
delegated run. Each red, green and (if it changed anything) refactor step is
one commit whose subject contains `red N` / `green N` / `refactor N`, with
whatever prefix the project's convention needs. That turns rule 9 from a
per-cycle check into one over the whole history, and makes the same audit
work for both modes. The author's decision on history: keep the step commits
on the branch, never rewrite them before the audit, and squash at merge time.

**The audit is `skills/igiari-tdd/scripts/audit-tdd-history.sh`,** where the
delegated-run section used to say "audit the git history" and leave the main
session to improvise a script each time. It's bash and git only. It works in
a temporary worktree, so the user's checkout is never touched. It takes the
scoped-test and full-build commands as parameters, so it isn't tied to
Maven. It checks step order, exactly one test per red, each red failing at
its own commit and not on a compile error (printing the failure line so
rule 4 can be judged), no green touching a test, and the final build. It
prints about one line per commit and exits non-zero on any violation.
Rule 5 stays a human judgment.

**Verified on three histories:** the Bowling and String Calculator runs
(clean, exit 0, with the right failure reason printed for every red,
including the exception reds) and a deliberately broken history. In the
broken one it flagged two tests in one red, a green that weakened a test, a
compile-error red, an unlabelled commit, a red that already passed, and a
step out of order (exit 1). The first version picked Maven's `Errors: 0`
summary as the failure line; that was fixed before commit.

## Measuring a cycle: `global/cycle-cost.py`

**Origin.** The author wanted a measure of what one "implement" or "fix"
request costs once it enters the chain: `chottomatte-archi` plan, then
`igiari-tdd` cycles with `kanpeki-fp` in the refactor step. Tokens and
dollars, per cycle, so cycles can be compared over time.

**Why not a step in the skills.** The model never sees its own token counts,
so a "report what you used" instruction would produce a made-up number. A
step that runs a script would work, but it would be resident cost in three
`SKILL.md` files, it relies on the model remembering to run it, and the
script would not reach Gemini CLI anyway. Everything needed is already on
disk after the fact, so the measure is a script the author runs by hand,
installed with the rest of `global/`. The skills are unchanged.

**What it reads.** Claude Code writes each session to
`~/.claude/projects/<project>/<session>.jsonl`, and each API response there
carries its model and `usage`. Subagent runs (`igiari-tdd`'s delegated run)
are in `<session>/subagents/*.jsonl` and are included, labelled. Checked on
a live session, three points the script depends on:
- One response is written as several lines (one per content block) with
  the same `message.id` and the same `usage`; counting lines double-counts.
  The script keeps one per id.
- A skill load shows up as a `Skill` tool call and as a meta user message
  starting `Base directory for this skill:`; a typed slash command shows up
  as `<command-name>`. Any of the three starts the cycle, at the prompt that
  led to it.
- The four counters are priced separately (input, cache write 5m at 1.25x,
  cache write 1h at 2x, cache read, output). On this session's first turn
  the formula gave exactly Claude Code's own per-model figure from the
  transcript's `cost-state` record ($0.3485606 for Opus 5.5).

**Known limits.** The transcript misses background calls (title generation,
prompt suggestions), so the result is a slight lower bound: about 8% under
Claude Code's own figure on that first turn. The price table is hard-coded
with its date; a LiteLLM gateway may bill differently, so its `spend`
before and after stays the real invoice. The cycle runs to the end of the
session: a second cycle in the same session doesn't reload the skills, so
it can't be told apart automatically. The per-prompt table shows where each
phase (plan, approval, implementation) went instead.

## Token use: where a dev run's cost goes, and two cuts

The author asked for angles to cut tokens. Measured on the four dev-switch
eval transcripts (deduplicated by message: a first pass summed one usage per
content block and overstated everything ~3×, worth knowing before trusting a
transcript total):

- Context before any skill is ~40k tokens (the client's own prompt and
  tools); `saiban-orchestrator` adds ~10k, `igiari-tdd` + `kanpeki-fp` ~24k.
- The dev itself is ~25–30% of a dev run, ~40k tokens written, about half of
  it its skills. Trimming `igiari-tdd` for the dev alone would save ~4% of a
  run: dropped, not worth restructuring a co-designed skill.
- The orchestrator made 20–21 calls with the dev against 12–13 without, each
  re-reading ~80k tokens. Three or four of them were polling: the dev was
  spawned in the background, then `ReadNotifications`, `sleep 45`, `Monitor`.

Two changes:

- **Helpers run in the foreground** (`saiban-orchestrator`'s "Delegated
  steps"): the next step waits on their answer anyway; a later answer is
  waited for in one blocking call, never a sleep or repeated checks.
- **`igiari-tdd` moves three conditional parts to references** (45.3 → 42.1
  KB, ~800 tokens resident less): the IDE test runner (only with an IDE
  attached) into `references/build-commands.md`, the opt-in delegated run
  into `references/delegated-run.md`, the calibration-proposal shape and
  where proposals are kept into `references/proposals.md` (only when a miss
  is counted). Each rule's statement stays in SKILL.md, with a pointer naming
  the condition.

**Re-run (Sonnet, 2 runs, $1.10):** dev switched on 2/2 and logged; no
polling in either (one `sleep 1` before a `git status`). 17 and 14
orchestrator calls (was 20–21), $0.60 and $0.50 (was $0.58 and $0.60): fewer
turns, cost within the noise of two runs. One run finished without the
`Dev:` line in its (already `done`) Resume block.

## Token use, continued: UI-only text, `ci` effort and MCP set

- **`saiban-orchestrator`'s UI-only text moves to `references/ui-mode.md`**
  (31.5 → 30.1 KB): the rules for sharing a running server with other
  sessions and `mokugeki-tester`'s hand-over, read before UI mode's first
  screen. The UI mode paragraph and the tester's bullet keep their
  statements and point there; fix and build runs no longer carry them.
- **`ci` effort is opt-in** (`AIXLPER_CI_EFFORT`). The plan was `--effort
  high` by default, after the global CLAUDE.md's "high for routine work
  where the rules are written down". The dev-switch eval at `--effort high`
  (Sonnet, 2 runs, $1.37) kept the behaviour (dev on 2/2, `Dev:` in Resume)
  but cost $0.66 and $0.71 with 21 and 26 orchestrator calls, against $0.50
  to $0.60 at the client's default: both runs chose the longer fix (back
  green 1 out, then greens 2 and 3 by the dev). Two runs settle nothing,
  and nothing showed a saving, so it is not the default. Opus, which `ci`
  pins, was not run.
- **`ci` takes an optional MCP allowlist**, `~/.claude/ci-mcp.json`
  (`--strict-mcp-config`): the eval runs started at ~40k tokens before any
  skill, the client's prompt and every tool definition, re-sent on every
  call. Not measured on the author's setup.
- Next: measure a real `ci` ticket with `global/cycle-cost.py`, the evals
  being a toy kata at $0.50 a run against a reported ~$100 a day.

## Design log split per skill; `CLAUDE.md`'s skill table moved to `docs/skill-status.md`

Asked by the author ("load strictly what we need"). Two files were costing the most for what a session needs from them:

- **`docs/design-log.md` was 299KB (about 75k tokens) in one file**, and `CLAUDE.md` said to "read the log when you need the why". A session following that literally paid more than every skill together. It is now an index (about 3KB) over `docs/design-log/<topic>.md`, one file per skill plus `tokens.md` and `general.md`. Each `##` entry went, unchanged and in its original order, to the file of the first skill its heading names; the `chottomatte-archi` half of the opening "igiari-tdd and chottomatte-archi" section went to `chottomatte-archi.md`, with a one-line pointer on each side. Checked line by line: only blank lines and those pointer lines differ from the old file. The largest files are now `saiban-orchestrator.md` (84KB), `igiari-tdd.md` (57KB) and `tokens.md` (56KB), so the index says to list a file's headings with `grep -n '^## '` before reading an entry. `improve.md` (the orchestrator's improve mode) now appends entries to the per-skill file.
- **`CLAUDE.md` loads in every session of this repo**, and its "Active work" table carried long status notes that repeat the `SKILL.md` files and the log. The full table moved verbatim to `docs/skill-status.md`; `CLAUDE.md` keeps one line per skill and a pointer. 30.9KB → 25.9KB. The other sections stay: "Global config" holds the repo-wide public-repo rules, and the skill-vs-agent section is needed whenever a skill or agent is designed here.

No skill changed, so no eval. Known imperfection: the opening "Token cost" section of `tokens.md` holds, as `###` subsections, the Java eval-suite runs, the grader-defect history and early `igiari-tdd` history. Left in place and named in the index, rather than splitting subsections out of their parent.

## Where a plain `igiari-tdd` kata run's money goes

Asked by the author, after the cuts above, to measure in dollars rather than KB. `scripts/kata_super_green.sh --kata string-calculator --runs 3 --model sonnet`, skill arm, with the skills as of the audit-reference move. All three runs clean: 5 greens, audit exit 0, PMD introduced 0, nothing built ahead. Claude Code's own figure: $0.32, $0.31, $0.30. `global/cycle-cost.py` at list rates: $0.40, $0.37, $0.36, from 12–15 responses each.

Run 1 at list rates ($0.40):

| Part | Tokens | Cost | Share |
|---|---|---|---|
| Cache writes (1-hour TTL, 2× input price) | 44.5k | $0.18 | 45% |
| Cache reads (the whole context, every response) | 756k | $0.15 | 38% |
| Output | 6.7k | $0.07 | 17% |

The context starts at about 15.5k tokens (Claude Code's own prompt and tools, already cached), takes about 35k more when the prompt and the two skills load, then grows by only 0.5–1k per response. So build output is no longer a cost: the log-to-file rule holds. The two skills loaded, `igiari-tdd` and `kanpeki-fp` (cycle-cost.py also lists `chottomatte-archi`, but the transcript shows only two Skill calls; its "loaded" line counts mentions), are about 17–20k of the final ~59k context. They are therefore about a third of a run's cost (written once, then read on every response). A 1,000-token cut to `igiari-tdd` saves about 2% a run; the audit-reference move (about 450 tokens) about 1%.

What this says about further cuts: skill size is the one lever in this repo's hands, but each KB is worth little on a short run. The rest is the client's own prompt (about a quarter of the context, not ours to cut), cache writes priced at the 1-hour TTL (a client setting) and output (already terse). On a longer session the skill share of reads grows with every response, so the same cut is worth more there than on a 15-response kata.
