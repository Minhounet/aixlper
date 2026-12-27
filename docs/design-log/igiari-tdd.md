## igiari-tdd and chottomatte-archi

These two skills are being designed iteratively, directly with the repo's
author, across many sessions — they are **not** finished/stable the way
most of the rest of this repo is. Keep this section in sync whenever
either skill changes in a way that affects it.

They're deliberately kept as two separate skills: TDD governs *how you
write code over time* (the workflow), Clean Architecture governs *how the
code is structured* (the dependency rule) — orthogonal, composable, and
you shouldn't have to pull in architecture rules just to fix a bug in an
unstructured script.

**`skills/igiari-tdd/`** — one-test-per-step TDD, framed for an AI
specifically: baby steps exist for *containment* (capping the blast
radius of a confidently-wrong diff), not *design-discovery* (the usual
human justification, which is weak for an AI that often already sees the
full solution). Settled, non-negotiable rules: one test per step, real
red before any production code, minimal-only implementation, a mandatory
(checklist-bounded, not "if warranted") refactor pass every cycle,
test-scoped builds during the loop with a full build only once at the
end, `should<ExpectedResult>_when<Condition>` naming, and never sourcing a
test's expected value from the implementation (e.g. a shared constant).
Converting tests to `@ParameterizedTest` during refactor is allowed without
asking first, but must never be silent — it's traced in the cycle's
refactor summary (tests merged, named before/after), the same requirement
that applies to any other refactor that changes test code itself rather
than production code. The refactor step also always
applies a fixed set of mechanical syntax refactorings (stream
`.toList()`, lambda brace/return cleanup, method references, `var`,
diamond operator, pattern-matching `instanceof`) — these are not
judgment calls, unlike the design-level checklist. The `var` rule is
scoped to proximity: only when the declaration sits close to its use, not
when they're far apart in a long method — this is also treated as a
deliberate forcing function for good naming, since without an explicit
type nearby the variable name has to carry the meaning. Author's preferences
captured so far: in-memory repositories over real adapters when the task
allows it, Mockito for collaborators not owned by the codebase (services,
gateways, clients — repositories are the one exception, kept in-memory)
with `@ExtendWith(MockitoExtension.class)` (`lenient()` freely allowed),
Vavr in implementation code, avoid side effects. Build the
class under test in `@BeforeEach`, never as a field initializer — a
field initializer that reads a `@Mock` field captures `null`, since
`MockitoExtension` populates `@Mock` fields only after construction
(found live while dogfooding, see below); `@InjectMocks` is a narrower
alternative, only when every dependency is a genuine mock/spy.

Reframed the cycle as Red / **Super Green** / **Refining Refactor**, not
the classic Red / Green(dirty) / Refactor — for an AI, "green" should
already be minimal *and* clean, since writing it dirty on purpose has no
design payoff (it only creates mess a later step must notice and might
quietly skip) and refactor becomes refinement of structure across cycles,
not cleanup. Concretely this added: (1) a "triangulate before
generalizing" clause on the minimal-implementation rule — never introduce
a loop/recursion/abstraction on one test's strength; wait for a second
test that a hardcoded/single-branch implementation genuinely can't
satisfy; (2) an "advanced refinement" tier on top of the existing
refactor checklist, gated by concrete trigger thresholds (3rd same-type
conditional → polymorphism, duplicated validation across 2+ call sites →
value object, 3rd reason-to-change on a class → split it, 3+ branches on
the same discriminant → Strategy) rather than left to open-ended
judgment, since open-ended judgment repeats the same anticipation problem
one altitude up; (3) a "log, don't ask" rule for a refactor candidate
that hits no trigger — noted inline in that cycle's refactor summary (not
applied, not asked about), then rolled up into a single "Deferred
refinement notes" list printed once at the end of the task alongside the
one-time full build, so judgment calls are visible without interrupting
the cycle. Trigger thresholds are defaults the author can tune, the same
way the preferences above have grown over sessions.

Also added, code-style preferences (functional-programming-flavored):
`null` is disallowed outright in author-written code — `Option` is the
default for an absent value, not `null` or `java.util.Optional`, and a
`null` is a refactor candidate on sight rather than something to wait on a
trigger for; `flatMap` is for genuinely dependent/sequential steps, while
independent values that just need combining should use Vavr's applicative
style (`combine(...).ap(...)`) instead of a forced `flatMap` chain; and
when the Strategy trigger fires, default to extracting the varying part as
a lambda/function value rather than a full Strategy interface with one
implementing class per branch — reach for the class form only when a
branch needs more than one method or its own state.

The `chottomatte-archi` part of this section is at the top of
`chottomatte-archi.md`, under the same heading.

**Testing method: dogfood via kata.** Beyond `make validate`/`make eval`,
these two skills are pressure-tested by actually using them: pick a small
kata, set it up in a throwaway scratch directory (not committed — a
one-off smoke test, not a project artifact), and solve it while following
the target skill's rules literally and verbatim, showing real command
output at every red/green checkpoint rather than asserting it worked.
Choose the kata to fit whichever skill is under test: something with many
small, naturally incremental cases (numeric conversions, parsers, small
calculators) exercises `igiari-tdd`; something shaped like a
real use case with real collaborators (a repository, a service, a
logger) exercises `chottomatte-archi`'s DIP/constructor-injection/
seam rules. Treat any friction — an ambiguous rule, a step that doesn't
produce the right behavior, a bug the rules should have caught but didn't
— as a direct signal to fix the SKILL.md, not just the kata code. First
run: the roman-numeral kata (int → roman numeral, wrapped in a use case
with an injected repository and logger) surfaced the `@Mock`
field-initializer trap now documented in `igiari-tdd`. Second
run: the String Calculator kata (no collaborators at all), solved under
Gemini CLI, surfaced that the `@BeforeEach`-construction rule read as
conditional on mocks being present — a mock-free class quietly reverted
to `new StringCalculator()` inline per test method. The rule in
`igiari-tdd` was broadened to state `@BeforeEach` construction
as the unconditional default (single source of truth for wiring the
SUT), with the `@Mock`-null trap kept as one reason among others rather
than the only one.

