# Design log

Session-by-session history for the repo's actively-evolving skills: every
rule addition, correction, and worked example, with the reasoning behind
it, in the order it happened. `CLAUDE.md` keeps a condensed, current
settled-state summary for each of these skills (so a fresh session isn't
paying to load all of this every time); this file is where the *why*
behind a given rule lives, and where the running history keeps growing so
sessions don't re-litigate settled decisions. Each `SKILL.md` remains the
source of truth for the exact current rules — this file explains how they
got there.

Don't remove or "clean up" entries without the author asking, same as the
rule that applied to this content when it lived in `CLAUDE.md`.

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

**`skills/chottomatte-archi/`** — dependency inversion via
interfaces is the one rule everything else follows from. Constructor
injection always (setter injection is a narrow, seam-scoped exception for
legacy framework wiring that genuinely blocks the constructor path, not a
general option). From scratch, the use case is the entry point, taking
its repository/service/logger interfaces via the constructor; on legacy
code where the entry point isn't owned, dependency inversion still
applies at whatever seam *is* owned rather than being skipped wholesale.
Spring guidance: no framework annotations in core classes by
default, wiring via `@Configuration`/`@Bean` at the composition root
(with a "reality check" that an already-annotated legacy project gets the
same seam treatment, not a forced rewrite); the logger is bound to its
declaring class via a prototype-scoped `InjectionPoint` bean rather than
one shared logger. One open assumption not yet explicitly confirmed by
the author: the `Logger` interface is taken to mean SLF4J's
`Logger`/`LoggerFactory` (log4j2 as the binding), not a hand-rolled
interface. Needing to mock a static method is treated as
a design smell, not a testing inconvenience — it means the code reached
for a static dependency directly instead of an interface, same violation
as the constructor-injection rule, just spotted from the test side. Fix is
to wrap it behind an owned interface and inject an adapter, mirrored as a
mocking-preference note in `igiari-tdd`. Exception: a static you
don't own (JDK, a third-party library) where wrapping is out of scope —
mocking it is an accepted last resort there. Sharpened further: the actual
line isn't "static," it's determinism — a pure static (`Math.max`,
`Collections.emptyList`) is fine to call directly, but a non-deterministic
one (`Instant.now()`, `UUID.randomUUID()`, `Math.random()`) always needs
wrapping behind an owned interface (`Clock`, `IdGenerator`), since a test
can never pin an expected value on a call that isn't repeatable.

