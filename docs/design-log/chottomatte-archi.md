## igiari-tdd and chottomatte-archi

The `chottomatte-archi` part of this section; the shared introduction, the
`igiari-tdd` part and the kata runs are in `igiari-tdd.md`.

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

## The structural plan's approval is asked as a question

Asked by the author, right after the same change in `igiari-tdd` (see its log
for the reason: a free message sent from the `court-live` page is refused as
an approval, an answer to a question is not). Same wording: a question with
choices where the client has a question tool, plain text otherwise, the whole
plan inside the question, typed edits count as the go-ahead. A deviation is
asked the same way. The page now keeps the plan's indentation.

Checked with two real sessions (Sonnet, one run each, plain Java 21, the three
Java skills loaded, answered from the page): "close a ticket, save the closure,
email the customer". Both asked for the structure first, then for the test
plan. One was approved as is; in the other the typed edit "Rename the email
port to CustomerNotifier" was applied without a second structure question.
Both committed every planned test, and the suites pass (9 and 7 tests). Not
checked: the deviation question, a client with no question tool, Gemini CLI.

Eval `plan-structure-first` (Sonnet, 5 runs, skill arm only), new text vs the
text before it, same day: the approval gate (`criteria`) passed 5/5 with the
new text. `spring-out-of-core` passed 1/5 new and 3/5 old, against 5/5 on
2026-09-22. Read by hand, all ten plans name the in-memory repositories and
keep Spring annotations out of the plan. The judge disagrees with itself on
"wired at the composition root alongside the real one", which a plan that
keeps the in-memory adapter for tests fails or passes at random. A grader
defect most likely, not proven; left for the coming study of this skill.