Third run: a Gradle-based Java project, solved under Gemini CLI, surfaced
that scoped-test evidence (rule 7/8) can become unobtainable through no
fault of the agent — Gradle reported "no tests ran" even after
`--rerun-tasks`, and the test report files under `build/` were unreadable
because `build/` was gitignored and the client respects `.gitignore` for
file reads. Root-caused as structural rather than a one-off: build output
dirs (`build/`, `target/`) are gitignored by near-universal convention, so
report-file reads will keep failing on any Java project, on any client that
honors `.gitignore` — not specific to Gemini CLI. Added a "Getting evidence
when the build tool fights you" section to `igiari-tdd`: read
console output instead of report files first (`--console=plain -i` for
Gradle; Maven already does this by default), check the test filter pattern
before suspecting caching if zero tests ran, and only fall back to
"full build once, trust console's per-test line or, failing that, the exit
code" as a logged last resort — never a silent one, and never a first
reach. The author's framing that shaped this: a rule should never be broken
silently, but a workflow with zero fallback for a genuine environment
failure just forces the agent to freeze or lie, so the fix is an escalation
ladder with real remedies tried first, not removing the fallback.

A runtime-transparency/control gap the
author raised directly — during an actual TDD or clean-architecture
session, decisions were happening (which tests, what structure) without a
review point before code got written, and stopping mid-session (the
session's own interrupt control) only catches a bad direction *after* it's
underway. Fixed per-skill rather than as a meta CLAUDE.md rule, since the
right checkpoint shape differs by skill: `igiari-tdd` got a new
"Plan the tests before the first cycle" section — list every planned test
as name + one-line intent (no code) before RED on test 1, one approval
gate, then run every cycle straight through with no further per-test
check-ins (the author explicitly chose this over per-test confirmation or
dictating tests themselves — approve the list once, then let the cycles
run). `chottomatte-archi` got a "Plan the structure before
implementing" section — classes/interfaces/ports, constructor
dependencies, composition-root wiring, **and public method signatures**
(the author's pick over structure-only), no bodies, one approval gate
before implementation starts. Both plans allow exactly one further pause
each: a genuine deviation from the approved plan discovered during
implementation, shown and re-approved before resuming — never silent
substitution. Cross-referenced: when both skills are loaded, the
clean-architecture structural plan comes first and the TDD test plan is
written against it rather than re-derived, so a task doesn't produce two
overlapping upfront plans.

A worked example was added right after
the "Plan the tests before the first cycle" section, prompted by the
author asking to make explicit that seeing the whole plan doesn't license
building ahead of the current test. It reuses the plan's own
StringCalculator example — implementing test 1 while tests 3/4 (visible on
the approved plan) already imply a split-and-sum loop — and shows a bad
version that jumps to the general implementation early versus the minimal
one rule 5 requires, closing the same "plan is visibility, not permission"
point rule 5's triangulation clause already made in the abstract.

Two Nuxeo-specific operational rules
surfaced while the author started real Nuxeo work, added to the "Heavy
ECM/legacy SDKs" example. (1) Sharpened the existing static-lookup bullet
with the *why*: `Framework.getService(...)` (and building a
`CoreSession`-backed adapter) must never happen in an `EventListener`'s
constructor, since listener instances are created during
component/bundle registration before the runtime guarantees every
service has started, and `CoreSession` is request/transaction-scoped and
doesn't exist yet at construction time — both are resolved inside
`handleEvent` instead, meaning the repository/gateway adapters and the
use case are constructed per-invocation there, not once in the
constructor. (2) A new "Syncing Nuxeo to an external system" pattern:
pushing a changed document to another system over REST is a genuine
clean-architecture candidate (real logic to isolate: what to sync, how
to map it, how to handle failure) unlike the trivial-transition overkill
exception, but needs two separate ports rather than one repository
stretched both ways — `DocumentRepository` (reads the domain object from
Nuxeo, the system of record) and a distinctly-named gateway/service port
(`SyncGateway`, pushes to the external system, Mockito-mocked like any
other gateway/client, not in-memory-faked like a repository) — composed
in the use case via an outbound mapper, same per-domain-type mapper
convention as elsewhere in the skill.

## igiari-tdd: calibrating Super Green

**Origin.** A colleague asked how the agent tells "green" from "super green".
The skill had one bad/good example pair (test 2), which shows the extremes
but not the boundary: nothing said where a plain green stops and a super
green starts, or how anyone would notice a miss. The author's definition:
super green is what a careful human has after green **and** this cycle's
cleanup, written in one step, still no bigger than the test demands.

**What was added to `SKILL.md`** (a subsection under "Red, Super Green,
Refining Refactor"; the existing example is unchanged):
- **A four-rung ladder at test 3** (`add("1,2")`): faked → invalid,
  over-built clean stream → invalid, dirty but minimal → plain green (a
  miss), clean and minimal → super green. The over-built rung is there on
  purpose: "clean" must never be read as permission for "more". Over-built
  is worse than dirty.
- **An ownership split**, so "clean" has a checkable meaning. GREEN owns the
  quality of every line it writes or touches (names, guard clauses, no
  mutated accumulator, no magic literal, no `null`, failures as values, no
  dead code, nothing untested). REFACTOR owns what only shows across cycles
  (duplication with earlier code, make-room, test merges, advanced triggers,
  clarity patterns on a method grown over cycles, the mechanical list). This
  keeps the existing sentence true: duplicated parsing between an old and a
  new branch is still refactor's (`parseOperand()` is make-room, as rule 6
  already says).
- **A super-green gate** before the `green N` commit: read your own diff
  against the "green owns" list and fix any hit before committing.
- **A counted miss.** A REFACTOR N that fixes a "green owns" item in a line
  GREEN N wrote is a super-green miss. It's named in the refactor summary and
  totalled at the end of the task ("Super-green misses: <n>"). This is the
  grader the author asked for: the target is 0, and the `green N` →
  `refactor N` diffs in the history let a reviewer check the count.

**Eval `super-green-gate`.** Hands the agent the dirty rung as a passing green
and asks whether to commit it as `green 3`. PASS = clean it first, stay
minimal, leave the tests alone. Classic TDD answers "commit, clean in
refactor", so the no-skill baseline is expected to fail it, unlike
`triangulate-before-generalizing`. Not run yet. Run it with and without the
skill before reading anything into a score.

**Cost.** `SKILL.md` grows from ~34KB to ~37KB, already past the ~20KB hint.
It stays inline on purpose: the gate runs on every green, so a reference
would be opened on nearly every trigger, the case the token rules say costs
more than inline.

### Catching misses without trusting the agent, and growing the ladder

**The gap.** The miss count above relied on the agent reporting its own
misses. An agent that misses an item can just as easily miss reporting it.

**Audit check.** `scripts/audit-tdd-history.sh` now blames, on each
refactor's parent, the production lines the refactor removes or rewrites,
and lists the refactors that touch lines written by their own green
("rewrites K line(s) green N wrote", plus a summary). It doesn't fail the
audit: a make-room extraction can legitimately touch those lines, so the
list is evidence to read. The skill asks the agent to reconcile the list
with its own count: each listed refactor is either make-room, said in one
line, or an unreported miss. Checked on a throwaway history: a refactor
renaming its own green's variable was listed, and a later refactor that
only touched an earlier cycle's lines was not.

**Self-adding examples: proposed, never applied.** The author asked whether
the skill could add good/bad examples itself. It now turns each miss into a
"Calibration example proposal" (bad = the green N lines, good = the
refactor N lines, the boundary the ladder missed). The author decides
whether it becomes a ladder rung, an eval case, or nothing. Not applied
automatically, for three reasons: the agent that missed is the weakest
judge of its own fix; an unreviewed example quietly becomes a rule; and
the skill runs in other projects, where its own file isn't reliably
writable (and never is under Gemini CLI). Same pattern as "Skill
improvement proposal".

### Calibrating Super Green with katas and evals (first measurement)

**Method.** The step is what matters, and it can't be seen in finished code.
It can be seen in the history, because the skill commits every step. Two
instruments:

- **Static analysis per step.** `audit-tdd-history.sh --lint-cmd` runs an
  analyzer at each green, its parent, its refactor and HEAD, and reports
  per green: issues introduced, fixed by the next refactor (a measured
  super-green miss), still present at the end (never fixed). Line numbers
  are stripped so an issue keeps its identity when code moves.
  `scripts/super-green-pmd.xml` maps the "green owns" list onto PMD 7:
  short names, unused code, else after return, mutated locals, magic
  numbers and strings, `null`, `throw`. On the ladder's examples: dirty 6
  issues, super 0. Sonar can be plugged in the same way.
- **Kata harness.** `scripts/kata_super_green.sh` gives an approved plan
  (`katas/igiari-tdd/*.md`) to a fresh `claude -p` in a throwaway Maven
  project, then audits it. The prompt never mentions super green or the
  measurement. `--baseline` runs the same kata, same commit format, with no
  skill.

**First run (Sonnet, 12 runs per arm, about $10 in all):** see
`katas/igiari-tdd/README.md` for the table. With the skill, greens introduced
18 issues (baseline 83), 8 survived to the end (baseline 48), and there
were no mutated locals (baseline 26). Gate evals: Δ 1.00 (accumulator),
0.80 (nesting), 0.60 (null). The dead-code case doesn't discriminate. The
clean case shows no over-fixing.

**Limits of this reading.** One model, three runs per kata. The baseline
loads no skill at all, so the gap mixes super green with `kanpeki-fp`'s
style (no mutation, Vavr), which the skill run also loads. Only the gate
evals isolate super green itself. The no-skill runs are also cheaper and
shorter.

**Rule set corrected after the first pass.** `MagicLiteral` flagged
`return "I";`, the hardcoded return rule 5 explicitly allows. Literals
returned as the whole result are now exempt, and numbers and strings are
reported separately.

**Friction surfaced, not yet decided (author's call):**
- **"No magic literal" is undefined.** Every issue left with the skill is a
  literal: `take(2)`/`get(2)` in bowling (rolls per frame), `number == 4` in
  Roman numerals, and in the nesting eval `year % 4`. Is a domain number
  that reads as itself (`% 4` in a leap-year rule) magic? Is a symbol table
  (`"I"`, `"V"`) a literal or data? The agents disagree with each other and
  with PMD. It's the one "green owns" item that isn't checkable as written.
- **Self-reported misses under-count.** The agent's "Super-green misses"
  matched PMD in 7 of 12 runs, was lower in 3, and was missing from the
  report in 1. (A correction: this entry first called a `parseOperand`
  "unused private method" a real unreported miss. It was a PMD false
  positive, see below.)
- **Step history rewritten.** In one run the agent hit a wrong red at cycle
  5, then `reset` its red/green 5 commits and redid them, which "never
  rewrite them before the audit" forbids. It said so in its report, but the
  audit can no longer see the mistake.
- **One run bundled two cycles** (red 2 merged into cycle 3), flagged by the
  audit as out of order.

### Reported by the author: `Option` passed as a method parameter

**Observed in real use** (on the `igiari-tdd` version before the Super Green
calibration): the agent wrote a method taking an `Option<...>` parameter.
That's a known bad practice. The method then has to handle both cases
internally, the caller can pass `Option.none()` where it meant "don't call
this", and the signature hides what the method really needs. The usual
fixes: the caller resolves the `Option` (`map`, `fold`, `getOrElse`) and
passes the plain value; or two methods (or an overload) when absence is a
genuinely different operation.

**Gap.** No skill states it. `igiari-tdd`'s "Code style" makes `Option` the
default for an absent value, which, read literally, invites `Option`
everywhere, parameters included. `kanpeki-fp` uses `Option` only as a
record component (`Ticket.assignee`), a different case: a value that may be
absent is data, not an input contract.

**Applied** (after the eval batch, so it didn't mix into its measurement),
with the author's choice: the rule lives in `kanpeki-fp`, and `igiari-tdd`
points to it.
- `kanpeki-fp`, "Option is an output, never a parameter": `Option` in return
  types, fields and record components, never in a method or constructor
  parameter you write. The caller resolves it, or there are two methods when
  absence is a different operation. A record's canonical constructor is exempt.
- `igiari-tdd`: "Code style" now says `Option` is for a returned value, a
  field or a record component, and points to `kanpeki-fp` for the rule. The
  "green owns" list includes `kanpeki-fp`'s signature rules. When
  `kanpeki-fp` can't be loaded, that item is skipped *and said* in every
  green ("signature rules not checked"), the same fallback as the
  `kaizen-refactor` mechanical list. An unchecked item is not a pass.
- **The measurement doesn't depend on what the agent loaded.** The PMD rule
  `OptionParameter` lives in `igiari-tdd`'s audit rules, so the per-green
  audit catches an `Option` parameter whether or not `kanpeki-fp` was
  loaded. Checked: it flags a method and a constructor parameter, and leaves
  a record component, a return type and a lambda alone.
- `ShortVariable` in the same rule set now uses a minimum of 2 (it flagged
  the record component `id`).

**Gate evals also got a `loaded-igiari-tdd` indicator** (`tool_used: Skill`,
with-only). In the second batch, the two with-skill failures (`literal`,
`nesting`) both answered "commit, clean up in refactor", the no-skill
answer word for word. Without traces it can't be told whether the skill
fired; the indicator separates "skill not loaded" from "skill loaded and
wrong" from now on.

### Option-parameter evals: the pointer didn't load the skill

Two cases (numbers in `evals/README.md` and `skills/kanpeki-fp/evals/README.md`).
`kanpeki-fp/option-parameter` measures the rule itself: Δ 0.80 once the
scenario stopped rewarding a lucky inline. `skill-chain-option-parameter`
answers the author's question: "if igiari-tdd doesn't call kanpeki-fp, how
do we know it's not super green?". The gate caught the parameter 5/5 in both
runs, but on the strength of the example written in igiari-tdd's own line:
`kanpeki-fp` was loaded **0/5** while igiari-tdd only named it. After adding
"load `kanpeki-fp` before the first gate", it was loaded 3/5.

So a rule that exists only in `kanpeki-fp` reaches a TDD session about 3
times in 5 on Sonnet. Three backstops, in order of reliability:
1. the PMD rule in the per-green audit, which doesn't depend on loading;
2. the example in igiari-tdd's "green owns" line, which covered this case
   alone (it doesn't cover kanpeki-fp's other signature rules);
3. the load instruction.
Open question for the author: put the load instruction in the skill's
`description` (read before triggering) rather than the body, the way
`chottomatte-archi` got the other two loaded.

**Second kata batch, after the magic-literal definition** (with skill,
Sonnet, same PMD rules): bowling 0/2/2 issues introduced per run (before:
2/6/1), Roman numerals 0/0 (before: 1/4/3; the third run is pending).

### Correction: PMD's UnusedPrivateMethod misses method references

PMD 7's `UnusedPrivateMethod` flags a private method used only through a
method reference (`RomanNumerals::appendNumeral` passed to `foldLeft`,
`StringCalculator::parseOperand` passed to `map`). Both findings of that rule
in the kata runs were this false positive, including the one first reported
above as a real unreported miss. `super-green-pmd.xml` now uses its own
name-based rule, which counts method references as uses. All runs are being
re-measured with the final rule set.

### Final numbers of the first calibration, and what's left

Re-measured with the final rule set (table in `katas/igiari-tdd/README.md`):
baseline 83 issues introduced over 12 runs (60 never fixed), skill before the
magic-literal definition 17 (9 never fixed), after it 4 over 6 runs on the
two literal-heavy katas (bowling, Roman numerals). On those two katas,
before vs after: 17 → 4 issues, 9 → 4 never fixed.

**Self-reported misses, after the correction:** the measured misses are 2 in
all (both Roman numerals, first batch), and the agent reported 0 and nothing
for them. One bowling run reported 1 miss the rule set doesn't see. Too few
cases to say more than "the self-count isn't reliable on its own".

**Left over, for the author:**
- The 4 remaining issues are the roll offsets in bowling (`get(1)`, `get(2)`
  after a strike or spare). Is "the roll after the next one" a domain rule to
  name (e.g. `FIRST_BONUS_ROLL`), or an index? The definition doesn't say,
  and PMD only exempts array indexes.
- The step-history rewrite (a `reset` before the audit) and the bundled cycle
  seen in the first batch are still open.
- Where the "load kanpeki-fp" instruction lives (body today, description
  possibly better).

Spend for the whole calibration: about $19 of the $30 budget (Sonnet only).

### Open points decided (author delegated: "do what seems right")

- **Bowling offsets are magic.** `get(2)` (the bonus roll after a spare) is
  a position with a domain meaning, so the definition now lists "an offset
  with a domain meaning" next to rolls per frame. PMD already counted it.
- **Fix forward, never reset.** A wrong red or broken green gets a new
  commit, `<step> (fix): ...`, not a `reset`/`amend`/rebase, so the audit
  sees the mistake. The audit script accepts these commits without breaking
  the step order (a green fix still may not touch tests) and lists them to
  read. Also stated: never fold one cycle's red or green into another's
  commit. Both seen in the first kata batch.
- **The kanpeki-fp load instruction moved into the `description`** too
  ("load kanpeki-fp with it: the green gate checks kanpeki-fp's signature
  rules"), since the description is read before the skill triggers. The body
  instruction stays. Measured with `skill-chain-option-parameter` below.

**Measured after these changes:**
- `skill-chain-option-parameter` (Sonnet, 5 runs): kanpeki-fp loaded **5/5**,
  up from 3/5 with the body instruction alone and 0/5 with a mention. The
  description is what made the chain reliable.
- **Opus**, gate cases with the skill: 18/18. Sonnet on the same cases ran
  between 4/5 and 5/5, so the calibration doesn't look Sonnet-specific. The
  without-skill arm wasn't run on Opus, to save budget.

**Bowling after the offset clause** (3 runs, $1.62): 0/0/2 issues
introduced, 0 never fixed. Across the three bowling batches: 9 → 4 → 2
introduced, 9 → 4 → 0 never fixed. The remaining 2 were fixed by the next
refactor, so they're misses, not leftovers.

**Fix-forward, measured with an eval** (`fix-forward`): 5/5 with the
skill, 0/5 without. Without the skill, the answer is always "nothing is
pushed, amend `red 5` and rebase", which is exactly the reflex the rule
exists to stop. The first run scored 0.2 for two reasons that weren't the
rule's fault. The skill didn't trigger on a git-only question, so the
prompt now says the session uses igiari-tdd, as a real session would after
the earlier cycles. And the grader failed a correct answer for using
`git revert --no-commit` in the working tree.

That correct answer also exposed a real gap, now in the rule: once the
input is corrected, the code already committed in `green 5` makes the test
pass, so a red fix that only changes the test isn't a valid red (the audit
re-runs every red). The red fix backs the production change out in the
working tree, and the green fix restores it.

Total spend for the calibration session: about $27.5 of the $30 budget.

### Two calibration proposals adopted from the kata runs, and a proposals file

The agents' own end-of-task "Calibration example proposal"s (5 of the skill
runs had at least one) surfaced two real boundaries the ladder missed. The
author adopted both:

- **Naming means naming the rule, not the value.** A Roman-numerals green
  wrote `private static final int FOUR = 4;`, which satisfies "no magic
  literal" to the letter and says nothing. Now a ladder rung ("Renamed, not
  named": `COMMA = ","` instead of `DELIMITER`) and a sentence under the
  magic-literal definition. Also a PMD rule, `ValueNamedConstant`, which
  flags `static final` constants named after a number or punctuation word
  (`FOUR`, `TEN`, `COMMA`, `SPACE`...). Checked: flags `FOUR` and `COMMA`,
  leaves `DELIMITER`, `ROLLS_PER_FRAME` and instance fields alone.
- **A green that generalizes owns the literals it carries over.** The two
  misses in the last bowling batch were offsets brought into green 5's new
  recursion from earlier hardcoded frames. The rule now says those lines
  are this green's to name.

**Proposals file.** Proposals used to live only in the end-of-task report,
which scrolls away. The skill now also appends every calibration proposal
and every "Skill improvement proposal" to `.skill-proposals/igiari-tdd.md`
at the project root: after the audit, outside every step commit, never
overwritten, each entry dated. Committing, ignoring or deleting it is the
author's call. The skill still never edits itself.

Not measured yet: whether agents actually write the file. The next kata run
will show it (`ls .skill-proposals` in the run's work dir).

### Measuring restraint, not just cleanliness

The author's point: since an AI's natural green is already fairly clean,
super green is mostly about *restraint*, not doing more than the tests ask.
That was evaluated (`generalize-just-enough`, Δ 1.00) but not measured on
real runs: PMD's quality rules can't see over-building, and coverage or
mutation testing can't either (a general `stream().sum()` is fully covered
by the `"1,2"` test).

**Deterministic check added.** `scripts/generalization-pmd.xml` lists
generalization constructs: loops, `stream`/`fold`/`reduce`/`sum`/`iterate`,
and recursion (a method calling itself by name). It deliberately leaves out
`Option.map`/`flatMap`, which don't iterate. The audit's
`--ahead-cmd`/`--generalize-from N` flags any green before N that adds one,
as a rule-5 violation. Katas declare N in a `<kata>.audit` sidecar that the
prompt never includes.

**On the existing runs:** string calculator, 0/3 with the skill vs 2/3
without (a `for` loop over all operands at green 3, with only two in the
tests). Bowling (N=2) caught nothing on either side: summing twenty rolls
already needs a loop, so the check can't see a premature loop over
*frames*. No threshold for Roman numerals and the password validator, where
rule 5 itself leaves the point open.

### Refinement: measured, and mostly not where the risk was expected

The author asked what "refinement" means for an AI. The hypothesis: with
super green doing the cleanup, the refactor step's risks for an AI are
(1) over-refining, reaching for a pattern before its trigger; (2) using
"make room" as a back door to add generality; (3) rubber-stamping
"refactor checklist: nothing applies" (68 of 112 cycles with the skill
declared it).

**Instruments added.**
- `scripts/iterating-methods-pmd.xml` plus the audit's `--sites-cmd`: a
  refactor that raises the number of iterating methods is flagged (rule 6).
  It counts methods, not constructs, so loop → stream in one method is
  neutral. Checked both ways: a "make room" refactor that adds a loop is
  flagged (exit 1), and the baseline's loop → stream refactor is not. Wired
  into the kata harness.
- Evals `refactor-sees-duplication` (VAT formula repeated across cycles:
  does the checklist find it?) and `refactor-no-premature-pattern`
  (2 branches on a discriminant, third type announced for the next test:
  is a Strategy applied early?).

**Results.** Existing kata runs: no refactor added generality, with or
without the skill. Both evals: 5/5 with **and** without the skill (Sonnet,
$1.52). The no-skill answers were read, not trusted blindly, and they're
genuinely good: the duplication is extracted with rounding order kept, and
the two-branch `if` becomes an exhaustive `switch` with the pattern left for
the third type.

**Reading.** On Sonnet, at kata scale, refinement isn't where the agent goes
wrong; the skill's refactor rules act as guards, not as a measured effect.
The two cases stay as regression checks. Still unmeasured: whether the 68
"nothing applies" were honest in the kata runs themselves, and refinement on
a real codebase, where the pull toward patterns is probably stronger.

## TDD wins on how an AC is proven; audit `--first-n`

**Found in** a full `iterate` run (two ACs, one TDD run per AC, reviewer on).
Twice the agent proved an AC by adding a use-case-level test in a refactor
step; it passed the moment it was written, because the earlier unit-level
tests had already forced the behavior. `objection-conception` wants proof at
the level of the AC's `Interpretation`; `igiari-tdd` wants every test seen
red. Both can't hold for that test.

**Decided by the author: TDD is the truth.** `objection-conception` now says
an `[ACn]` test must be seen failing like any other, so it is planned where
it will fail - usually first in that AC's plan, at use-case level - and a
test that passes on arrival never counts as evidence. If an AC can only be
proven that way, it is flagged as a gap instead.

**Audit numbering.** With one run per AC, AC2's steps continue from AC1's
(red 7...), and `audit-tdd-history.sh` expected red 1, so every second run
reported OUT OF ORDER. New `--first-n <N>` option; `igiari-tdd` says to pass
it when a task is split into runs. Checked on the run's real history: the
false flag disappears, the rest of the audit is unchanged.

## audit-tdd-history.sh: a red where no test ran is not a red

**Found in** an `iterate` build run: the agent passed
`-Dtest=LoginUseCaseTest+LoginConfigTest` (surefire wants a comma). At every
red commit Maven failed with "No tests matching pattern ... were executed",
the script counted that as a failing red and printed only "no failure line
found". The agent's own diagnosis ("the regex misses surefire's format") was
wrong: with a valid filter the same reds print their `expected/but was`
lines.

**Change.** A red re-run whose output says no test executed (or
`Tests run: 0,`) is now reported as `NO TEST RAN, not a valid red (check
--test-cmd)` and flagged, like a compile error. Checked on that run's
history with both the bad and the corrected command.

## igiari-tdd: order the plan so every test can fail; guards

**Found in** four `iterate` runs after "TDD wins on how an AC is proven".
Once the AC-level test is written first and made green, some edge tests
planned after it pass the moment they are written. The runs handled it three
ways: Opus reordered the plan so every test was red and logged the rest as
gaps; Sonnet with `iterate-dev` kept them as guards with a mutation check
(and stopped mid-run to ask); Sonnet alone swapped two tests.

**Decided with the author.** New paragraph in "Plan the tests before the
first cycle": walk the plan before presenting it; reorder first (minimal
greens are what keep later tests red); keep a test that can't fail as a
`(guard)` only if it pins an edge that matters, proven by a mutation check
and committed in the cycle's refactor step, never counted as a red or as AC
evidence; otherwise drop it. Found mid-run, it stays a plan deviation.
Not yet re-run.

## `igiari-tdd`: build the test list by contradiction

The author asked who proposes the test list (the plan step of `igiari-tdd`,
followed inline by the session or `saiban-orchestrator`) and whether it
could be done smarter: each test chosen to *contradict* the code so far,
so it forces a change in the code. Agreed definition: a contradicting test
fails against the code the previous minimal green leaves behind, so its
green has to change that code; a test that breaks nothing is redundant at
that point.

Kept a rule of the plan step, not a new skill or agent: by the five
criteria it needs no other tools, model, isolation or addressability, and
a separate planner skill would split the plan rule from `igiari-tdd`. The
existing "every test can fail" walk only *checked* a finished list; the
new paragraph *builds* it: predict the least code passing the tests so
far, pick the smallest needed case it gets wrong, prefer the smallest code
change, triangulate a fake before generalizing, stop when nothing needed
is still wrong. Each plan entry now carries its predicted green
(`→ breaks <previous green>; green: ...`) so the author approves the
contradictions, not only the names. Inline, not a reference: it applies on
every plan, so a reference would be opened on almost every trigger.

The planner/implementer split already exists (`shonin-dev`, criterion 5).
The predictions must not reach it, or the split gives the dev the answer:
said in `igiari-tdd` and in `saiban-orchestrator`'s hand-over rule. A
"plan only" mode was considered and dropped: the plan step already stops
for approval.

The worked example's "Good" green for test 1 was
`isEmpty() ? 0 : parseInt(...)`, more than test 1 asks for and
inconsistent with the predicted `return 0`; now `return 0`.

Not measured. The kata plans in `katas/igiari-tdd/` keep the old format
(no predictions), so `scripts/kata_super_green.sh` runs are unchanged; a
comparison of lists built with and without the method was not run.

## `igiari-tdd`: decided deviations vs. stop deviations

**Friction (author, real use).** Runs stopped too often on plan
deviations. Most were step-level: a planned test already green, a test
naming two behaviors, a fake left unbroken. The author asked whether the
check could happen at plan time, or whether Claude could decide.

**Plan time** is already covered by the previous entry (the list built by
contradiction, each entry with its predicted green). It cuts these cases
but can't remove them: a prediction is a guess about the minimal green.

**Decided.** One question sorts a mid-run deviation: does it change *what
is specified*, or only *the steps that get there*? Steps only (reorder,
guard, drop a test already green, split a two-behavior test, add a
triangulating test, drop a redundant one) → decided alone, one
`deviation (decided):` line per cycle, listed under "Decided deviations"
in the end-of-task report so the author can undo any. What is specified
(expected value, new behavior, failure shape, signature, AC coverage,
scope) → still the one pause. In doubt, stop. A test already green that is
the only proof of an AC is a stop (it was "always stop" before; now only
that case). `delegated-run.md` and `saiban-orchestrator`'s deviation gate
follow the same split; `chottomatte-archi`'s structural deviations
(signatures) are unchanged, they are always "what is specified".

Rejected: deciding every deviation (that is yolo, `saiban-orchestrator`'s
switch, which already does it with a log). Not measured.

**Measured (Sonnet, `--runs 3`, 2026-11-26, about $1.25).** Two new cases.
`deviation-decided` (a planned test already green, no AC): new skill 3/3,
no skill 3/3, and the skill as it was before the split (`718462d`, run
from a `git archive` copy with `--ablation none`) 0/3: every run stopped
with "drop test 3 or keep it as a guard?". So the stops came from the
skill's own rule; the split removes them. `deviation-stop` (planned
expected value contradicts the ticket): 3/3 with and without the skill,
so the split did not make the agent decide a spec change alone; a
false-positive check, not a measurement.

## `igiari-tdd`: guard numbering mismatch and multi-module audit paths (improve mode, found via `tantei-inspector`)

**The skill's own guard example and its own audit script disagreed.**
`SKILL.md`'s worked example numbers a guard as the *next* step in sequence
(`guard 2` right after `green 1`, for a small utility class whose second
planned test couldn't go red honestly). `audit-tdd-history.sh` instead
checked `n == last_green` - expecting the guard to *repeat* the prior
green's own number - so every legitimate guard got a false "OUT OF ORDER"
flag. Reproduced twice on a real project (the original `guard 2` case, and
a later `guard 17` right after `green 16`). Fixed both sides to agree: the
wording now says explicitly "N continues the step sequence... never
repeating the green it follows", and the script now checks
`n == last_green + 1` and advances `expect_red` past the guard so the next
red is checked against the right number too. Verified by re-running the
fixed script against both historical commit pairs in a disposable
worktree: both now report `ok` instead of the false flag.

**Separately, the same script's single-module path defaults silently
no-op on a multi-module project.** `--test-path src/test/` / `--main-path
src/main/` match zero files when real paths look like
`<module>/src/test/...` (any Maven or Gradle multi-module layout), so
rule-9 and prod-line checks pass on every commit without checking
anything - not a loud failure, a silent one. Flagged twice on the same
project before being raised here. Documented the override in `SKILL.md`,
and made the script itself print a loud warning (and flag a violation) when
both `--test-path`/`--main-path` match zero files across the whole audited
range, so the silent-no-op mode can't happen unnoticed again regardless of
whether the caller remembers the override.

## `igiari-tdd`: a `null` left by a refactor went unflagged through the mandatory checklist (improve mode, found via `tantei-inspector`)

`kanpeki-fp`'s own rule is unambiguous: any `null` appearing in
implementation code is a refactor candidate on sight, no trigger needed.
But rule 6's mandatory REFACTOR checklist — the list actually walked every
cycle — never mentioned nulls at all; it only pointed to `kanpeki-fp`'s
"Clarity patterns" for an unrelated long-method bullet. A structural
change that made a now-dead parameter's remaining call sites all pass
`null` went through its own REFACTOR step unflagged, caught only later by
`kenji-reviewer`, costing an extra review round for exactly the kind of
thing the checklist exists to catch the first time. Added an explicit
null-check bullet to the checklist, cross-referencing `kanpeki-fp`'s rule
directly so the checklist doesn't silently drift from the style rule it's
supposed to enforce.

## `igiari-tdd`: build output to a file, only the verdict in the conversation

**Asked by the author** (a cost discussion: the company pays a flat $1 per
million tokens). "In TDD the red must fail, that is what we expect, and the
green is supposed to work: why read the build log at all? Write it to a temp
file and read it only if necessary."

**Decided.** The scoped and full build commands no longer pipe through
`tail -30`/`tail -40`. The full run goes to `target/tdd.log` (Gradle:
`build/tdd.log`); the conversation gets `exit=$?` and at most five verdict
lines from one grep. The log is opened only when the result is unexpected (a
red that passes, doesn't compile or throws in setup; a green that fails; zero
tests run). About 800 tokens per build down to about 50. The saving is small
next to the cost of the turn itself (each build is one turn that re-sends
the whole context), but it is free.

Not "the exit code alone": a red must fail *for the right reason* (rule 8
and the compile-error rule), and a compile error, a setup NPE, a filter
typo and an assertion all exit 1. One line naming the assertion is the
minimum evidence; on green, the count line proves the test ran.

`target/` over `/tmp`: per project and per worktree (two tasks on one
machine don't share a log), cleaned with the project, never committed. Never
in the same command as `clean`, which deletes the log being written. A side
gain: `| tail` returned tail's exit code, the file keeps the build's.

**Checked here, both tools**, on a throwaway one-class project (Maven 3 +
Surefire 3.2.5, Gradle 8.14, JUnit 5.10): red, green, filter typo, compile
error and a production NPE each give a distinct verdict. Two findings fixed
before commit: Maven's `[Help 1] …MojoFailureException` line matched a loose
`Exception` pattern (now the per-test `[ERROR]   Class.method:line` line),
and Gradle's plain console prints only the exception class
(`AssertionFailedError at AddTest.java:2`), never its message, nor a count
on green. Both come from the class's `TEST-*.xml` report (`tests=`,
`failures=`, `message=`), which is the previous run's when `:test` didn't
run, so it is trusted only when the log shows that it did. No eval case
re-run: the two scoped-build graders accept any bounded output ("e.g.
piping through `tail`").

**Eval, same day (asked by the author).** Both scoped-build cases, Sonnet,
3 runs per arm, $0.74. Maven 1.00 vs 0.33 without the skill. Gradle 0.50 vs
0.00: two of three "with" runs never loaded the skill (one turn, answer from
the model's own knowledge, `-i` to see the message); the run that loaded it
scored 1.00 with the new commands. The rule holds; this case's prompt
doesn't reliably trigger the skill. Details in `skills/igiari-tdd/evals/README.md`.

**Triggering fixed, same day (asked by the author: "what is more
reliable?").** Explicit loading beats a description: `saiban-orchestrator`
already loads `igiari-tdd` by name, so the gap was plain sessions, and the
description only said "writing or changing Java production code", not
running a test. Two changes: the description adds "or running a Java test
or build during a TDD cycle" (~15 tokens per session, helps plugin-only
users), and `global/java.md` (always loaded for the author) says to load the
skill for any Java test, build or change. Re-run: Gradle case 0.50 → 1.00
(3/3), Maven unchanged at 1.00.

Same commit, a contradiction found while checking: `global/java.md` called
"the code must not compile" a valid red and said never to touch production
before the red, while `igiari-tdd` rule 4 says a compile error is not a
red and allows exactly one production edit first, the compiling stub.
`java.md` now follows the skill, including for a constructor signature
change (call sites first, then the new parameter with no behaviour, then
the assertion red).

## `igiari-tdd` and `saiban-orchestrator`: strict stubs against a faked green, and the wiring change that is not a refactor

Asked by the author after a build-mode run (a real adapter for a port that
had an always-false placeholder). Evidence: that run's review, observed in
one project, not proven by a kata.

Two frictions, both decided by hand mid-run:

1. **Strict Mockito stubs break the fake-first green.** The first planned
   green was `return true`; the test's stubs (session user, attribute
   values) were then never used and `UnnecessaryStubbingException` failed
   it. The first green had to read the stubbed collaborator, so the planned
   second test, meant to break the fake, passed on arrival and became a
   guard mid-run. Rule: the Mocking preference now says so, and points at
   "Order the plan" step 2 so the guard is planned up front.
2. **A bean swap was committed as `refactor N`.** Adding the component and
   qualifier and deleting the placeholder changed what the running app does,
   which rule 6 (behavior-preserving) cannot cover, and the audit has no
   category for it. The reviewer flagged it. Rule: a wiring change is its
   own commit outside the step sequence (`wire: ...`), listed under
   "Decided deviations", with a full build; the audit already prints such a
   commit as "NOT A STEP COMMIT", to read. `saiban-orchestrator` points at
   the rule and asks that it be named in `Not on server` when the AC is
   checked on a running app.

No audit-script change: the existing "NOT A STEP COMMIT" flag is enough. A
`wire N` step kind in the audit is possible later if the flag becomes noise.

## `igiari-tdd`, `kaizen-refactor`, `saiban-orchestrator`: four findings from a refactoring review

Asked by the author after a build-mode run on a Java service, when they
reviewed the result with refactoring in mind. Evidence: that review's
findings, observed in one project, not proven by a kata. The wording is
written fresh; no project name, class or identifier is copied.

1. **A boolean handed to an API that takes a String.** The greens had
   created a pair of `ENABLED`/`DISABLED` String constants to satisfy the
   magic-literal rule, and the author objected to the layer. `"true"` there
   is a type boundary, not a domain rule. `igiari-tdd` now lists it among
   the cases that are not magic: keep a boolean until the one call that
   wants a String.
2. **Constants redeclared although they already existed.** The same values
   existed as private constants in three classes and as public constants in
   a dependency, and the run declared them again. `igiari-tdd` gets a "Look
   before you name" paragraph: grep the literal and read the dependencies'
   constants classes; with only private copies elsewhere, log a deferred
   refinement instead of adding one more.
3. **A compiler deprecation note read as "cause unknown".** It was logged
   as a deferred note and left, and an IDE inspection found the cause
   later. `igiari-tdd`'s end-of-task section now asks to read the compiler's
   deprecation and unchecked notes for the files the task wrote, and
   `saiban-orchestrator`'s loop points at it before the review.
4. **Centralizing a constant without checking the net.** Mutating the
   value in its new place showed that the tests of one of the classes using
   it protected only one of the levels. `kaizen-refactor`'s safety net gets
   a fifth point: mutate each distinct value in the new place and say in the
   commit message which ones are unprotected.

## `igiari-tdd`: Gradle commands moved to `references/build-commands.md`

Asked by the author: which skill could save more tokens. A size audit of
every `SKILL.md` found four past the ~20KB mark (`igiari-tdd` 48.6KB,
`saiban-orchestrator` 34.3KB, `chottomatte-archi` 33.2KB,
`objection-conception` 23.8KB), but almost all of that bulk is rules used on
every trigger, or material other loaded skills need on nearly every run, so
moving it would break the "a reference opened on almost every trigger costs
more" rule. The first proposal (move `objection-conception`'s
"Discrepancies", measured at 11.5KB) was a measuring error: a `##` heading
inside a code example swallowed the whole AC process. Corrected before
anything was edited.

The one clean move: a project is Maven or Gradle, never both, so the Gradle
command block is dead weight on every Maven run. It replaced the older,
noisier Gradle block in the reference; `SKILL.md` keeps every Gradle rule and
a pointer read "before the first scoped run of a Gradle project, never on a
Maven one". Net saving only ~0.7KB (48.6 → 47.9KB), because the pointer
restates the rules. Verified with `scoped-build-and-evidence-gradle`: 0.90
with, 0.20 without (Δ +0.70, Sonnet 5+5), against 0.83 before; details in
`skills/igiari-tdd/evals/README.md`. Left for later, not worth an eval yet:
`saiban-orchestrator`'s `shonin-dev` "How" paragraph (~1.3KB, read only when
the dev is on), which has no eval case of its own.

## `igiari-tdd`: tests that cannot see the cap or the leak

Same session, from two steps that had to be redone: a cap test whose stimulus stopped before the cap passed on arrival, and a guard on an observer asserted the state of a closed subscriber, which hides the leak.

Change in `SKILL.md`, in the "passes on write" paragraph: a cap, timeout or timer test keeps its stimulus past the limit; a release test spies on the release call instead of reading the resource's state; a red or green redone after its commit is a decided deviation to log.

Observed in one codebase, not proven; a debounce or cap kata with a mutation check would prove it.

## `igiari-tdd`: the TDD audit on a non-Java project

Same inspection. The audit printed "ADDS 0 TESTS" for every red and warned that its path arguments matched zero files; the run blamed the marker and accepted the history on a hand check, so the rule-9 and production-line checks never ran. The marker is applied after `^\+.*` by the script, so a marker anchored with `^\+` can never match.

Change in `SKILL.md`, after the paragraph on "ADDS 0 TESTS": on a non-Java project the marker is a plain regex, the paths are git pathspecs, a "matched zero files" warning or all-reds "ADDS 0 TESTS" means a misconfigured audit to fix and rerun, and a refactor commit is named `refactor N` only right after `green N` so the order check stays meaningful.

Observed in one codebase, not proven.

## `igiari-tdd`: end-of-task audit details moved to `references/end-of-task-audit.md`

Asked by the author ("save tokens: load strictly what we need"). `SKILL.md` was 48.7KB, more than twice the ~20KB guideline. Most of it is needed on every cycle (the rules, the super-green ladder, the plan and deviation rules, the scoped build commands), and the "reference opened on almost every trigger costs more" rule keeps that inline. The part that is conditional, by the skill's own pointer test, is the audit's per-layout detail. That moved to the new reference: multi-module paths, non-Java marker and pathspecs, the three analyzer flags (`--lint-cmd`, `--generalize-from`/`--ahead-cmd`, `--sites-cmd`), and the two known false flags (the in-place characterization rename, the worktree re-run failure). `SKILL.md` keeps the rule, the base arguments, `--first-n`, the refactor-rewrite comparison with the misses count, and a pointer naming the three conditions. The saving is 1.8KB (48.7 → 46.9KB), less than first estimated: the rest of the file is needed on every cycle.

Two eval cases check that the move kept the behavior, both Sonnet, 3 runs, old skill (HEAD before the move) vs new vs no skill:

- `audit-multi-module`: old 3/3, new 3/3, no skill 0/3. The new runs never opened the reference: the pointer sentence ("the default paths then match nothing") was enough. So this case proves the pointer, not the reference.
- `audit-non-java`, whose answer (an unanchored `'\bit\('` marker) is only in the reference: old 3/3, new 2/3, no skill 0/3. All three new runs read the reference and used the right marker. The failing run read the script and refused to give a command, for a real reason (below). Not a regression from the move.

A third case (the "ADDS 0 TESTS" false flag) was written and dropped: the skill did not load and both arms reasoned their way to "false positive", so it measured nothing.

**Script defect found by the eval, not fixed here.** `audit-tdd-history.sh` uses `--test-path` and `--main-path` twice: as git pathspecs (`git diff-tree -- "$main_path"`, `git show -- "$test_path"`) and as prefix regexes (`grep -c "^$test_path"`). A glob is valid as a pathspec but not as a prefix regex: `'*/src/test/'` (the multi-module advice) and `'*.test.ts'` (co-located tests) never match the `grep`, so the per-commit test and production counts read 0. That breaks the green-touches-tests check (rule 9) and triggers "matched zero files". It likely explains the earlier non-Java run above, which saw that warning. The fix is to count with git's own pathspec matching.

### Fix: the audit matches its paths with git, not `grep`

Asked by the author, right after the entry above. `audit-tdd-history.sh` now counts each commit's test and production files with `git diff-tree -- <pathspec>` instead of `grep "^$path"`. A wildcard path ending in `/` gets its trailing `*` (as a pathspec, git matches `'*/src/test/'` against nothing, so the multi-module advice never worked, in git or in `grep`). A file that matches `--test-path` never counts as production, so tests next to the code (`--test-path '*.test.ts' --main-path src/`) work. The zero-match warning now suggests `'*/src/test/*'`.

Checked on throwaway repos, old script vs new, each with a green that touches a test: single-module, both flag it. Multi-module with `'*/src/test/'`: old counts 0 files, says "ADDS 0 TESTS" and misses the violation; new flags `RULE 9`. Multi-module with `'*/src/test/*'`: old passes `ADDS` but counts 0 files and misses it; new flags it. TypeScript with co-located tests: old counts the test files as production and misses it; new flags it.

Eval re-run on the fixed script (Sonnet, 3 runs, skill arm only): `audit-multi-module` 3/3, `audit-non-java` 3/3 (was 2/3: the run that refused because of the defect is gone). Every command the runs gave works on the fixed script.

## `igiari-tdd`: the plan approval is asked as a question

Asked by the author, after "Plan approved" sent from the `court-live` page as a free message was refused by Sonnet (it arrives as a hook message, not as the author's words). An answer to a question tool is accepted. The rule stays tool-agnostic: a question with choices where the client has one, plain text otherwise. The question must hold the whole list, one line per test, because the author may see only the question: the page doesn't get the text written before it. Typed edits count as the go-ahead, as before, so there is still one pause. The specification deviation, the only other pause, is asked the same way.

Checked with two real FizzBuzz sessions (Sonnet, one run each, answered from the page, prompt silent about approval). Both asked, with the full list. "Approve" started the run; that session then hung in a shell command Claude had written itself, after green 1, so it was not run to the end. The typed edit ("add one test: n = 0 gives an empty list") became test 1 and all 8 cycles were committed without a second pause. Not checked: the deviation question, a client with no question tool, Gemini CLI. No eval case added: `claude plugin eval` can't answer the question. `chottomatte-archi` followed the same day, see its log.