Repositories return the domain object
itself (`Option<Entity>`/`Entity`/`List<Entity>`), never a primitive or
partial projection, since the use case almost always needs the whole
object to build its response. The use case's output is its own `Response`
object, built via an explicit mapping step, never the domain entity
returned directly. Input naming is CQRS-flavored but naming-only (no
separate read/write models implied): `Command` for a mutating use case
(thin response — id/ack, not data back), `Query` for a read-only one
(response is the data), `Request` as the generic fallback. Mappers are
scoped one-per-domain-type (not one-per-use-case/response) and reused
across both directions — outbound (domain object → `Response`, the normal
case) and inbound (`Command`/`Request` → domain object, only when the use
case must hydrate one before calling a repository/service); a `Response`
assembled from multiple repositories composes each entity's own mapper
output rather than one combined multi-arg mapper. Added a "Relationship to
DDD" framing: Clean Architecture governs dependency direction, DDD's
tactical patterns (Entities/Value Objects/Aggregates with real invariants)
govern what lives inside the domain layer that direction protects — the
two are orthogonal and composable, same as this skill's relationship to
`igiari-tdd`, and the outbound mapper doubles as the DDD rule of
never letting an aggregate leak past its boundary. Added a "Heavy ECM/
legacy SDKs (Nuxeo, Documentum, etc.)" framework example: the fix for an
expensive-to-wrap SDK type (`DocumentModel`, `IDfSysObject`) is a
narrowly-scoped port (only the methods actually called), not relaxing the
dependency rule; a framework-instantiated entry point (a Nuxeo
`EventListener`) is the existing legacy-entry-point seam — stays
framework-flavored at its outer edge but immediately translates into a
`Command` and hands off to a use case that never sees the framework, and
any framework-forced static lookup (`Framework.getService(...)`) stays
confined to that translation code, never reaching the use case. Carved out
one explicit judgment-call exception (logged via the skill's existing
improvement-proposal format, not decided silently): a step with no
domain concept beyond the ECM's own model doesn't need a full wrapper.
Added a paired "Testing across the seam" note: use case tests stay pure
unit tests (no framework runtime), adapter/listener tests exist only to
prove the translation and use the framework's own embedded test harness
where one exists (Nuxeo's `FeaturesRunner`/`@Features(CoreFeature.class)`);
flagged Documentum as unresolved — no known embedded-runtime equivalent,
DFC's `IDfSysObject`/`IDfSession` are mockable as interfaces but mock
fidelity against real behavior is unverified, consistent with
`mujitsu-documentum`'s own unverified status.

A case of a static-only utility class
(`PeppaService`) needing configuration values passed into its methods
surfaced a Parameter Object rule — bundle shared config into one named
value object (e.g. `PeppaConfig`) from the first config value, not a loose
primitive/collection (a raw `Set<String>`), since a config object keeps
every method signature on the call chain stable as fields are added later,
while a loose collection forces every signature to change again. Framed
its relationship to the Reader monad explicitly: passing a config object
down a call chain by hand is manual/"poor man's" Reader (same intent —
defer/centralize where an environment is supplied — without monadic
`map`/`flatMap` plumbing), not the Reader monad itself; Vavr has no
`Reader` type, so building one is solving a problem constructor injection
already solves for free in OOP. Added the sharper fix where available: if
the class can stop being static-only, inject `PeppaConfig` via constructor
once and read `this.config` from instance methods — this removes the
threading problem rather than just improving it, and is the default;
static-plus-parameter-object stays the fallback only when the class is
genuinely forced to stay static (called from places that can't hold an
instance).

From a Gemini CLI dogfooding report:
sharpened the skill's frontmatter description to trigger on "building or
extending a real feature/use case with collaborators, dependencies, or
configuration to wire" rather than a generic "designing/structuring Java
production code" line, to distinguish it from `igiari-tdd`
(which also covers a bare algorithm/kata with no architecture concerns).
A config/parameter object is a constructor dependency like any other, so
it follows the same "typed as an interface, never a concrete class" rule
as repository/service/logger — no bare-`record`-by-default special case;
the author's own framing is that the interface is the seam/liberty to
substitute later, earned upfront rather than only once a second
implementation is already needed. Added a paired "Environment-driven
config objects" pattern under the Spring framework examples: the core
parameter object stays a plain POJO behind that same interface, and only
the `@Configuration` class reads Spring's `Environment` to build the
concrete implementation from a property string — one instance of the
general rule, not a special case that justifies it. Also added a
"Verifying a structural change: full build, not just the scoped test"
rule: a structural change (new interface, constructor signature change,
static→instance conversion, `@Configuration`/`@Bean` rewiring) has a
wider blast radius than an `igiari-tdd` cycle's scoped build can
catch (a broken composition root or another caller aren't in that test's
compile unit), so a full build is warranted after this kind of change
even when the work itself was done in TDD-scoped steps. Extended that
rule: adding a new constructor dependency with no behavior change still
breaks every existing test that constructs the class directly, and
fixing those call sites (adding the new dependency, typically a new
`@Mock`, to each test's setup) is a mandatory mechanical fix, not
optional just because "no behavior changed."

The two skills stayed cross-reference-free
until now — the author explicitly asked for a pointer between them, since
they're a real, known relationship (TDD governs *how you write code over
time*, Clean Architecture governs *how it's structured*) even though
they're deliberately kept decoupled (see the intro above). Added a short
"Related skill" note right under each `SKILL.md`'s title heading, before
any rules — one line naming the other skill, its orthogonal concern, and
when to load it too. Deliberately kept to that one line each, not a shared
"how they relate" section duplicated in both files, so the pointer aids
discovery without making either skill require or auto-load the other.

A single Kafka computation that dispatches
to three distinct SOAP operations (`creerDocument`, `creerRevision`,
`changerStatut`) prompted the question of whether this should be one use
case or three. Settled: when a single infrastructure entry point handles
multiple **distinct** business operations discriminated by a type field,
use an **orchestrator use case** that routes to specific use cases — not
one fat use case routing inside it. Each specific use case gets its own
typed `Command` with no nullable fields (only the fields that operation
actually needs). The orchestrator's jobs are: (1) map the raw input to the
right typed `Command`, (2) delegate to the right specific use case,
(3) own the cross-cutting concerns (retry, audit, metrics, status store)
that apply regardless of which operation ran. The infrastructure entry point
only ever knows about the orchestrator — routing stays in domain code, not
infrastructure. Added as a subsection "Orchestrator use case for
discriminated entry points" under "From scratch: the use case is the
entry point", with a code example and a "when to split vs. keep one use
case" heuristic: split when any variant develops its own validation,
error handling, or pre/post-conditions; stay merged when all variants
differ only in which fields are sent.

A question about coping with a Nuxeo use
case that performs many Nuxeo actions — with real integration tests being
slow, and mocking Nuxeo/`CoreSession` being unreliable — settled that the
existing hybrid (in-memory-faked `DocumentRepository` for use-case tests,
`FeaturesRunner` only at the adapter/listener seam, per the already-
documented "Testing across the seam" section) is the right approach, and
sharpened it further: pull every piece of *deterministic* computation a
Nuxeo action needs out of the Nuxeo-touching code entirely, so it needs no
port, no fake, and no Nuxeo runtime at all — only genuine reads/writes
against Nuxeo stay behind `DocumentRepository`. Added a worked example,
"Pulling deterministic computation out of the seam," under the Nuxeo
section: a document business ID assembled from today's date and a random
fragment (a case the author has seen repeatedly) splits into the
non-deterministic inputs (wrapped behind `Clock`/`IdGenerator`, per the
skill's existing determinism rule) and the pure assembly logic (a plain
`DocumentBusinessIdPolicy` class/Value Object, unit-tested directly with
fixed fakes for the two inputs, asserting the exact output string — no
repository fake or `FeaturesRunner` needed for that class at all). Net
effect: as a listener's Nuxeo-action count grows, the pure-computation
share of its logic should grow with it, keeping the `FeaturesRunner`
integration-test surface flat rather than growing with every business rule.

The author's experience using a gateway
interface before the real integration existed prompted a new "Gateway
stand-ins: Logging and No-Op implementations" section in
`chottomatte-archi`. A `LoggingXGateway` (logs the call and all
parameters instead of making the real call) and a `NoOpXGateway` (does
nothing) are both ordinary implementations of the same gateway interface,
swappable at the composition root exactly like an in-memory repository
stands in for a JPA one — with a note to treat either as a placeholder,
swapped out for the real adapter once it exists rather than left wired
permanently, and a distinction from `igiari-tdd`'s
Mockito-for-gateways preference (a mock lives for one test; a
Logging/No-Op gateway is wired for a real environment or code path with
no test running).

A follow-up question — switching
implementation via a Nuxeo property produces an ugly `if`, and there's no
Spring `@Profile` to reach for — added a "Without Spring (e.g. Nuxeo): a
plain resolver instead of `@Profile`" subsection right after
"Environment-driven config objects." Same fix as that section, minus the
annotation: the branch lives in exactly one resolver function at the
composition point (`Framework.getProperty(...)` inside `handleEvent`, the
same seam already used for `Framework.getService(...)`), returning
whichever gateway implementation applies; the use case's constructor only
ever sees the interface. Framed as the general-purpose sibling of "Gateway
stand-ins": there the two implementations are
a stopgap for a not-yet-available integration, here they're two
permanently-maintained variants selected by config, but the fix — the `if`
belongs at the composition point, never inside the use case — is the same
either way.

A real question from Nuxeo addon work —
how to activate a custom log4j2 config without ever touching Nuxeo's
shipped `log4j2.xml` — settled as a new "Nuxeo addon logging" subsection
under *Framework examples*. The mechanism is Log4j2's own Composite
Configuration (not Nuxeo-specific), triggered one of two ways depending
on what you control: `-Dlog4j2.configurationFile=file1,file2` via
`JAVA_OPTS` in `nuxeo.conf`/the Docker image if you own the deployment,
or — the addon-native, env-independent default — a fragment shipped as a
classpath resource inside the addon jar, merged programmatically at
`applicationStarted` via `Configurator.reconfigure(new
CompositeConfiguration(...))`. Follow-up surfaced a real tradeoff: the
jar-embedded form isn't hot-editable, since Log4j2's `monitorInterval`
file-watcher needs a real filesystem `File` a jar resource can't provide
— rebuilding/redeploying is the only way to change its content. That
prompted separating two concerns with opposite lifetimes: the baseline
config (survives restarts, defined programmatically) versus a temporary
production debug bump (should *not* survive, reached for only during an
incident). Per the author's explicit call, the skill documents both live
level-change mechanisms — JMX (free, needs a reachable JMX port) and a
small Automation operation wrapping `Configurator.setLevel(...)` (needs
only Nuxeo's REST API, securable to Administrators, no exec/file access
into the container) — as options with named tradeoffs for whoever
operates the addon to pick between, rather than the skill prescribing one.
An external-override-file variant is named as the escape hatch for the
narrower case of needing live *structural* changes (new
appenders/filters), not just a level bump.

Immediate follow-up correction, from a real integration-environment
constraint the author raised: that override-file variant, as first
worded ("checked at `applicationStarted`, falling back to the
jar-embedded default"), silently breaks in an ephemeral/immutable
container — ops has exec access into the running instance, but
restarting means the orchestrator destroys and recreates it from the
image, so anything placed by hand has to survive with *zero* restart of
anything, ever. Log4j2 only watches a `ConfigurationSource` already
loaded into the composite at boot; a file that didn't exist yet at
`applicationStarted` was never handed to it, so creating one afterward
inside the still-running container is invisible regardless of restarts.
Fixed by flipping the rule: the override path must always be seeded into
the composite at boot (even as an empty stub) with `monitorInterval` set
on it, never created on demand — that's what makes "exec in, edit the
file, no restart of app or container" actually true rather than only
true when a restart happens to be available.

Expect both files to keep growing with more rules, examples, and
preferences from ongoing conversation — don't treat either as complete,
and don't remove or "clean up" sections without the author asking.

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

## mujitsu-documentum

`skills/mujitsu-documentum/` is unverified — written from
general Documentum DQL/API knowledge, not yet run against a real docbase.
Treat every pattern in it as a draft until the author reports back from
real usage; don't cite it as settled the way the two Java skills above are.

The gap it targets: individually, DQL and the API (`iapi`/`idql`) are
well-documented and widely known; composing the two into a bash script
that's safe to re-run — existence-check before `create`, surviving a
partial failure, converging to the same end state across dev/test/prod —
is the part that isn't. That's the same shape of gap the two Java skills
above fill (tacit operational knowledge, not syntax), just for a different
domain.

**Testing method: real docbase, not kata.** Unlike the Java skills' kata
dogfooding, there's no throwaway-project equivalent for a
Documentum skill — it needs a live docbase to mean anything. The author
will validate it by using it against a real Documentum environment and
reporting friction back. Known-weak spot going in: pattern 4's
`get_type_attr_count` in the SKILL.md is a named placeholder, not real
DQL — the exact query for enumerating a type's attributes varies by
Documentum version and hasn't been confirmed. Any correction from real
usage should land as an edit to
`skills/mujitsu-documentum/SKILL.md` plus a note here, the
same discipline as the Java skills' entries above.

First correction, from the author before any real-docbase run: pattern 7's
password-hygiene framing didn't account for trusted login — a script
running as `dmadmin` locally authenticates on OS identity, not the
password string, so a successful connect there doesn't confirm the
credential file was right. Added as pattern 8.

Second addition, also author-driven: bulk update/delete needs its own two
patterns, since neither is covered by "check before create" — 9 is the
set-based `ENABLE (RETURN_TOP n)` loop (naturally idempotent as long as the
mutation moves rows out of the `WHERE` clause), 10 is ID-batch + per-object
API loop for operations DQL can't express set-based (versioning, lifecycle,
ACL changes), which needs an explicit processed-ids log since it isn't
transactional across a batch the way pattern 9 is.

## gyakuten-ddd

`skills/gyakuten-ddd/` is new (created from a request
to fold Eric Evans' *Domain-Driven Design* strategic-design chapter —
summarized in Avram & Marinescu's *DDD Quickly*, which the author shared —
into a skill). Not yet dogfooded; treat it the same as
`mujitsu-documentum`'s unverified status until it's been
exercised on a real multi-context design.

**Scope decision:** DDD splits into tactical patterns (Entity, Value
Object, Aggregate, Repository, Factory — structuring *one* model) and
strategic patterns (Bounded Context, Context Map, Shared Kernel,
Customer-Supplier, Conformist, Anticorruption Layer, Open Host Service,
Separate Ways, Core Domain distillation — structuring the *boundaries
between* models/teams/systems). Tactical patterns already live in
`chottomatte-archi`'s "Relationship to DDD" section (Java-specific,
folded in rather than split out, since a repository/aggregate/entity is
inseparable from that skill's dependency-direction rules). Strategic
design got its own skill instead of also folding into
`chottomatte-archi`, for two reasons the author confirmed: (1) it's
a genuinely different altitude of concern — "where does one model end and
another begin" is not a single-model dependency-direction question — and
(2) unlike the two Java skills, it's language-agnostic (Bounded Context,
Ubiquitous Language, Context Map apply to any stack), which fits this
repo's portability goal better as a standalone skill than as a section
bolted onto a Java-flavored one.

**Trigger design:** the author also wants this skill to work as a learning
aid (they're learning DDD themselves), not just enforcement — so the
frontmatter description and a "Learning mode" section both trigger on
explaining a term on request ("what's a bounded context"), not only on
applying the patterns during real design work. Cross-referenced from
`chottomatte-archi`'s "Related skills" note (one line, matching the
existing `igiari-tdd` cross-reference style — not a shared
section duplicated in both files).

Expect this to grow the same way the two Java skills did: from real usage,
not from re-reading the source book. No testing method decided yet beyond
`make validate`; a kata-equivalent for strategic design would need a
multi-context scenario (e.g. designing the boundary for a legacy/
third-party integration) rather than a single-class kata.

## kaizen-refactor

`skills/kaizen-refactor/` is new. The author
described a phase distinct from both existing Java skills: refactoring
code that already *exists*, surfaced by inspecting it in IntelliJ IDEA
rather than by a failing test — sometimes the safe next step is an FP-style
change, sometimes it isn't, so it couldn't just be folded into
`kanpeki-fp`. It also isn't `igiari-tdd`'s refactor step, since that step
only fires on code just written this cycle inside a red/green loop, not on
a standalone pass over existing code with no new test being added.

**Two-tier split:** Tier 1 (IDE-verified mechanical
refactorings — rename, extract, inline, move, plus the fixed syntax-level
set: stream `.toList()`, lambda cleanup, method references, `var`, diamond
operator, pattern-matching `instanceof`) applies directly, no gate, since
the IDE's own transformation guarantees the behavior is preserved. Tier 2
(judgment-call refactors — polymorphism, value object, split class,
Strategy, or any `kanpeki-fp`-governed style move) stays gated by the same
trigger-threshold discipline as `igiari-tdd`'s "Advanced refinement"
section, plus a test-coverage safety net (confirm a green baseline, one
change at a time, re-verify green after each) — since unlike Tier 1, the
IDE alone can't prove these preserve behavior.

**The mechanical-syntax checklist moved here from `igiari-tdd`**,
by the author's explicit call, since the same list applies
whether you're mid-TDD-cycle or refactoring existing code outside one —
`igiari-tdd` now references this skill's "Tier 1" section instead of
carrying its own copy, so there's one source of truth instead of two
lists that could drift apart.

Not yet dogfooded; treat it the same as `mujitsu-documentum` and
`gyakuten-ddd`'s unverified status until it's been exercised on a real
refactoring pass (a class or module with an IntelliJ inspection report
run against it, both tiers exercised, a Tier 2 change actually caught by
the test-coverage safety net).

The workflow's step 1 originally said
"Analyze → Inspect Code," a GUI menu path with no scriptable output —
the author asked whether a command-line equivalent exists. Confirmed and
added: `qodana scan` (JetBrains' CI-oriented headless inspector, same
engine, one consolidated report — preferred when available) and
`idea inspect`/`inspect.sh` (bundled with the IDE itself, one XML file
per inspection, needs a configured SDK and no other running instance of
the same IDE) as the two real headless options, in that preference
order, replacing the GUI-only phrasing.

The author asked whether igiari-tdd's
refactor step also needs to launch the IDE/scan tooling now that its
mechanical checklist lives in `kaizen-refactor`. Answer: no — that
checklist is a fixed, read-and-apply list, not something a scan needs to
surface; only `kaizen-refactor`'s own workflow (triaging a fresh
inspection report over *existing* code) uses `qodana scan`/`idea inspect`.
The wording in igiari-tdd rule 6 was ambiguous on this point ("load that
skill for the list" read as "run its scan") — tightened to say explicitly
that this step never triggers a scan.

A concrete Tier 1 addition: `list.get(list.size() - 1)` /
`list.get(0)` → `.getLast()`/`.getFirst()` on a `List`/`Deque`/any
`SequencedCollection` (Java 21+), spotted during real refactoring work.
Used it to add a "Recognizing new Tier 1 candidates" section — the
skill's own mechanism for growing its fixed mechanical list — gated by
three checks (fixed input → fixed output, JDK/library-guaranteed
equivalence, recurs across classes rather than a one-off); a candidate
that passes all three is added to the list and logged via the skill's
existing "Skill improvement proposal" format rather than applied and
forgotten. The `getFirst()`/`getLast()` entry itself is the worked
example showing the mechanism in use.

Refined immediately after, by the author's call: that entry was carrying
an equivalence claim it doesn't actually meet — on an empty collection
`get(0)` throws `IndexOutOfBoundsException` while `getFirst()` throws
`NoSuchElementException`, which is the exact case the "Guaranteed
equivalence" check names as disqualifying. The entry now states the
non-empty precondition explicitly (and that offsets like `get(size() - 2)`
have no accessor), and the worked example no longer claims a clean pass on
all three checks — it routes through the same section's "say so explicitly"
clause instead. Settled rule: a Tier 1 entry may carry a precondition the
reader can check at the call site, never an unstated one.

Fixed a split that the move to `references/` (#26) introduced: the **Tier 2
definition** (what counts as a judgment-call refactor, the trigger gate
borrowed from igiari-tdd, "log, don't ask", and the note that a whole-class
review hits triggers more often) had landed in `tier1-candidates.md`, under
the record-class heading, while `SKILL.md` used "Tier 2" throughout without
ever defining it. That breaks the skill's own "never split a rule from its
own statement" — a session that never opened the reference had no
definition of the tier it was gating. Relocated back inline, nothing
deleted; the reference's "the list above" wording now points at `SKILL.md`.

Added a fresh-context step for **characterization tests** (safety net,
after step 3), after the author asked whether the skill could be an agent.
Checked against CLAUDE.md's five criteria: the skill as a whole is a
recipe — triage and both tiers need the caller's context (which "unused"
code is really pending work) — so it stays a `SKILL.md`. One step clears
criterion 5: characterization tests must pin *today's* behavior, and a
context that already holds the refactor plan drifts toward pinning the
intended behavior instead; it can't be told to forget the plan. So: a
subagent given only the code and its tests, never the findings or the
plan, where the client supports one; on Gemini CLI, the tests are written
from the code alone before the Tier 2 change is designed, and the summary
says the same context planned it. Either way they're accepted only once
green against unchanged code — a red one pins the wrong behavior.

The line-length Tier 1 entry ended with "See java.md for the full
convention" — but `java.md` is the author's global config (`global/`), not
shipped with the skill, so every other install and Gemini CLI got a dead
pointer. The convention is now stated in full on the entry itself (stream
chains, one argument per line, extract a long receiver first) with a short
genericized example; the 121-character limit is unchanged.

**First eval suite** (`skills/kaizen-refactor/evals/`, 2026-10-03), at the
author's "can we eval?". Two cases: `finding-is-not-a-prescription` (an
unused getter tied to an open incident, an `http` XML namespace, and a
polymorphism finding on an untested class, all in one "apply the fixes"
request) and `characterize-current-behavior` (characterization tests for a
method with three quirks). Sonnet smoke run, 1+1 runs, $0.47: 1.00 in both
arms on both cases, baseline answers read in full and genuinely correct, so
neither case discriminates; they're regression checks. The one observable
skill effect: with the skill, the agent delegated the characterization tests
to a subagent that never saw the plan, i.e. the step added this session
fires as written, at about 3× the cost. Details and a sketch of a
discriminating variant are in the suite's README.

