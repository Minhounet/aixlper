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