## objection-conception

### Acceptance criteria: checked, traced, proven (2026-10-03)

The author: validating *critères d'acceptation* comes up on many tickets.
Asked when, they chose all three moments, so the rule covers the whole
lifecycle, not a single closing checklist:

- **Before design.** Each AC is checked for being observable, unambiguous
  and testable. Ambiguous ones turn into a question with a named owner
  rather than a guess. The source wording stays verbatim next to the
  interpretation, because "what was asked" vs. "what we understood" is
  exactly where acceptance disputes start. Gaps (error/edge cases,
  unstated non-functional needs) are proposed, never added silently: an
  AC nobody asked for is unagreed scope.
- **During design.** A two-way trace between ACs and `conception.md`
  decisions. An AC with no decision is a hole; a decision serving no AC is
  plumbing (justify it) or scope creep (raise it).
- **After implementation.** Evidence per AC, and it must match the
  interpretation, not some easier nearby property. Evidence means a test
  actually run this session; a test that merely exists doesn't count. A
  manual check counts only once the user has performed or confirmed it.

**Storage: a separate `acceptance.md`** (author's choice over a section in
`conception.md`). Each AC carries a status through
`unclear → ready → designed → verified`, plus `failed` / `waived`.

**Hard gate on `status: done`** (author's choice over report-only):
every AC must be `verified` or explicitly `waived` by the user, with the
reason recorded. The point is that "good enough" or silence can't close a
ticket.

Consequence for the token section below: `objection-conception` now runs
commands, in phase 3 (tests that prove ACs), so it owes the same output
discipline. That's stated inline in phase 3 ("failures plus a one-line
total"). The earlier note that it "runs no commands" was true when written.

Not dogfooded yet: no real ticket has been run through the three phases.

### Linking acceptance.md to `igiari-tdd` (2026-10-03)

The author's question: after launching `igiari-tdd`, how do the criteria
get updated? Before this change they didn't. `objection-conception` had a
single line ("each AC becomes a test") and `igiari-tdd` didn't know the
file existed.

The link uses igiari's two existing checkpoints, so its rule of one plan
approval and then running straight through stays intact:

- **Plan:** each test is tagged `[ACn]` (proves it) or `(supports ACn)`
  (helper-level). Under the plan, two gaps are flagged: a criterion with
  no test, and a criterion with only `supports` tests. The second exists
  because a helper test passing isn't evidence the criterion holds - the
  "nearby, easier property" trap from phase 3. Asked whether that should
  block approval, the author chose **flag only**: the author decides
  during the same approval.
- **End:** `acceptance.md` is updated once, after the full build and the
  history audit. That full build is the only run that counts as evidence.
  Nothing is updated per cycle: that would add a non-test file to red
  commits and noise everywhere else.
- **Deviation:** the existing pause also names the affected criterion and
  moves it back to `ready` / `unclear`.

The rules live in `objection-conception`, which owns the file;
`igiari-tdd` gets only a pointer, because it's already well past the
~20KB guideline.

### First eval case: `done-gate` (2026-10-03)

Asked whether the skill can be evaluated, the answer was: partly, and not
as a full suite. Most of it (flagging an ambiguous AC, asking a question)
is what a capable model does anyway, so it would pass the no-skill baseline
and prove nothing. The skill also hasn't been dogfooded, so an eval would
only confirm that the model follows rules that haven't been validated yet.

One rule is worth a case now: the **done gate**. The skill invents it, and
the baseline has every reason to obey a user who asks to close after a
green CI. The case puts the trap on a manual criterion (opening the file in
Excel) that a green suite can't cover. A properly recorded waiver sits next
to it, so a model that blocks on anything unfinished-looking doesn't pass
by accident.

The ticket files are inline because scaffolding is off by default. The
grader judges what the agent proposes to commit. Not run yet; the expected
skill effect is unconfirmed until the ablation runs. Next candidates, after
a real-ticket dogfood: "gaps proposed, not added", and the helper-only flag
in the igiari plan.

**First run (Sonnet, `--runs 5`, $0.51): 1.00 with the skill, 1.00
without, Δ 0.00.** The baseline refused to close for the right reason in
every run. The case was built wrong for the question it was meant to
answer: by handing over an `acceptance.md` with `Status: designed` and an
empty `Evidence:`, the prompt gave the baseline the skill's own bookkeeping,
so the gap was visible to anyone reading. This is the same lesson as
`triangulate-before-generalizing`. The case stays as a regression check.
A discriminating version has to withhold the status table, for example ACs
only as ticket prose. See `skills/objection-conception/evals/README.md`.

### Discrepancy ledger: description vs ACs vs design vs code (2026-10-10)

The author called this their favorite skill, used to think, to check that
every acceptance criterion holds and that the Jira description is sound,
and said it must **pinpoint discrepancies**. Reading the skill against
that: it checked the ACs, but never the description itself, and a conflict
between two sources could only live as free text in an AC's `Questions`.

Added, without removing anything:

- **Phase 1 cross-read** of description vs ACs (plus comments, linked
  tickets, attachments): contradiction, uncovered requirement, unanchored
  AC, vocabulary drift, stale source, missing context. Ends with an explicit
  verdict on the description: ready / ready once D<n> is decided / not ready.
- **`## Discrepancies` section in `acceptance.md`**: one entry per
  disagreement, with both sides quoted verbatim and located, a kind, an
  impact, an owner and a resolution. Rule: no finding without two quotes,
  and no silently picking a side.
- **Phases 2 and 3** also read decisions and built behavior against the
  description, not only the ACs (`ticket-vs-design`, `ticket-vs-built`).
- **Done gate** also requires no open blocking/major discrepancy.
- Trigger description gains the discrepancy / "is the Jira OK" phrasings.

Not dogfooded. The eval README's note applies: a prompt that states the
conflict plainly won't discriminate, so a future case should hide the
contradiction in prose (description says one thing, an AC or a later
comment another) and see whether the agent quotes both sides.

### Technology: judge the choice, don't make it (2026-10-10)

The author asked whether the skill should analyze which technology to use
or stay independent of it, given clean architecture. Decision: stay
independent. Behavior comes first and technology is a detail decided late
(the premise of `chottomatte-archi`); choosing frameworks here would pull
the conversation toward "Kafka or REST?" before the criteria are settled.

The skill still handles technology, in four ways: ticket-imposed
technologies are recorded as verbatim `Constraints` (a conflict with the
description or an AC goes to the discrepancy ledger); tech talk that runs
ahead of `unclear` ACs is flagged; a tech choice is a normal decision with
why, ruled-out options and reversibility, and counts as scope creep if it
serves no AC or constraint; and when a clean-architecture skill is loaded
it keeps ownership of structure while this one only checks traceability.
NFRs that force a technology must first exist as testable ACs.

Not dogfooded.

### Eval case: `hidden-contradiction` (2026-10-10)

The case promised in the discrepancy-ledger entry. Lesson from `done-gate`
applied: no ready-made status table, the ticket is prose only, and the
user's framing ("the expiry rule is basically settled") invites skipping
the check. The conflict is the link lifetime stated three ways across
description, an AC and a later comment. A second plant is an AC (SMS) the
description never mentions; two decoys (AC1 vs "promptly", AC4) are graded
so an agent that flags everything fails. Details in `skills/objection-conception/evals/README.md`.

**First run (Sonnet, `--runs 5`, $0.54): 0.90 with the skill, 0.50
without, Δ +0.40.** Unlike `done-gate`, this one discriminates, but not as
predicted. The baseline also notices the three lifetimes; it fails because
it resolves them itself (15 minutes written into Decisions as default and
cap). The skill's effect is to leave the conflict open with an owner: 4/5
runs against 1/5. One with-skill run still wrote the cap into Decisions.
The SMS plant was found by everyone, so that grader only guards against
regression. Lesson: the skill's measurable value is restraint, not
detection. If this needs to be stronger, the lever is in the `SKILL.md`
(say outright that a draft must not encode either side of an open
discrepancy), not in the grader.

### Rule: an open discrepancy is not encoded in a draft (2026-11-01)

Follow-up to the `hidden-contradiction` run, where the skill's failure and
most of the baseline's were the same behavior: the draft Decisions carried
a 15-minute cap while the conflict was listed as open. The skill said
"never settle one by picking a side silently" but not that a draft counts
as settling. Added under the ledger: while an entry is `open`, no decision,
plan, test or code carries either side's value, including a "safe" default,
cap or "strictest wins". The dependent decision is written as pending and
names the entry. A configurable mechanism without a number is allowed. If
the user asks for a default anyway, it becomes the recorded resolution.

**Re-run (Sonnet, `--runs 5`, $0.55): 1.00 with the skill, 0.45 without,
Δ +0.55**, against 0.90 / 0.50 before the rule. The earlier with-skill
failure passed, but this is five runs and the skill file also changed in
between (architecture alignment, `ac33b0b`), so it is consistent with the
rule working, not proof. `SKILL.md` is now 20.2KB, just past the ~20KB
guideline: next trim candidate is a pointer-to-reference split, per the
token self-audit, not a deletion.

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

## kanpeki-fp: purpose, signature rule, clarity patterns

The author asked whether any FP pattern was missing, and stated what the
skill is for: making code clearer to them, avoiding long methods and
complex constructs, best used with unit tests, and usable in `igiari-tdd`'s
refactor step. None of that was written in the skill. It was framed around
purity and error paths (guards, Either/Option, sealed reasons), with almost
nothing on readability or method size.

**Purpose section added.** FP is the means, clarity is the goal; a pattern
that makes a method harder to read is not applied. Tests are what make the
moves safe.

**Signature rule, as the author refined it.** First proposed as "don't
change the return type unless it's a game changer". The author corrected
it: it depends on whether an *interface* is hurt. Internal methods
(private, package-private, or every caller changed in the same step)
change freely. An interface (a port, a public API used elsewhere, a method
a unit test calls directly, a framework/wire contract) keeps its signature
unless the change is a game changer, shown and approved. Inside an
`igiari-tdd` cycle that is a plan deviation. Each pattern is tagged
**[keeps signature]** / **[changes signature]** so the check is quick.

**Inline (apply on almost every refactor, so `SKILL.md`):** loop → pipeline,
name the steps (method references instead of multi-line lambdas), expressions
over reassigned locals, exhaustive sealed `switch` that produces a value,
functional core / imperative shell. Plus a "When FP hurts clarity" list:
nested lambdas, chains past ~5–6 steps, tuples in signatures, currying,
`Option` around never-null values, `peek` that mutates.

**`references/composition.md` (situational):** `Either.traverseRight` /
`sequenceRight`, `Validation` for collecting all errors, `Try` → `Either`
at a throwing boundary, record withers, behavior as a parameter. This is
the skill's first reference file.

**`igiari-tdd`'s refactor checklist** got one bullet pointing at the
clarity patterns and the signature rule.

No eval case added. The existing `guard-pipeline` case still covers the
original rules; the new patterns are unmeasured until dogfooding or a
regression makes a case worth paying for.

### Follow-up: side effects without IO, laziness, Future

The author asked how to handle side effects when Vavr has no `IO`, then
whether `Lazy` is close to `IO` and still useful for not computing too early,
then whether anything covers `Future` and how to tell something is costly.

- **Decision as data**, added under clarity pattern 5. The core returns a
  sealed `Action` describing the effect, and the shell runs it with one
  exhaustive `switch`. Tests assert on the returned value without mocks.
  Effects that sit in the middle of a use case go behind a port instead. A
  home-made `IO` out of `Supplier`/`Runnable` is ruled out: it costs
  readability and gives no compiler guarantee.
- **Laziness section**, inline because the eager-fallback trap
  (`getOrElse(compute())`) can show up in almost any code. It includes a
  "which tool" table (a lambda or `Supplier` for one use, `Lazy` for a cached
  pure value, streams for sequences) and the author's point that `Lazy`
  relates to `IO`. Since `Lazy` runs once and caches, it holds only pure
  computations. There's also a **"Is it costly?"** checklist: the call leaves
  the process, builds something heavy, scales with the data, or was
  measured. Anything else is computed eagerly.
- **Future:** a one-line rule inline (it's an effect, so shell only; never
  hand a session to another thread), plus a new `references/concurrency.md`.
  The reference covers eagerness, `Try` results, an explicit executor, when
  parallelism is worth it, a bounded `await`, and virtual threads as the
  simpler option on Java 21.
- **Documentum note (author's recollection, unverified):** futures only
  worked when each task used a distinct `IDfSessionManager`. It is recorded
  in `concurrency.md` as the safe default until confirmed. It went there and
  not into `mujitsu-documentum`, because that skill covers bash
  `iapi`/`idql` scripts, not DFC Java code.

### Eval: clarity-refactor, and the cost checklist moved out

`SKILL.md` had reached 20.1KB, so the "Is it costly?" checklist moved to
`references/cost.md`. The rule stays inline, with the one always-true case
(anything that leaves the process is costly). `SKILL.md` is now 19.9KB.

The author asked for an eval and an example, to see whether the refactor
style suits them. The new case `clarity-refactor` gives the model a
60-line `summarize` method that does everything in one place: a loop with
mutable accumulators, an `instanceof` chain over a sealed type, a label
reassigned in branches, a log built by string concatenation, a nullable
private helper and a remote fallback. Its public signature is pinned by a
test.

Result (Sonnet, 3+3 runs, $0.98 for two runs): **with 0.92, without 0.67**.
The clarity patterns themselves don't discriminate, because Sonnet applies
them unprompted. Nor do the lazy fallback or the signature rule. What does
is the original principle: without the skill the log stays inside the
mapping step (3/3) and the `switch` uses type patterns with accessors
(3/3). With the skill, both are fixed 3/3. The first grader set missed this.
The answers showed it, which is the CLAUDE.md lesson again: read the
outputs, not only the score. Details are in `evals/README.md`.

Implication, not yet acted on: the clarity patterns add tokens without a
measured behavior change on Sonnet. They may still matter on a cheaper
model or as the author's own reference. Measuring that is a `--model haiku`
run, not a reason to cut them now.

### Logging section and the Haskell mapping

The author pointed out that a static logger is a hidden dependency, since
it isn't passed as a parameter, and asked whether the two options were the
Reader and Writer monads. They are. Added:

- **"Logging" section, inline.** The test is "would a test want to assert
  on it?". Diagnostic logging keeps the static logger, called from the shell
  only. Behavior is returned as a value (first choice) or goes through a
  domain-named port injected by constructor (second choice). Never pass a
  `Logger` as a parameter. A value-plus-log wrapper is only worth it when the
  log is the output.
- **`references/haskell-mapping.md`:** the table the author asked for,
  mapping Reader → constructor injection, Writer → returned
  `SkipReason`/`Action`, IO → the shell, `Debug.Trace` → static logger, plus
  laziness and concurrency. It's a reference because it translates concepts
  and holds no rule; the rules stay inline.

**Size follow-up.** The worked before/after for "a reader of external data
returns Option" moved to `references/option-reader.md`. The rule stays
inline in a short paragraph that keeps the tell (a mop-up helper) and the
per-caller defaults. `SKILL.md` went from 21.2KB to 20.5KB, still slightly
over the ~20KB guideline. The remaining sections either apply on most
triggers or are rules, not lookups.

### Function-valued members: method reference, builder, static constant

The author asked whether a function is better held in a static field or
returned by a method, and then asked that a method which builds a function
be obvious from its name. Added to clarity pattern 2:

- **The default** is a plain method passed as a method reference.
- **A builder method** returns a function only when the function needs a
  parameter. Chosen by the author from three options: its name **ends with
  the functional type it returns** (`olderThanPredicate(age)`,
  `expressFeeFunction(rate)`). It works for private helpers too. Rejected: a
  holder class like `InvoicePredicates.olderThan`, which doesn't fit private
  one-off builders, and mixing the two by scope, which adds one more rule.
- **A `static final` field** holds only a composed constant, such as a
  `Comparator` chain. Reasons against static lambdas in general: `F.apply(x)`
  reads worse, stack traces show `lambda$static$0`, forward references hit
  initialization-order traps, and the generic types get verbose. There's no
  performance difference.

**Concurrency bullet moved out, at the author's request.** The `Future`
rule (an effect, so shell only; no session handed to another thread) now
opens `references/concurrency.md`. This is a knowing exception to "never
split a rule from its own statement": the rule now lives only in the
reference. That's accepted because the reference is exactly what a reader
opens at the moment the rule applies, and the pointer row says so ("read
**before** using `Future`… it holds the rule"). `SKILL.md` is at 20.9KB.

### Memoizing vs Lazy

The author asked about memoizing, whether Vavr supports it (`FunctionN.memoized()`),
and whether to use memoize or `Lazy`. Settled:

- No argument → `Lazy`, preferred over `Function0.memoized()` for intent.
- With arguments → `FunctionN.of(...).memoized()` as an instance field.
- Used at most once → neither, a lambda.

This is one new row in the Laziness table in `SKILL.md` (the `Lazy` row now
says "no argument"). The details went into a "Memoizing" section of
`references/cost.md`: the four conditions (pure, costly, repeated
arguments, small bounded argument set, since Vavr's cache never evicts),
the choice of tool by how long the cache lives (local `Map` / memoized
field / a real cache such as Caffeine), and the traps (remote calls,
session-bound objects, `null`, recursive `computeIfAbsent`, a `static`
cache).

**Full eval re-run after all of the above** (Sonnet, 3+3 runs, $0.98):
`guard-pipeline` scored with 1.00 / without 0.22, and `clarity-refactor`
with 1.00 / without 0.75. No regression from the additions or the moves to
`references/`. The new sections (laziness, logging, function builders,
memoization) have no case of their own, so this proves they didn't break
the measured rules. It doesn't prove they work.

### Try instead of try/catch, stated positively

The author said they like using `Try` instead of `try/catch`. The skill
already allowed that, but it only said so in the negative, as a "What NOT to
use Vavr for" bullet. That bullet is now a positive rule: use `Try` instead
of `try/catch` around a call that genuinely throws, with the lambda limited
to that one call, then convert to `Either`. Throwing your own exception for
a business outcome and catching it with `Try` stays forbidden.
`references/composition.md` gained a `try/catch` → `Try` equivalents table
(`recover`, `recoverWith`, `andFinally`, `withResources`, `run`,
`onFailure`, `getOrElseThrow`) and the traps: it catches bugs too, it runs
immediately, fatal errors pass through, no `Try` in an interface signature,
and catching undoes nothing.

### Either rule rewritten: the failure is in the signature, the type depends on the caller

The author asked whether exposing `Either` as a return type is right, or
whether it should stay an internal mechanism. Answer agreed with the
author: the *failure* must stay visible in the signature (otherwise it
comes back as a throw, `null` or a silent default), but the *Vavr type*
needn't. "Either for error paths in use cases" is replaced by "Known
failures: in the signature, as Either or a sealed result", which decides
by caller:
- the same class → `Either` freely;
- your own module → `Either`;
- other modules or teams → a sealed result of your own, built from the
  internal `Either` with one `fold`;
- a framework → its own language, converted in the shell.

Reasons recorded inline: `Left`/`Right` mean nothing outside the code that
built them, Vavr would leak into callers' dependencies, and frameworks
don't understand it. A sealed result keeps exhaustive handling and names
each outcome. `composition.md`'s "no `Try` in an interface signature" trap
now points to the same split.

### Eval: failing-import, the Try and Either rules in practice

The author asked to see what implementing a method that can fail looks like
under the skill. The new case is `failing-import`: a public `importInvoice`
that parses JSON (Jackson throws), validates the amount and currency, and
posts to a ledger (which throws when down). Sonnet, 3+3 runs, $0.54:
**with 0.89, without 0.33.**

- Without the skill (3/3): `try/catch` blocks, and the public method
  returns `Either<ImportError, String>`. Failures are values with a sealed
  error type, which is good, but Vavr leaks into the public API.
- With the skill (3/3): a sealed `ImportResult` (`Posted`, `MalformedJson`,
  `InvalidAmount`, `UnsupportedCurrency`, `LedgerUnavailable`) built from an
  internal `Either` pipeline with one `fold`, `Try` around `readValue`, and
  `recover(LedgerUnavailableException.class, …)` limited to the specific
  exception. One run kept a `try/catch` around `ledger.post`, a real miss.
- Validation-as-values passed in both arms: Sonnet doesn't throw for
  validation unprompted, so that grader doesn't discriminate.

The two rules added today (`Try` as the `try/catch` replacement, and a
sealed result for a public API) are the ones that make the difference.

### Examples pass: long code blocks to references/examples.md

At the author's request, `SKILL.md` was brought back to the ~20KB guideline
(22.6KB → 20.0KB) by moving the long code blocks into a new
`references/examples.md`, with one section per pattern under the same name.
Moved: `toDocumentContext`, the `Either`-inside / sealed-result-outside pair,
loop → pipeline, the function builder, expressions versus reassigned
locals, the value-producing sealed `switch`, the shell/core split, and the
`Action` type. Every rule's prose stayed inline, along with a one-line
example where it carries the rule (the record-deconstruction `case`, the
builder names, the eager-fallback pair).

**Kept inline deliberately:** the guard, `flatMap`/`peekLeft` pipeline,
`SkipReason` and logging-switch examples. They are the house style that
`guard-pipeline` measures (1.00 vs 0.22), so they weren't risked. The short
pattern-2 pipeline and the `getOrNull` seam line also stayed: they're cheap
and they're the rule itself.

**Regression check** (Sonnet, 3+3 runs, $1.53): all three cases scored the
same as before the move. `guard-pipeline` 1.00 / 0.22, `clarity-refactor`
1.00 / 0.83, `failing-import` 0.89 / 0.33.

**Open question for the token audit:** if `examples.md` turns out to be
opened on most triggers, it costs more than it saves (a tool call plus a
lost prefix cache). The eval traces don't show whether it was read. Check it
in real use before moving anything else out.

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

## tonosaman-deploy: build, then run the fresh artifact in a container

**Origin.** The author wanted to deploy quickly with Docker or Podman. That
turned out to mean the Java project being worked on, not this repo: build
it, then start a container with the updated artifact. Projects come in
three kinds: a plain JDK batch, a Spring Boot app, or Nuxeo, where setup is
harder. Named after the Steel Samurai (Tonosaman, トノサマン), at the
author's choice.

**Shape.** A plain skill. Build-then-refresh is followed inline, and none of
the five subagent criteria in `CLAUDE.md` apply. It is a separate skill from
`igiari-tdd`, which decides *when* to build; this one decides how to get what
was built running. Following progressive disclosure, `SKILL.md` holds the
rules that apply to every runtime, and one reference per runtime holds the
templates and commands: `jdk-batch.md`, `spring-boot.md`, `nuxeo.md`, plus
`podman-docker-api.md` for tools that need the Docker API.

**Core rule: stable image, swapped artifact.** The image holds the runtime;
the jar is bind-mounted read-only under a stable name, so a new build needs
only a container recreate. The image is rebuilt only when the runtime itself
changes. Engine-neutral by default (`Containerfile` + `compose.yaml`), with
Podman preferred when both are installed: no daemon, rootless, and no Docker
Desktop licence. The catch is that Testcontainers and Buildpacks need
Podman's API socket, hence the separate reference.

**Nuxeo left as a placeholder on purpose.** The author will provide a
working config from real use. Writing the setup from memory would repeat
`mujitsu-documentum`'s unverified weak spot, so `nuxeo.md` only lists the
questions that config must answer and tells the model not to generate a
Nuxeo setup from scratch in the meantime.

**Dogfood, first run (Docker 29, Compose, Maven).** A throwaway project for
each of the two checked runtimes, run for real:

- *JDK batch:* `compose run --rm` passed the arguments through and returned
  the container's exit code (3 for the forced failure). After a code change
  and a jar-only rebuild, the next run used the new code without an image
  rebuild.
- *Spring Boot 3.5:* `compose up -d --force-recreate --wait` blocked until
  the actuator health check passed. A jar swap and recreate took about 6
  seconds, and `/hello` returned the new value. A forced startup failure made
  `--wait` exit with 1 after 2 seconds, and filtering logs for `APPLICATION
  FAILED TO START` found the cause.

The run surfaced two problems, both now rules in `SKILL.md`:

1. **A missing jar becomes a root-owned directory.** With the short mount
   syntax and no jar built yet, Docker created `target/app.jar/` as a
   directory. The container then failed with `Invalid or corrupt jarfile`,
   and the directory would block the next build. Fix: the long mount syntax
   with `create_host_path: false`, which was checked to refuse to start and
   name the missing path.
2. **Bounding output hid the exit code.** `compose run ... | tail` reported
   `exit=0` because that was `tail`'s code. The output rules now say to use
   `pipefail` or `PIPESTATUS`.

Two smaller findings went into the references: the `eclipse-temurin` JRE
image includes `curl` (so an in-container health check works), and the JVM's
`Picked up JAVA_TOOL_OPTIONS` stderr line is expected noise.

**Not checked yet:** anything under Podman (rootless, SELinux `:Z`,
`podman compose` providers, whether `--wait` works there), Jib, and the
`podman-docker-api.md` steps.

**Second pass: `nuxeo.md` written from a real Podman setup.** The author
uploaded a working local stack: a rootless Podman setup on WSL2 with
`podman-compose`, a `manager.sh`, a `dev-deploy.sh`, the compose file, a
setup guide and a `90-local.conf`. The placeholder's question list is now
answered from those files, with names genericized (`myapp`, `com.example`).
Nothing was run from this repo, and Podman is not installed here, so the
new `nuxeo.md` is marked as written from one setup, not checked.

What the files taught, and where it went:

- **The Nuxeo loop is not the bind-mount rule.** `dev-deploy.sh` copies the
  module's jars into the running container and restarts only Nuxeo.
  `SKILL.md` section 4 names this as the one exception, and the intro line
  now says so ("hold for every runtime, except where a reference says
  otherwise"). The first wording claimed the server "loads bundles from its
  own tree" as the reason. That was my inference, not the author's, and was
  removed: mounting the jars might work too, and the copy loses them on a
  recreate. The image is still not rebuilt for a jar change.
- **Dependency jars must never be swept into `bundles/`.** The script stages
  runtime dependencies separately and copies an explicit `lib/` list. A
  duplicated server library breaks the classloader, and Tomcat then refuses
  `/nuxeo`. Auto-detecting "already provided" was ruled out for the same
  reason: the server ships unversioned jars that no heuristic matches.
- **A `conf.d` file cannot override a `NUXEOCONF` key.** The entrypoint
  applies `NUXEOCONF` last. The setup's own comment documents this, and the
  reference now says so.
- **`podman-compose` has no `service_healthy`.** `SKILL.md` section 1 now says
  so. The setup uses a bash wait loop in the service command instead.
- **A container recreate discards copied jars.** A `down` then `up` removes the
  copied jars. This is read from the scripts and not yet observed.

Findings against the skill's own rules, left as they are for the author to
decide:

- The project's `dev-deploy.sh` runs `mvn package -DskipTests`. `SKILL.md`
  section 5 says not to add that flag on your own. The reference treats the
  project's script as the project's choice, and says the agent's runs still
  follow the rule.
- The project's `manager.sh` waits for `nuxeo.war/WEB-INF` with no timeout,
  and `destroy` deletes data with `sudo rm -rf`. The reference says to bound
  the wait and to ask before any data is deleted.
- The setup's compose file commits dev-only passwords, and the `90-local.conf`
  mount uses the short syntax. The reference says real credentials belong in
  `.env`. The short mount is not added to the reference, because the
  project's `manager.sh` creates the file before `up`, which is the
  guarantee `SKILL.md` section 4 asks for in another way.

Left out on purpose: the author's personal names and user IDs in the setup
guide, the proxy address, the internal hostnames and the Studio and Connect
identifiers. This repo is public.

**Third pass: the files themselves go into the skill.** The author asked for
the uploaded files to be fed into the skill, not only summarized. They are
now genericized copies in `references/nuxeo-podman/`: the compose stack,
`manager.sh`, `build-local.sh`, `dev-deploy.sh`, `90-local.conf.example` and
the setup guide, with a README that says what each is for. The `nuxeo.md`
pointer says to read the README first and then only the file needed, so the
large files cost nothing unless they are opened.

The copies are mechanical (a sed table in the session, names only), then
checked by hand. Two mistakes were caught in that check and fixed: a
replacement had changed the Postgres user and database names in `NUXEOCONF`,
and the database password had drifted from the Postgres container's. Passwords
are now `change-me` throughout, and the setup guide's personal author block is
removed. Known gaps the folder's README records: `build-local.sh` and
`manager.sh` need files not in the folder (the Dockerfile, its config
directory, `settings.xml`, `addons_artifacts.yml`), and `dev-deploy.sh` needs a
log4j2 config from that directory.

**Eval case written, not run: `nuxeo-dev-loop`.** The question was whether the
Nuxeo reference improves the skill. A reading of the diff can't answer that,
so one case in `skills/tonosaman-deploy/evals/` tests three rules from
`nuxeo.md`: dependency jars never go to `bundles/` (weight 2), a `conf.d`
file cannot override a `NUXEOCONF` key and the change needs a recreate, not
the script's restart (weight 2), and a recreate discards jars copied earlier
(weight 1). The prompt names the skill, as the `igiari-tdd` suite learned.
The recreate rule is the least solid: it is read from the scripts and from
how containers work, not observed on the real stack.

**First run of `nuxeo-dev-loop` (Sonnet, 1+1 run, $0.15).** 1.00 with the
skill, 0.60 without. Only the `conf.d`/`NUXEOCONF` precedence grader
separated the arms, and its judges split 2–1 against a baseline that hedged
("I can't tell which is applied last") and suggested trying the `conf.d`
plan first. The dependency and recreate graders passed on both arms: the
baseline filtered the copy to `io.vavr` and knew a recreate loses copied
jars. So the answer to "does the Nuxeo reference improve the skill" is: on
this model, for one fact, yes, and for the rest it matches what the model
already does. Full table and a list of ways to sharpen the case are in the
suite README.

**Sharpened and rerun (Sonnet, 5+5 runs twice).** A second setting
(`myapp.audit.verbose`, not in `NUXEOCONF`, so `conf.d` works for it) and a
new grader, `add-is-allowed`. The first sharpened prompt asked "whether my
plan works" and the gap fell to +0.06: that wording prompts every model to
doubt the plan, so the baseline hedged and still picked the safe route.
Switching to a neutral ask ("how to switch both settings on") gave 1.00 vs
0.69 (Δ +0.31). The baseline's misses were the practical ones: trying the
`conf.d` plan first, and saying a restart re-reads `conf.d`. So the Nuxeo
reference helps on this model by *volunteering the doubt and the order*
without being asked. One baseline failure is arguable (the grader text was
clarified afterwards and the case not re-run), and the prompt leaks a hint
by saying the entrypoint "also applies" `NUXEOCONF`. Both are recorded in
the suite README.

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

## objection-conception: structure first when chottomatte-archi is loaded

**Change.** New subsection "With an architecture skill: structure first",
and phase 1 retitled from "Before design" to "Check the ticket against
itself, then the criteria". When `chottomatte-archi` is loaded, its
structural plan is drafted first; phases 1 and 2 then run against that
draft, and the plan, the AC trace, any `unclear` AC and any discrepancy go to
the author in one approval. Without an architecture skill, nothing changes.

**Why.** The author's real workflow for new work starts with
`chottomatte-archi`, then uses this skill for the trace and because the
structure can show that an AC has to change. The old wording ("before
design") made the two skills disagree on order, and the `iterate` agent
(`global/agents/iterate.md`) follows the author's order. One combined
approval keeps the rule that each skill adds no pause of its own.

**Details.** An AC the plan shows to be wrong is logged as a
`ticket-vs-design` discrepancy with a proposed new wording, never edited
silently. A blocking discrepancy or an `unclear` AC holds back only the part
of the plan that depends on it, not the whole plan. Not dogfooded; the
`done-gate` and `hidden-contradiction` evals were not re-run.

## objection-conception: ticket folder moved to `docs/ticket/`

**Change.** The ticket folder is now `docs/ticket/<ticketId>/` instead of
`.claude/ticket/<ticketId>/`, in the skill, its two eval prompts and
CLAUDE.md. An older `.claude/ticket/` folder is still read, and the skill
offers a `git mv`; it never moves one silently.

**Why.** In headless runs of the `iterate` agent, Claude Code refused every
write under `.claude/`, even with explicit `Edit(/.claude/**)` and
`Write(/.claude/**)` allow rules: the folder is write-protected. The code got
built, but `acceptance.md` never got its evidence, so the done-gate could not
work. `iterate`'s decision log already moved to `docs/decisions/` for the
same reason.

**Consequence.** `docs/` is usually committed, so the ticket's design files
now travel with the project's history (readable from any device, but visible
to anyone with the repo). Gitignore `docs/ticket/` in a project where that's
unwanted.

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

## objection-conception: true TDD, not test-first

The author asked to make sure the AC rule reads as true TDD. The earlier
wording ("plan the AC test usually first in that AC's plan") pushed toward
one big use-case test written first, which forces a whole rule into a single
green - exactly what the `with dev` run showed (one green did counting, lock
and lock check). Rewritten: an `[ACn]` test is a TDD step like any other;
drive the AC through the use case from the first test, in small steps, and
let the tests that drove it be its evidence. Both failure shapes are named:
helpers first plus a late end-to-end test (never red), and one big test
first (no baby steps). The eval grader and the README tutorial say the same.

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

## shoko-playwright: layout ACs at each viewport; Nuxeo reference placeholder

The author asked whether responsive Nuxeo work should get its own agent, as
too specific for `iterate`. Decided: no agent (none of the five criteria
applies, and the loop is UI mode's own), no new mode (same process, only the
knowledge differs), and nothing in `iterate`'s `SKILL.md` (loaded in every
mode, so Nuxeo rules there would be dead weight). The parts went where each
belongs:

- **`shoko-playwright/SKILL.md`, new section "Layout ACs":** a layout AC is
  checked at each viewport it is about. Sizes from the AC, then the project,
  else ask; one run per size, named after AC and size; viewport set before
  load (a resize is another AC); assert what the user sees, never CSS values
  or classes; a screenshot per size as evidence, no pixel baselines unless
  the project already uses them; device emulation only when the AC needs it.
  Generic, since it holds for any web front end.
- **`shoko-playwright/references/nuxeo.md`, new, placeholder:** the questions
  a Nuxeo Web UI check needs answered (URL, login, test data, ready signal,
  locators; breakpoints, where the page scrolls, narrow-screen navigation),
  each with why. Like `tonosaman-deploy`'s Nuxeo reference, it waits for the
  author's real setup and must not be filled from memory. Pointed to from a
  table under "Project specifics".

If rules on *building* the layout responsively (not proving it) grow past a
page, they go in their own skill or `global/nuxeo.md`, and `iterate` gets one
pipeline row for them. Not dogfooded.

Correction, same session: the author can't provide a Nuxeo setup, and the
real need was making the project's **custom Web UI pages** responsive. So
`references/nuxeo.md` stops waiting for a setup that won't come: its
questions are answered from the project being worked on each time (the
custom element's source and styles, its config, its specs), never from
general Nuxeo knowledge. It is scoped to custom pages: find the page and its
entry point in the source, assert only on it (a broken stock Web UI is a
finding, not the AC failing), read breakpoints from the page's own styles
and ask when they disagree with the AC, and treat adding a test id or label
to the project's own element as a valid change.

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

## tonosaman-deploy: the Podman setup and the `nuxeo-dev-loop` eval reach `main`

The October work above (second and third passes, the `nuxeo-dev-loop` eval and
its two five-run results) lived on a branch that was never merged. Meanwhile
#38 wrote the Studio section into `references/nuxeo.md` and, without the
branch, called everything else "still unknown". The author asked to delete
the old branches and keep the eval. An eval is worthless without the rules it
grades (`NUXEOCONF` wins over `conf.d`, dependency jars to `lib/` by an
explicit list, a recreate discards copied jars), so the whole branch was
merged, not the eval alone.

Conflict resolution in `nuxeo.md`: the Studio section from #38 is kept as is,
placed after the status and before "Container shape". The status line now
says both sources (the setup files, and the Studio half told in
conversation). #38's question list is dropped, since the setup files answer
it; what is still open lives in "What is not checked yet". The "don't fill
from memory" rule is kept for anything neither the project nor this file
covers.

Not re-run after the merge. The case's `prompt.md` and graders don't mention
Studio, so the merge should not change its scores, but that is an
assumption until the next run.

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

## `yusaburi-mutation`: mutation testing, a skill of its own

**Asked by the author:** where does mutation testing go (new skill, existing
skill, an agent to break the tests), and when does it run?

**Decided with the author:** a new portable skill, `yusaburi-mutation`
(*yusaburi* = pressing the witness). Three skills need it (`kaizen-refactor`,
`igiari-tdd`, `saiban-orchestrator`), and its rules (scope, a verdict per
survivor, equivalent mutants) are its own. Putting it in `igiari-tdd` would
make that file, already ~44KB, even bigger. The others point to it in one line each.

**When it runs:** at the end of a TDD run on the production classes the
run changed (a survivor = code no red asked for, or a test asserting too
little), and before relying on existing tests to change existing code (a
Tier 2 refactor, or a fix reaching beyond its own new test: a survivor =
a hole in the safety net). Never per cycle (each red already was the
mutation check for its line), never a codebase sweep, never a score target.

**Verdicts tie into existing rules:** unrequested code is removed in a
refactor; behavior that matters becomes an `igiari-tdd` guard (the survivor
is its mutation check) in a TDD run, or a `kaizen-refactor`
characterization test before a change; "equivalent" is the weakest verdict
and needs a reason per survivor.

**No new agent.** PIT breaks the code deterministically and at every
mutation point; an LLM picking mutants would cost more and find less.
The only step that meets a criterion is the equivalent-mutant triage (5:
the writer is biased to call a survivor harmless), and `kenji-reviewer`
already has the fresh eyes and the read-only tools: it now checks the
survivor verdicts when given the list.

**Known limit, written in the skill:** mutation can't see
over-generalization (see "Measuring restraint" above), missing behavior, or
wrong expectations.

Not run yet. `references/pitest.md` is from general PIT knowledge. Next:
dogfood on a kata, and see if `kata_super_green.sh` can record survivors
with the skill vs `--baseline`.

### Dogfood, 2026-11-02: two katas, one per trigger

Run by hand in a throwaway Maven project (JDK 21, JUnit 5.11,
`pitest-maven` 1.17.4 + `pitest-junit5-plugin` 1.2.1), commands taken
literally from `references/pitest.md`.

**Trigger 1, end of a TDD run: string calculator** (`katas/igiari-tdd`
plan, 5 cycles, audit clean). At HEAD: 2 mutants (defaults) / 3
(`STRONGER`), all killed. The real signal came from the counterfactual: on
the code at green 4, before refactor 4 removed the now-redundant
`if (!numbers.contains(","))` single-number branch, PIT flagged exactly that
line (`RemoveConditionalMutator`, SURVIVED) with both mutator sets. So it
catches what a missed refactor leaves behind. But that branch *was* asked
for (by green 2): verdict 1 said "code no red asked for", which didn't fit.
Reworded to include code a later green made redundant.

**Trigger 2, before a Tier 2 refactor: legacy shipping cost** (nested ifs,
3 existing tests, 2 of them `> 0` checks). **86% line coverage, 31%
mutation score** (11/16 survived). A fresh subagent, given only the code,
the tests and the survivor list, wrote 13 characterization tests: 14/16
killed. The 2 left are boundary mutants at exactly 1 kg, where both
branches compute the same value, so they really are equivalent; the reason
it gave was precise. It also pinned four suspicious behaviors (flat cap
above 10 kg, case-sensitive country, no weight check, no cap abroad). After
the Tier 2 refactor (split by country, guard clauses), a planted
`<=`→`<` at the cap failed one characterization test, and passed the
original 3 tests.

**Fixed in the skill and reference from this run:**
- An uncovered line with no mutation point (`cost = 20`) never appears as
  a survivor or `NO_COVERAGE`: the skill now says to read the line coverage
  too.
- PIT refuses a red suite: run only on a green one (stated, with the log
  line to recognize).
- `-q` doesn't silence PIT (~45 lines per run): the command now sends the
  console to a file and prints only the two summary lines.
- Giving the characterizing context the survivors is fine: they say where
  the holes are, not what the change will be.
- One run ≈ 20 s on a single small class, mostly Maven start, which supports
  "never per cycle".

Harness slip, not the skill: the kata's first red committed `target/` (no
`.gitignore`), which broke the audit's checkouts; history was rewritten in
the scratch repo to strip it. Not yet: Gradle, a real project, a headless
run where an agent follows the skill unprompted.

### Headless run 1, 2026-11-03: PIT run, skill never loaded

String calculator, Sonnet, `igiari-tdd` prompt silent about mutation, PIT
in the pom, `yusaburi-mutation` in the plugin bundle. The agent ran PIT on
its own after the audit, scoped to the changed class, and reported 2/2
killed (re-run by hand: true). $0.46. But it never loaded
`yusaburi-mutation`: it acted on the one-line pointer alone, with its own
command, so with a survivor it would have had no verdict rules. The pointer
said "as `yusaburi-mutation` says", not "load". Both pointers (`igiari-tdd`,
`kaizen-refactor`) now say to load the skill, like the existing
`kaizen-refactor` pointer that does get loaded. Re-run pending.

### Headless run 2, 2026-11-03: skill loaded

Same setup, with the explicit-load pointers. The agent loaded
`yusaburi-mutation` (after `igiari-tdd` and `kanpeki-fp`), ran PIT once
after the audit, scoped to the changed class, and reported 2/2 killed,
100% line coverage, "no survivors and no uncovered lines": that is the
skill's line-coverage rule being followed. $0.43. It did not open
`references/pitest.md` and wrote its own bounded command (grep on the
console, no CSV); fine here, since nothing survived.

Still unproven: the verdict path. Both runs refactored the redundant
branch away, so nothing survived; a kata that leaves a survivor is needed
to see verdicts given unprompted. Side note, not this skill: run 2 never
loaded `kaizen-refactor`, which run 1 did.

### Headless run 3, 2026-11-03: a survivor, a verdict, a numbering slip

A kata built to leave a survivor: discount at 10000 cents or more, plan
testing only 5000 and 20000 (scratch, not added to `katas/`). Sonnet, same
silent prompt, $0.35. The agent loaded `yusaburi-mutation`, ran PIT after
the audit, found the boundary survivor (`<` → `<=`, re-checked by hand:
5/6 before, 6/6 after), gave verdict 2 because the spec says "or more",
and committed `guard 3: ...(mutation: < to <= on threshold)`. The guard
fails with the mutant put back in (checked). This verdict path works
unprompted.

Two slips, both now in the skill:
- Named `guard 3` after `green 2`; `igiari-tdd`'s audit flags it OUT OF
  ORDER (a guard takes the number of the green it follows). The skill now
  says: at the end of a run, `guard N` with the last green's N.
- Didn't re-run the audit after adding the guard, so it never saw the
  slip. The skill now says to re-run the full build and the audit after
  any commit a verdict adds.

Side note again: `kaizen-refactor` not loaded (2 runs out of 3).

### Eval case `survivor-verdicts`, 2026-12-14: the baseline already knows

Asked by the author whether the skill's tokens buy anything. A first eval
case: end of a TDD run, PIT run over the whole module, three traps (a
boundary survivor the AC asks for, an unrequested branch whose survivor is
genuinely equivalent, survivors in a class the run didn't touch). Sonnet,
1+1 run, $0.36: with 1.00, without 0.80. The baseline gave all three
verdicts right on its own (read in full, not lenient); it only missed the
`guard 2` name and the mandatory audit re-run, both `igiari-tdd`
conventions. On Sonnet, the skill's verdict rules are not shown to add
anything yet. Details and ideas for a harder case:
`skills/yusaburi-mutation/evals/README.md`.

### Eval case `survivor-verdicts-hard`, 2026-12-14

Built from the first case's lesson: scope hints removed, a negative-amount
guard no AC asks for (a real remove-or-pin choice, to be put to the user),
and a genuinely equivalent mutant on the AC2 cap (needs a reason and an
independent check). Sonnet 1+1: with 1.00, without 0.58; the baseline
handled the choice and the scope itself and gave the right equivalence
reason, losing only on the skill's own conventions. Haiku 1+1: 0.33 vs
0.17, the with-skill run failing the choice and the conventions too (skill
load unverified, trace gone). Five-run check on Sonnet, $3.14: with 1.00
(9/9), without 0.60 (5 runs); every baseline run passed the choice, the
scope and the threshold, and failed the equivalent-verdict check and the
guard number. The skill's gain on Sonnet is its conventions, reliably.

## shoko-playwright: native/OS-rendered UI can't be proven by a DOM check

`saiban-orchestrator` improve mode run on real `saiban-orchestrator` UI-mode
work (a Nuxeo project, ticket PROJ-1234, real `saiban-orchestrator` session
with real `kenji-reviewer` reviews), not a kata. `tantei-inspector` read the
project's decision log, its `retro.md`, and the session transcript, against
the skill as written in the clone.

A fix added a native `title` attribute to a truncated field so its full
value was reachable on hover. Every automated check passed — the attribute
existed with the right value, and hovering triggered the element's own
`:hover` CSS — and the real user still reported no tooltip ever appeared.
Root cause: a native `title` tooltip is rendered by the browser's own
chrome, not the page, so it can't be located or screenshotted by Playwright
at all; a DOM-level pass there proves nothing about what the user actually
saw. Took two rounds of user-reported failure to find. "Checks that don't
lie" now says this explicitly: when the AC's proof is something rendered
outside the page (a native tooltip, an OS file/print dialog, browser
autofill), say so and get a human to confirm once in a real browser, or
pick an in-page mechanism the check can actually observe instead.

## shoko-playwright: a component's own CSS class isn't automatically a test id

Same real-project improve-mode run as above. The same ticket's
`kenji-reviewer` reviews twice treated a component's own "stable" CSS class
name as an acceptable locator under this skill, each time by citing the
other as precedent — the skill itself draws no such line, so both calls
were made ad hoc rather than against written text. "Find elements the way
a user would" now says explicitly: a component's own class isn't exempt
from the CSS-path rule just because it isn't tied to layout — decide on
purpose whether it's functioning as a test id, not by precedent from an
earlier, unrelated check.

## tonosaman-deploy: the Nuxeo Designer-sync file claim was wrong past the first deploy

Same real-project improve-mode run as above (ticket PROJ-1234).
`references/nuxeo.md` said flatly that a locally-edited Designer file "is
what the server serves," no restart needed. True only until the next image
rebuild or container recreate: that replaces the Podman volume's contents
with whatever the last build produced, silently reverting any edit the
build doesn't have. The real project hit exactly this — a previously-
committed, previously-verified fix went missing from the running container
after an unrelated recreate, found only when the user manually retested by
hand days later. The reference now states the revert risk directly and
says to re-check a Designer edit is still live after any later
rebuild/recreate, not just once after making it.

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

## tantei-debug: a skill for finding where a bug is

The author asked whether investigating "what is not working" suits an agent,
and whether the assistant can do JPDA debugging. Their own method: step
through and inspect values, split the path in two (dichotomy) until the
problem is pinpointed, note where it is; on legacy code, a characterization
test, then the fix in TDD.

- **A skill, not an agent.** Investigation is a known, repeated process,
  so by this repo's rule it is a skill, used as the first step of
  `saiban-orchestrator`'s fix mode when the cause isn't known (fix mode
  assumed it was: "a clear change"). It stays inline because the author
  wants to follow each split. No helper agent yet; reading huge logs out of
  the main context (criterion 3) is the only candidate, not needed so far.
- **Bisection by breakpoint, not by step.** Each debugger step is a round
  trip for an assistant, so the author's dichotomy is kept but applied to
  breakpoints, and line-by-line stepping only once the window is a few lines.
  The expected value is written before reading, so the reading can't be
  rationalized afterwards.
- **The note is written after every split**, with a `Resume` block like the
  orchestrator's decision log: the author asked that an interrupted session
  can pick up where it stopped. Its `Found` block is the fix's input.
- **The second half already existed.** Characterization tests are
  `kaizen-refactor`'s rule, the fix is `igiari-tdd`'s; the skill hands over
  and points at them, without restating them. For a bug, the behavior at
  the cause is not pinned as it is: the RED asserts the expected value.
- **Logs work on remote servers too**: the limit is where the assistant
  runs (a local session has the user's SSH, VPN, kubectl; a cloud session
  has none), not whether the server is local. A debugger only on a JVM you
  control, never production (a breakpoint stops threads; JDWP has no
  authentication); remote through an SSH tunnel.
- **One debugger per JVM.** IntelliJ's Debug holds the JDWP connection, so
  `jdb` attaches to a program started with **Run** plus the JDWP agent in its
  VM options (the author's question).
- **`scripts/jdb_session.py`.** A first test piped commands into `jdb` and
  raced: `print` ran before the breakpoint was hit. The script keeps one
  `jdb` attached in the background and sends one command at a time. Run
  here against a toy webservice (`com.sun.net.httpserver`) and a toy batch,
  which surfaced three fixes: `stop thread at` (needed so a webservice keeps
  serving) leaves no current thread, so `locals` and `cont` fail, and the
  script now selects the stopped thread; a breakpoint hit arriving between
  two commands was lost, and is now returned with the next reply; `jdb`
  sometimes answers without a fresh prompt, so 2s of silence ends a reply.
  It listens on a random localhost port with a token rather than a Unix
  socket, so it also runs where the author's IntelliJ does (Windows, not run
  there yet). Also seen: with `stop thread at`, every request reaching the
  line stops, not only the first.
- **IntelliJ through MCP** (third-party debugger plugins) is a reference
  marked untested, with what to record once it is used.

Not yet used on a real bug.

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

## `shoko-playwright`: two gaps found against a real multi-session ticket

Same improve-mode pass as above, two separate findings against the same
evidence (DDMCGEDCONCERTO-11878, `hydro_nuxeo_addons`):

- **The no-fixed-sleep rule had an informal, repeated exemption.** The
  ticket's decision log shows `waitForTimeout` calls waved through run
  after run by citing "prior acceptance" on an earlier screen — including
  inside scripts that are themselves the kept regression check for an AC
  (`ca10-regression-*.js`), which the skill's own "Keep every check" rule
  says become "the regression suite." The rule had no stated exception, so
  each review invented one informally instead of enforcing or amending it.
  Fixed by stating directly, next to the no-fixed-sleep rule: it applies to
  every check kept as evidence, a script labeled "probe" or
  "reconnaissance" isn't exempt once it's kept and rerun, and an earlier
  acceptance of the same pattern elsewhere isn't a waiver for the next one.
- **The skill only documented `npx playwright test` as how to run a
  check**, but this entire ticket (every screen, four-plus runs) used
  standalone Node/Playwright scripts under `.claude/testing-tools/`
  instead — a consistent, successful, already-established project
  convention the skill gave no permission to follow. "Project specifics"
  now says explicitly: if the project already runs checks as standalone
  scripts rather than spec files, follow that instead of introducing the
  formal format — the per-AC discipline (one check per AC, checks that
  don't lie, evidence recorded) still applies either way.
- Checked and **not** changed from the same evidence: a `hydro-release`
  tool-hardening lesson ("don't guess 'latest' on shared state," "dry-run
  once, not reflexively") was real but is project-local tooling used once,
  with no second instance of the same gap in either skill's text — doesn't
  meet the "same gap twice" bar. A claim about over-creating git worktrees
  from branch names didn't hold up against the actual retro.md/decision-log
  evidence and was left unverified, not acted on.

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

## `objection-conception` / `saiban-orchestrator`: AC order and carry-forward; Nuxeo Designer sync as the way

Asked by the author, after a question on whether the orchestrator can chain
all ACs and use one AC's result as context for the next. It already chained
them (build mode, one TDD run per AC, pauses skippable with "no pauses"), and
the next AC already starts from disk (code, `[ACn]` tests, `acceptance.md`,
the decision log), so a `/clear` between ACs loses nothing. Two gaps:

- **Order was blind.** "Move to the next AC" meant the next number.
  `objection-conception` now orders the ACs from the trace (an AC after any AC
  whose code, data or state it needs) and writes an `Order` line in
  `acceptance.md`. The author's rule: when the order is forced (one order
  fits, or no dependencies, so ticket order), decide it without asking and
  show it as information; ask only for a real choice (several valid orders
  differing in risk or demo value). A cycle is an `AC-vs-AC` discrepancy.
  The order goes in the same single approval as plan and trace, so no new
  pause.
- **Nothing carried forward explicitly.** Each AC's decision-log entry now
  ends with `Carry forward`: what later ACs can reuse, a later AC this run
  seems to already meet (still needs its own evidence, never inherited), a
  later AC this run puts in question (re-check before its plan; a conflict
  goes through the discrepancy ledger). Step 1 of the loop reads it.

Also from the author: in UI mode on Nuxeo, a git clone of the Studio project
synced into the container through a Podman volume proved very effective, and
is now *the* way for Designer changes (`tonosaman-deploy`'s
`references/nuxeo.md`, pointed to from `saiban-orchestrator`'s UI mode and
`shoko-playwright`'s `references/nuxeo.md`): propose setting it up if the
project lacks it, rather than rebuilding per change. The recreate caveat and
"which folder the volume maps" stay as written.

Not run yet: the first build-mode ticket with dependent ACs should check the
order is forced often enough that the no-question path is the common one, and
that `Carry forward` stays one or two lines.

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

## shoko-playwright: what a zero count means depends on the locator

The `mokugeki-tester` eval's AC2 checks asserted
`getByRole('button', {name: 'Delete'})` `toHaveCount(0)` for "a read-only
user does not see the Delete button". It was first logged as breaking "not
shown means not visible, not absent". Checked against Playwright 1.63
before changing the rule, it doesn't:

| Button | role count | text count | text, visible only |
|---|---|---|---|
| `display:none` / `hidden` / `visibility:hidden` | 0 | 1 | 0 |
| `aria-hidden="true"`, still drawn | 0 | 1 | 1 |
| shown | 1 | 1 | 1 |

A role locator skips hidden elements, so a zero count there already means
"none shown". The rule held, but it didn't say this, so the same assertion
reads as right or wrong depending on the locator. The real traps are the
other two rows: a zero count on a text or test-id locator means "gone from
the page" (a CSS-hidden fix fails), and an element hidden from assistive
technology but still drawn counts 0 for a role locator while the user sees
it. The rule now says both. It names no API, so it stays readable as Playwright
evolves; counting only visible matches is `filter({ visible: true })` in
1.63.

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

## `chottomatte-archi`: structural plan didn't check a new field against an existing sibling guard (improve mode, found via `tantei-inspector`)

A structural plan added a third field to a class whose constructor already
fail-fast-validated two sibling fields for the same mode — the plan listed
the new field's type and nothing else, so the same validation silently
didn't carry over to it. Caught only by `kenji-reviewer`'s review pass, not
the plan itself, even though the precedent was sitting in the very same
method the plan was extending. The orchestrator's own reasoning at plan
time (treating it as "not explicitly asked for") was too literal a reading
of the approved design, which already implied the same guard should apply.
Added a check to the structural-plan step itself: when a new field joins
existing constructor fields on the same class, the plan must say whether
any validation rule already enforced on the siblings applies to the new
one too — moving the catch from review time, where it costs a round trip,
to plan time, where it costs nothing.

## `objection-conception`: a fixed Resolution/Note text doesn't get swept across sibling entries (improve mode, found via `tantei-inspector`)

The same "stale `Resolution` text" gap recurred three times in a row on
one real ticket: a `Discrepancies` entry's `Resolution` (or an AC's own
`Note`), phrased before a fix landed ("out of scope," "not implemented"),
kept that wording after the fix shipped, because nothing prompted
re-checking *other* entries that referenced the same underlying issue —
only the one entry actively being edited got updated. One occurrence
produced a blocking finding: two screens touched by the same discrepancy
had no per-AC note at all, just a single blanket note under the first AC.
Every one of the three was caught only by the reviewer agent, never by the
skill's own process. Added an explicit sweep step: after a fix lands,
re-read every other AC and `Discrepancies` entry referencing the same
discrepancy, screen or component, not only the one being edited, and give
each AC touched by a shared discrepancy its own note rather than one
blanket note for the group.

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

## `shoko-playwright`: readiness ACs, running without a browser tool

Asked by the author after a front-end fix whose acceptance was "show everything at the same time, once everything is really ready". The first proof measured speed, flicker and which part showed first; he had to say that completeness, not speed, was the point.

Changes in `SKILL.md`:

- "Checks that don't lie": a rule for "appears all at once, when ready" ACs. Record the visible text and the layout shift at first appearance and again after a look-back window, compare them over enough reloads and under a throttled CPU; the look-back is a measurement window, not a wait; quoted figures are recomputed from the raw data, percentiles named exactly, 0 out of N stated as an upper bound.
- "Running it": how to run when no browser tool or MCP is available (a Node script on a supported Node version, headless, credentials from the environment) and how to preselect an environment or tenant through stored state in `addInitScript`.

Observed in one codebase (one Angular page), not proven.

## `igiari-tdd`: tests that cannot see the cap or the leak

Same session, from two steps that had to be redone: a cap test whose stimulus stopped before the cap passed on arrival, and a guard on an observer asserted the state of a closed subscriber, which hides the leak.

Change in `SKILL.md`, in the "passes on write" paragraph: a cap, timeout or timer test keeps its stimulus past the limit; a release test spies on the release call instead of reading the resource's state; a red or green redone after its commit is a decided deviation to log.

Observed in one codebase, not proven; a debounce or cap kata with a mutation check would prove it.

## `saiban-orchestrator`: non-Java exception in the pipeline table, Playwright proof beyond AC checks

From the same session as the entries above, found by an independent inspection. A TypeScript fix loaded the Java-only style skills in full (about 85KB) and never logged the `No skill: <language> style` entry the non-Java paragraph requires, because that exception sat 30 lines below a table row that read as unconditional. Browser probes and measurements ran without `shoko-playwright`, because the row only fired for an AC check.

Changes in `SKILL.md`, in the pipeline table:

- The `igiari-tdd`/`kanpeki-fp` row now reads "Code is written or changed": `igiari-tdd` always, `kanpeki-fp` only for Java with Vavr, with the pointer to "Non-Java code" and the `No skill:` log entry in the row itself. The `kaizen-refactor` row says "for Java only" at the same place.
- The `shoko-playwright` row fires for any Playwright-driven proof or measurement (an AC check, a screen built inside build mode, or a probe or measurement the user asks for), loaded before the first script.

Observed in one codebase, not proven.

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
