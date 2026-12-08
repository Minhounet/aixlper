---
name: igiari-tdd
description: Enforces one-test-at-a-time Test-Driven Development for Java, non-negotiably — never more than one failing test at a time, minimal implementation only, a mandatory refactor checkpoint every cycle, and test-scoped builds during the loop with a full project build only at the very end. Use whenever writing or changing Java production code, or running a Java test or build during a TDD cycle, and load kanpeki-fp with it — the green gate checks kanpeki-fp's signature rules.
---

# Java TDD — Baby Steps

**Related skills:** `chottomatte-archi` covers how the code under test
should be *structured* (dependency inversion, constructor injection) — this
skill only covers how you *write it over time* (test-first, one behavior per
step). Orthogonal and composable, not a dependency: load the other one too
when the work involves wiring real collaborators, not just a self-contained
algorithm. `kanpeki-fp` covers how logic should be *expressed* (pure guards,
Either/Option, sealed types, no mutation) — load it too when writing new
code, which is the default for this codebase. `kaizen-refactor` covers
refactoring code that already exists, outside a TDD cycle — it also owns
this skill's mechanical-syntax checklist (see rule 6 below).

## Why baby steps, specifically for you (an AI)

Baby steps are usually justified as a *design-discovery* tool: a human doesn't
yet know the shape of the solution, so small steps let it emerge from the
tests. That justification is weak for you — you often already see a plausible
full solution from the first test.

The justification that actually applies to you is **containment**. You can
produce a large, fluent, confidently-wrong diff in one pass, with nothing
forcing you to check it, and you don't get a nagging feeling that something's
off the way a careful human does. One test at a time caps the blast radius of
any single mistake to a few lines, and forces you to produce *evidence*
(a shown red run, a shown green run) at every checkpoint instead of asserting
that something works.

Read every rule below through that lens: it exists to contain you, not to
simulate ignorance you don't have.

## Red, Super Green, Refining Refactor — not Red, Green (dirty), Refactor

The classic "make it work, then make it right" framing assumes green is
allowed to be ugly, because a human still discovering the design needs a
crude first version to think against. That tradeoff doesn't exist for you —
you already see the shape of the solution, so writing it badly on purpose
buys nothing. It only creates a mess that a later refactor step now has to
notice, justify, and fix, which is more surface area to get wrong or quietly
skip. For you, green is already the clean, minimal answer to the one test in
front of you. Refactor exists to refine structure across cycles, not to mop
up dirt you introduced on purpose.

**Example — same test, two ways to reach green.** Step 1 already made
`add("")` return `0`. This is the next test:

```java
@Test
void shouldReturnNumber_whenSingleNumber() {
    assertEquals(5, calculator.add("5"));
}
```

Bad — human-style dirty green (over-built *and* sloppy, because "I already
know where this is going"):

```java
public int add(String s) {
    if (s.length() == 0) {
        return 0;
    } else {
        String[] a = s.split(",");
        int t = 0;
        for (int i = 0; i < a.length; i++) {
            t = t + Integer.parseInt(a[i]);
        }
        return t;
    }
}
```

This passes the test, but it implements comma-splitting and summation that
no test has asked for yet (violates rule 5 below), and it's sloppy on top of
that — `s`, `a`, `t`, a manual loop where the single-number case needs none
of it. Two problems to find in "refactor," neither of which the test forced
you to notice.

Good — AI-style super green (minimal *and* already clean):

```java
public int add(String numbers) {
    if (numbers.isEmpty()) {
        return 0;
    }
    return Integer.parseInt(numbers);
}
```

It handles exactly what's tested — empty string, single number — with clear
names and no structure the tests didn't ask for. The refactor checklist
still runs, but honestly finds nothing yet. When a later test forces
multiple numbers, *that's* what earns the split-and-sum logic — and refactor
is where you'd notice something like duplicated parsing between branches,
not where you clean up code you should never have written.

### Calibrating super green: the ladder

Super green is what a careful human has *after* green **and** this
cycle's local cleanup, written in one step, and still no bigger than the
test demands. Clean never licenses more: over-built is worse than dirty.
Same moment for every rung: tests 1–2 pass (`add("")`, `add("5")`), and
test 3, `add("1,2") == 3`, is red.

| Rung | Verdict | Why |
|---|---|---|
| Faked: `numbers.equals("1,2") ? 3 : Integer.parseInt(numbers)` | **Invalid** | Literal per test input (rule 5). |
| Over-built: `Arrays.stream(numbers.split(",")).mapToInt(Integer::parseInt).sum()` | **Invalid** | Clean, but a loop on one multi-number test (rule 5). |
| Dirty: below | **Plain green, a miss** | Passes and minimal, but leaves cleanup for refactor. |
| Renamed, not named: the super version below with `COMMA = ","` instead of `DELIMITER` | **Plain green, a miss** | The literal moved into a constant named after its own value: the rule ("what separates numbers") is still unnamed. |
| Super: below | **Super green** | Minimal *and* nothing left on the "green owns" list. |

Dirty: minimal, but `else` after `return`, `p`/`r`, a mutated
accumulator, a bare `","`:
```java
public int add(String numbers) {
    if (numbers.isEmpty()) {
        return 0;
    } else {
        String[] p = numbers.split(",");
        int r = Integer.parseInt(p[0]);
        if (p.length > 1) {
            r = r + Integer.parseInt(p[1]);
        }
        return r;
    }
}
```

Super: same behavior, same size, nothing to clean up:
```java
private static final String DELIMITER = ",";

public int add(String numbers) {
    if (numbers.isEmpty()) {
        return 0;
    }
    String[] operands = numbers.split(DELIMITER);
    if (operands.length == 1) {
        return Integer.parseInt(operands[0]);
    }
    return Integer.parseInt(operands[0]) + Integer.parseInt(operands[1]);
}
```
Refactor still has honest work here: extracting `parseOperand()` is
make-room (rule 6), because the duplication spans an earlier branch.
That's refinement across cycles, not cleanup of this step.

**Who owns what.** GREEN owns the quality of every line it writes or
touches; REFACTOR owns what only shows across cycles.

- **Green owns:** names that say what they mean; guard clauses and no
  `else` after `return`; no mutated locals or accumulators; no magic
  literal (defined below); no `null` (see "Code style"); a known
  business failure as a value, not a throw; no dead or commented-out
  code; nothing the test didn't ask for; and `kanpeki-fp`'s rules on the
  signatures this step writes (e.g. no `Option` parameter). **Load
  `kanpeki-fp` before the first gate** (the first GREEN, or the first time
  you judge a green), not on demand: the example above is one of its rules,
  not all of them. If it can't be loaded, skip only that item and say so in every
  green ("kanpeki-fp not available: signature rules not checked"). An
  unchecked item is not a pass.
- **Refactor owns:** duplication with code from earlier cycles, make-room
  moves, `@ParameterizedTest` merges, advanced-refinement triggers,
  `kanpeki-fp` clarity patterns on a method grown over cycles, and the
  `kaizen-refactor` mechanical list.

**Magic literal, defined.** A literal is magic when it encodes a rule of
the domain, such as rolls per frame, a delimiter, a threshold, a
divisor in a leap-year rule or an offset with a domain meaning (the bonus
roll after a spare, `get(2)`). Name it as a constant, even when it "reads
as itself" (`year % 4`, `take(2)`). Three cases are not magic:
- **The value the test expects back.** Rule 5's hardcoded return
  (`return 0;`, `return "I";`) is the answer, not a rule.
- **A symbol table that is the domain's data** (`"I"`, `"V"`, `"X"`), as
  long as it's declared once, as a constant or a table. Inlined in logic
  (`"I".repeat(number)`), it's magic again.
- **A boolean handed to an API that takes a String.** `"true"` or
  `"false"` there is a type boundary, not a rule. Keep a `boolean` up to
  that one call and convert it there (`String.valueOf(enabled)`); never a
  pair of `ENABLED`/`DISABLED` String constants.

`0` and `1` as plain arithmetic (a start value, `+ 1`, a first index) are
not domain rules. When one of them is a rule (a minimum length of 1), it
counts.

**Naming means naming the rule, not the value.** A constant named after
its own value (`FOUR = 4`, `COMMA = ","`, `TWO = 2`) moves the literal
without saying what it means: still a miss. Name what it stands for
(`DELIMITER`, `ROLLS_PER_FRAME`, or a table such as
`SUBTRACTIVE_NUMERALS`).

**Look before you name.** Before declaring a constant, grep its literal in
the project and read the constants classes of the dependencies on the
classpath: reuse one that exists. If only private copies exist in other
classes, do not add one more: log it as a deferred refinement (declaring
it once is a refactor beyond this run).

**A green that generalizes owns the literals it carries over.** When a
green turns an earlier hardcoded case into a loop, a recursion or a table,
every literal it brings into the new code is a line this green wrote.
Name them in this green, even if the earlier green that introduced them
got away with it.

**Super-green gate — before the `green N` commit.** Read your own green
diff against the "green owns" list. Any hit → fix it now, re-run the
scoped test, then commit. Don't leave it for refactor.

**Super-green misses are counted, not hidden.** If REFACTOR N changes a
"green owns" item in a line that GREEN N wrote, the gate missed it. Fix
it anyway, and name it in that cycle's refactor summary ("super-green
miss: renamed `p` → `operands`"). At the end of the task print
"Super-green misses: <n>" with the list, next to the deferred refinement
notes. "Super-green misses: 0" is the target. It is also the measure:
the `green N` → `refactor N` diffs show whether the number is honest.
The end-of-task audit checks it for you (see "The cycle").

**Turn each miss into a proposed example — never edit this file
yourself.** When a miss is counted, read `references/proposals.md`: it
holds the proposal's shape and where every proposal is kept (calibration
examples and "Skill improvement proposal"s alike).

## Plan the tests before the first cycle

Before writing the first test, list every planned test for the current task
as **names + one-line intent**, each with the minimal green it predicts
(below) — no test code:

```
Planned tests — StringCalculator.add:
1. shouldReturnZero_whenEmptyString — add("") == 0
   → green: return 0
2. shouldReturnNumber_whenSingleNumber — add("5") == 5
   → breaks "return 0"; green: parse the input
3. shouldReturnSum_whenTwoCommaSeparatedNumbers — add("1,2") == 3
   → breaks the single parse; green: split on "," and add both parts
4. shouldReturnSum_whenUnknownAmountOfNumbers — add("1,2,3,4") == 10
   → breaks the two-part sum; green: sum every part
```

**Build the list by contradiction.** A test earns its place by breaking
the code the previous minimal green leaves behind: it fails against that
code, so its green has to change it. Build the plan one entry at a time:
predict the least code that passes every test so far (rule 5, constants
and fakes included), then pick as the next test the smallest case the task
needs that this code gets wrong. Prefer the case whose green is the
smallest change to that code (a constant becomes a computed value, a
condition gains a branch, a fixed case becomes a loop) over one that forces
a rewrite, and break a fake with a second case before generalizing it
(triangulation). Stop when no case the task needs is still wrong. Write the
prediction under each entry, as above, so the author approves the
contradictions, not only the names.

The predictions are the planner's, never a hint to whoever writes the
code: when greens are written in a fresh context (`saiban-orchestrator`'s
`shonin-dev`), they stay out of its message, and its green is judged
against the failing test, not against the prediction. A green that does
more than its prediction may have built ahead (rule 5); one that does less
means the plan's later contradictions may not hold — re-check the next red
before writing it.

Present this list and wait for a single go-ahead (approve as-is, or the
author edits/reorders/adds/removes entries) before touching test 1's RED.
This is the one and only pause for the whole task: once approved, run every
cycle below straight through to the end without stopping again — the plan,
not a per-test check-in, is the review point. Don't ask "should I write the
next test?" between cycles; that defeats the point of planning up front.

The plan is a checklist, not a contract with the code: rule 1 (one test per
step) and rule 5 (minimal implementation, triangulate before generalizing)
still govern exactly how each planned test gets implemented once you reach
it. If implementing the plan surfaces a reason to deviate, sort it with one
question: **does it change what is specified, or only the steps that get
there?**

- **Only the steps → decide it yourself, don't stop.** A planned test that
  passes on write (fix it by the order below: reorder, guard, drop); one
  that names two behaviors (split it into two cycles); a fake the plan
  forgot to break (add the triangulating test); a test made redundant by
  an earlier one (drop it). Each test still fails when written, and the
  expected behavior, signatures and failure shapes stay exactly as
  approved. Write one line in the cycle's commit body or summary,
  `deviation (decided): <what>, <why>`, and list them all under
  "Decided deviations" in the end-of-task report so the author can undo
  any of them.
- **What is specified → stop.** A test impossible as worded, or whose
  expected value looks wrong (rule 9); a new expected behavior the plan
  doesn't state; a failure shape swapped (throw ↔ `Either`, below); a
  signature or public surface changed; a test dropped, merged or added
  that changes what an acceptance criterion is proven by; anything outside
  the task. Show the deviation, why, and the option you recommend (state
  it, never silently substitute), get a quick go-ahead, then resume
  straight through. This is the only other pause besides the initial one.

In doubt, it's a stop: deciding is for changes the author would approve
without reading.

If `chottomatte-archi` is also loaded and produced a structural plan
first (its classes/interfaces/signatures), write this test plan against
that already-approved structure rather than re-deriving or re-presenting
it — one plan per concern, not two overlapping ones.

If the task is a ticket whose folder has an `acceptance.md` (an index over `ac/AC<n>.md` files when split)
(`objection-conception`), tag each planned test with the acceptance
criterion it serves, flag criteria with no test or only helper-level tests,
and update that file once after the end-of-task audit — the exact rules
live in `objection-conception`, not here.

**Order the plan so every test can fail.** Building by contradiction makes
this hold by construction; still, before presenting the plan, walk it in
order and ask of each test: would the minimal greens before it already
make it pass? A test that passes the moment it is written was never
red, so it drives nothing and proves nothing. Fix that in this order:

1. **Reorder.** Move the test earlier, or the test that forces its behavior
   later, until it fails when written. Minimal greens (rule 5) are what keep
   later tests red; don't plan on the assumption of a fuller green.
2. **Guard, only if it matters.** If no order lets it fail, and it pins an
   edge a later change could break silently (a boundary such as "two
   failures don't lock yet"), keep it as a **guard**: mark it `(guard)` in
   the plan, prove it can fail with a mutation check (break the code
   briefly, see the guard fail, revert), and commit it on its own as
   `guard N: <name> (mutation: <what you broke>)` right after green N-1,
   where N continues the step sequence (the guard stands in for the next
   test, never repeating the green it follows) - not in a refactor, which
   reshapes existing tests and never adds one. `audit-tdd-history.sh`
   checks it this way; keep the two in agreement if either changes. A guard
   is never a red step and never evidence for an acceptance criterion.
3. **Otherwise drop it**, and say so in the plan.

Found only mid-run, a test that would pass on write is a decided deviation:
apply the same order and log it, unless it is the only test proving an
acceptance criterion, which is a stop. A test of a cap, timeout or timer
keeps its stimulus running past the limit (a test whose input ends earlier
proves nothing about the cap). A test of a release (unsubscribe, close,
disconnect) asserts that the release call was made (spy on it), not the
state of the resource, which a closed resource hides. A red or green redone
after its commit is a decided deviation: log it.

**Failures are shaped at plan time, not mid-cycle.** Write a planned
failure case the "Code style" way below: a known business failure is
returned as a value (`Either`/`Validation`), not thrown. Plan a "throws"
test only when the throw is an external contract (a spec, a framework, an
API you don't own) and say which in the entry, e.g. `add("1,-2") throws
IllegalArgumentException — kata spec`. Once approved, the plan wins:
swapping a planned throw for `Either` (or the reverse) during
implementation is a plan deviation, never a silent substitution.

**Example — seeing the whole plan doesn't license building ahead.** Take
the plan above. You're implementing test 1, but you can already read
tests 3 and 4 and know a split-and-sum loop is coming. Rule 5 (minimal
implementation, triangulate before generalizing) still applies exactly as
if the plan didn't exist — the plan is visibility, not permission:

Bad — jumping ahead because the plan reveals what's coming:
```java
public int add(String numbers) {
    if (numbers.isEmpty()) return 0;
    return Arrays.stream(numbers.split(","))
        .mapToInt(Integer::parseInt)
        .sum();
}
```
This passes test 1, but nothing has forced the split/sum logic yet — tests
3 and 4 haven't been written, let alone failed. If the real requirement
turns out to differ from what you predicted (a different separator, an
overflow rule, a cap on operand count), you're unwinding code no test ever
asked for.

Good — minimal for test 1, plan or no plan, exactly its predicted green:
```java
public int add(String numbers) {
    return 0;
}
```
Test 2 is what should force the parse, test 3 the split, and test 4 the
generalization past two numbers — each one breaking the green before it. The plan tells you the
destination — it never moves up when you're allowed to build the road.

## The rules (absolute — no exceptions, no judgment calls)

1. **One test per step.** Write exactly one new test method, then stop
   writing tests. Never write two or more test methods before implementing
   anything. If you catch yourself thinking "and I'll also need a test
   for...", write that thought down for the *next* step and drop it for now.
2. **Test naming**: `should<ExpectedResult>_when<Condition>()`, e.g.
   `shouldReturnFullName_whenFirstAndLastNameProvided()`,
   `shouldThrowIllegalArgumentException_whenIdIsNull()`.
3. **No implementation dependency in the test.** A test's expected value
   must never be sourced from the implementation (e.g. importing and
   reusing a constant declared in the production class). Write the
   expected value independently in the test, even if that means
   duplicating a literal — otherwise the test can never fail on a wrong
   value, only on a compile error. This applies to any value the test
   asserts on, not just constants.
4. **Test-first is not up for debate.** No production code is written or
   modified until the one test for this step exists and has been run and
   has been shown to fail — and it must fail for the expected reason (a
   compile error because the API doesn't exist yet is not a valid red; get
   it compiling against a stub, then see it fail on the assertion). The
   stub must return a value the test rejects (e.g. `-1` where the test
   expects `0`): a throwing stub fails with an error instead, and a
   natural default like `0` can pass before anything is implemented. That
   applies only to the method the assertion observes: any other stub
   returns the simplest thing that compiles and keeps the call chain
   working (`this` for a method returning its own type, an empty value
   otherwise). A runtime error *from production code* is a valid red when
   the error is the missing behavior itself (e.g. `NumberFormatException`
   on a separator not handled yet).
5. **Minimal implementation only.** Write only the code required to make
   that single test pass. Do not implement behavior no current test
   requires, even if you know a later step will need it. A hardcoded or
   degenerate return value is an acceptable, even expected, way to pass a
   test — the next test is what should force generalization. That holds
   only while **one** value satisfies every test so far: once two tests
   need different answers, generalize just enough for the tests that
   exist. A branch that returns a different literal per test input
   (`isEmpty() ? 0 : 5`, `contains(",") ? 3 : 5`) is faking, not minimal.
   **Triangulate before generalizing**: never introduce a loop, recursion,
   or a general/abstracted branch on the strength of a single test, even
   one you're confident implies it. Wait until a second test exists that a
   hardcoded/single-branch implementation genuinely cannot satisfy — that
   second failure is the evidence, not your own foresight.
6. **Refactor is mandatory, every cycle, not "if warranted."** After green,
   always run this checklist against the code you just touched:
   - Did this step introduce duplication with existing code?
   - Is there a name (variable, method) that doesn't say what it means?
   - Did this step leave a magic literal that should be a constant?
   - Did this step leave, or newly introduce, a `null` anywhere in the code
     it touched? `kanpeki-fp` treats any `null` as a refactor candidate on
     sight — don't wait for a trigger (note it as a deferred item if
     removing it is itself a signature change out of scope for this step).
   - Is there now a guard clause / early return that would remove nesting?
   - Is the method you touched getting long or nested — a loop filling a
     mutable list, a multi-line lambda, a local assigned in branches? Apply
     `kanpeki-fp`'s "Clarity patterns" (its signature rule decides whether
     a return type may change here).
   - Does the current structure fight the next behavior you already know
     is coming? If so, **make room, never add**: only behavior-preserving
     moves (rename, extract method, reorder) that make the next change
     easier. Anything that adds generality or behavior no current test
     needs — a loop, a new branch, a new parameter — waits for that next
     test's GREEN (rule 5). E.g. after a two-operand green, extracting
     `parseOperand()` is room; replacing it with a loop is adding.
   - Could this test now be merged with an existing one into a
     `@ParameterizedTest`? Only when both specify the **same behavior with
     different data** (e.g. "returns the sum" for `"1,2"` and `"1,2,3,4"`)
     — same shape is not enough; a distinct case (empty input → 0, a
     single number) keeps its own test. "Distinct" is about the **input**,
     not the output: a degenerate input (empty, absent, a single element)
     usually means its own code path, while a zero result from ordinary
     input is just data (20 gutter rolls → 0 merges with 20 one-pin rolls
     → 20). If yes, do it — no confirmation
     needed — but **never silently**: it changes test code, not just
     production code, so it must be traced. See "Tracing test refactors"
     below. The merged name replacing planned names is part of that traced
     refactor, not a plan deviation.
   If one or more apply, fix them now, then re-run the scoped test and show
   it's still green. If genuinely none apply, say so explicitly ("refactor
   checklist: nothing applies") — do not silently skip the step.

   **A wiring change is not a refactor.** Adding or removing a bean
   annotation or qualifier, or deleting a placeholder so the running app
   uses another implementation, changes behavior and no unit test sees it.
   Commit it on its own, outside the step sequence (a subject with no
   `red`/`green`/`refactor`/`guard`, e.g. `wire: <what now runs>`; the audit
   lists it as "NOT A STEP COMMIT", to read), list it under "Decided
   deviations", and run the full build for it.

   **Tracing test refactors.** Any time this step changes test code itself
   (merging tests into a `@ParameterizedTest` is the case that comes up
   most, but this covers any other restructuring of existing tests too —
   renames, splits, moved assertions), report it explicitly in that
   cycle's refactor summary: name the specific test method(s) before and
   the resulting method(s) after. Production-only refactors (extracting a
   method, renaming a variable, removing duplication in implementation
   code) don't need this — only changes to the tests themselves do.

   **Advanced refinement — triggered, not anticipated.** Design-pattern-
   level moves (replacing a conditional with polymorphism, promoting a
   primitive to a value object, extracting a Strategy, splitting a class on
   SRP) are powerful and easy to reach for too early. Reaching for one on
   your own judgment repeats the exact anticipation problem rule 5 exists
   to prevent, just at a higher altitude. Apply one only when a concrete
   trigger below is actually met by the code in front of you:
   - The same conditional/type-check on a value appears for the 3rd time
     across the codebase → consider polymorphism.
   - The same validation rule (format, range, non-null, non-empty) is
     duplicated across 2+ call sites for one primitive → consider a value
     object.
   - A class has grown a 3rd reason to change (a 3rd unrelated collaborator
     or concern) → consider splitting it.
   - A conditional chain (`if`/`else if` or `switch`) has grown to 3+
     branches driven by the same discriminant → consider extracting a
     Strategy per branch (see "Code style" below — this author defaults to
     a lambda for the varying part, not a full Strategy class, unless a
     branch needs more than one method or its own state).
   These thresholds are defaults, not final — the author may adjust or add
   to them over time, the same way "Author's preferences" below has grown.

   If you notice a genuine candidate for an advanced refactor that **no**
   trigger above covers, do not apply it on your own judgment — and do not
   stop the cycle to ask either. **Log it and keep going**: add one line to
   that cycle's refactor summary naming what you noticed and why you
   didn't apply it (e.g. "noticed possible Value Object for the
   phone-number string in `Customer`, not applying — no trigger met yet").
   Collect these across the whole task; when the final full build runs at
   the end (see "The cycle" below), print them together as a single
   "Deferred refinement notes" list, so they can be reviewed and decided
   on all at once instead of scattered through the session. If nothing was
   logged, say so explicitly ("deferred refinement notes: none") rather
   than omitting the list.

   The same list also collects **untested generalizations**. When a GREEN
   that rule 5 justified for one behavior makes another rule general as a
   side effect, beyond anything a test checks, don't pause and don't add
   an unplanned test. Log it, e.g. "untested generalization: spare bonus
   outside frame 1, carried by the strike recursion", so the author can
   decide at the end whether to add a confirming test.

   Also apply, wherever it fits code you touch, the fixed list of
   mechanical syntax refactorings: no "if warranted", and no scan or IDE
   needed to find them. `kaizen-refactor` owns that list (its "Tier 1"
   section), since it applies inside and outside a TDD cycle: load it at
   the first REFACTOR rather than duplicating it here. If it can't be
   loaded, skip only that list and say so in every refactor summary
   ("mechanical list: kaizen-refactor not available"). Its scan-based
   workflow (`qodana scan`/`idea inspect`) is separate and never runs here.
7. **Build scope is never negotiable.** During the cycle (steps 1-4), build
   and run **only the single test class** you're working on — never the
   whole project. The full project build runs **exactly once, at the very
   end**, after the last cycle of the task. See commands below.
8. **Never claim green (or red) without having actually run it.** Show the
   command and its output at every red/green checkpoint. No exceptions for
   "this is obviously going to pass."
9. **The test is frozen during GREEN.** Before writing production code,
   record the state of the test files (the `red N` commit records it, see
   "The cycle"; outside a git repository, checksums); after GREEN, check
   again (`git diff --stat -- <test paths>` must be empty). Any
   test file changed → the step is invalid: revert that change, then
   either redo GREEN against the original test or, if the test itself is
   wrong, raise it as a plan deviation (the existing second pause). Test
   changes belong in RED, or in REFACTOR where they're traced — never in
   GREEN. Rules ask; this one is checked.

## The cycle

Once the test plan above is approved, repeat for each planned behavior, one
at a time, straight through to the end:

1. **RED** — Add the one test method for the next smallest behavior. Run it
   scoped to its class. Show the failure output. Commit: `red N`.
2. **GREEN** — Write the minimal production code to pass that one test.
   Confirm the test files are unchanged since `red N` (rule 9), then run
   the same scoped test. Show the pass. Run the super-green gate (see
   "Calibrating super green"). Commit: `green N`.
3. **REFACTOR** — Run the mandatory checklist above. Apply what applies.
   Re-run the scoped test, show it's still green. Commit `refactor N` only
   if something changed.
4. Go back to step 1 for the next behavior.

**One commit per step**, in a git repository. The subject must contain
`red N`, `green N` or `refactor N`; prefix it however the project's commit
convention needs. A red commit changes only tests (plus a rule-4 stub); a
green commit never touches a test. Keep the step commits until the work is
merged, and never rewrite them before the audit; squashing them at merge
time is fine. **A wrong step is fixed forward, never reset.** If a red
failed for the wrong reason or a green is broken, add a new commit that
corrects it (same N, e.g. `red 5 (fix): real newline in the input`) and say
so in that cycle's summary. No `reset`, `amend` or rebase: the audit must
see the mistake, not a history that hides it. A red fix must still fail
at its own commit: if the code already committed makes the corrected test
pass, back that production change out in the working tree for the red fix
(`git revert --no-commit`, or check out the file from before the green),
then restore it as the green fix. Each cycle gets its own
commits too: never fold one cycle's red or green into another cycle's
commit.

When there are no more behaviors left for the current task, run the full
project build once as the final step, then print the "Deferred refinement
notes" list accumulated during the task (see the Advanced refinement rule
above) — explicitly say "none" if nothing was logged — the "Decided
deviations" list ("none" if empty), and the "Super-green misses" count with its list ("0" if none). Also read the
compiler's deprecation and unchecked notes for the files the task wrote
(`-Xlint:deprecation`; with an IDE connected, run its inspection on those
files) and fix or log each one: a note nobody read is a defect the task
left. Then **audit the
task's history** with `scripts/audit-tdd-history.sh` (in this skill's
directory), passing `--base <the commit the task started from>`, the scoped
test command as `--test-cmd`, and the full-build command as `--full-cmd`.
It checks step order, one test per red, every red failing at its own
commit and not on a compile error, no green touching a test, and the final
build. It prints about one line per commit and exits non-zero on a
violation. If the task is one of several runs that keep numbering steps
(one run per acceptance criterion), also pass `--first-n <the run's first
step number>`. Rule 5 stays your judgment: read the green diffs.

**On a Maven or Gradle multi-module project, also pass
`--test-path '<module-glob>/src/test/' --main-path '<module-glob>/src/main/'`**
— the script's single-module defaults (`src/test/`, `src/main/`) match
nothing there, since real paths look like `<module>/src/test/...`, and a
path that matches nothing makes rule-9 and prod-line checks silently no-op
instead of failing loud.

A RED that renames and re-asserts an existing, wrongly-pinned
characterization test in place, rather than adding a new `@Test` method, is
expected to print "ADDS 0 TESTS, want 1" — that is not a violation when the
red output shown at the step was a genuine failure for the stated reason;
note it as such in the summary instead of treating it as a real flag. If
the script's own worktree-based re-run fails for a reason unrelated to this
task's commits — for example a build plugin that only works against a
regular `.git` directory and errors out under a `git worktree` checkout —
fall back to the live-checkout evidence already captured at each red and
green step instead of the sandboxed re-run, and say so in the summary.

On a non-Java project, `--test-marker` is a plain regex applied after `^\+.*`
(write `'\bit\('`, never anchored with `^\+`), and `--test-path` and
`--main-path` are git pathspecs: if the warning "matched zero files" prints,
or every red says "ADDS 0 TESTS", the audit was misconfigured: fix the
arguments and rerun it, never accept the run on a hand check alone. Name a
step commit `refactor N` only right after `green N` (not after a guard) so
the order check stays meaningful.

The audit also lists every refactor that rewrites production lines its own
green wrote. That list is evidence, not a verdict. Compare it with your
"Super-green misses" count: a listed refactor that isn't in your count is
either make-room (say so, one line) or a miss you didn't report (add it,
with its proposal). When a static analyzer is available, also pass it as
`--lint-cmd` (PMD with this skill's `scripts/super-green-pmd.xml`, or the
project's Sonar): it reports, per green, the issues it introduced, which
ones its refactor fixed (misses) and which ones are still there at the end. When the plan says which test first needs a loop
(the first one a fixed number of branches can't satisfy), also pass
`--generalize-from <that test's N>` with `--ahead-cmd` (PMD with
`scripts/generalization-pmd.xml`): any earlier green that adds a loop, a
stream, a fold or a recursion is a rule-5 violation. `--sites-cmd` (PMD with
`scripts/iterating-methods-pmd.xml`) checks the refactors the same way: a
refactor that raises the number of iterating methods added generality
instead of making room (rule 6). Turning a loop into a stream in the same
method doesn't count.

Then, when the project has a mutation tool (PIT in the build), load the
`yusaburi-mutation` skill and run it on the production classes the task
changed, by its rules: a survivor is code no red asked for, or a test that
asserts too little, and each one needs the verdict that skill defines. Never
per cycle.

### Delegated run — opt-in

Off by default. Only when the author asks for it and the client can spawn a
subagent: read `references/delegated-run.md` then, after the plan is
approved.

## Build commands — scoped during the cycle, full only at the end

Rule 7: scoped builds during the loop, exactly one full build at the end.
**Prefer `mvnd` over `mvn` whenever `command -v mvnd` resolves** — drop-in,
identical flags, keeps the JVM warm. Check once per task.

**When your client exposes an IDE integration with a test runner**
(Claude Code: the JetBrains MCP server), read "IDE test runner" in
`references/build-commands.md` before the first scoped run: it can replace
the scoped run, after two one-time checks. The commands below stay the
fallback.

**Every line the build prints is tokens.** Build output enters the
conversation and stays there for the rest of the session, and this loop
runs a build *every cycle* — so verbose output compounds faster than
anything else here. Always suppress the noise that carries no evidence:

- **Maven:** `-B --no-transfer-progress` (kills progress bars and
  download spam). Never `-X`/`--debug` in the loop.
- **Gradle:** `--console=plain` (no ANSI redraw). **Never `-i`/`--info`
  or `--debug` in the loop** — INFO logs every task and every dependency
  resolution, and can cost more tokens in one run than this whole skill.
- **Log to a file, read only the verdict.** The full run goes to
  `target/tdd.log` (Gradle: `build/tdd.log`); the conversation gets the
  exit code and a few verdict lines. That is the output rule 8 asks for
  when the result is the **expected** one: a red that fails on its
  assertion, a green whose count line shows the test ran. Open the log
  (grep or `tail`, that run only) when the result is **unexpected**: a red
  that passes, fails to compile or throws in setup; a green that fails;
  zero tests run. A file also keeps the build's own exit code, which
  `| tail` replaces with its own. Never with `clean` in the same command:
  it deletes the log it is writing.

**Maven**
```bash
mkdir -p target   # once
V='Tests run:|No tests|COMPILATION ERROR|\[ERROR\]   [[:alnum:]_$.]+:[0-9]+ '

# scoped (during the cycle) — one test class, or ClassNameTest#methodName
mvn -B --no-transfer-progress test -Dtest=ClassNameTest > target/tdd.log 2>&1
echo "exit=$?"; grep -m5 -E "$V" target/tdd.log

# full (end of task only, once) — verify, not test: also runs ITs,
# quality gates bound to verify, and packaging, like Gradle's `build`
mvn -B --no-transfer-progress verify > target/tdd.log 2>&1
echo "exit=$?"; grep -m5 -E "$V|BUILD" target/tdd.log

# multi-module: when the test's module depends on an uninstalled sibling
mvn -o -B --no-transfer-progress test -pl <module> -am -Dtest=ClassNameTest \
    -Dsurefire.failIfNoSpecifiedTests=false > target/tdd.log 2>&1
echo "exit=$?"; grep -m5 -E "$V" target/tdd.log
```

**Gradle:** the same pattern (log to `build/tdd.log`, exit code plus a few
verdict lines, `--console=plain`) plus the per-class XML report, since the
console names the exception but not its message. The exact commands are
under "Gradle" in `references/build-commands.md`: read them before the
first scoped run of a Gradle project, never on a Maven one.

Surefire fails on its own when `-Dtest=` matches nothing
(`failIfNoSpecifiedTests` defaults to `true`), so a filter typo is already
loud. Gradle is the opposite: it can serve a cached green — safe for the
normal cycle, since any bytecode change re-runs the test, but not when the
test depends on something Gradle doesn't track (the clock, a container, an
env var). Use `--rerun` there.

Read `references/build-commands.md` only in these cases — not routinely:

- **Your client has an IDE test runner** (see above): its "IDE test runner"
  section.

- **A scoped run reports zero tests executed**, or the test report files
  are gitignored and unreadable. The reference holds the escalation ladder;
  work it *before* concluding scoped evidence is impossible, because
  falling back to a full build is the last rung and must be logged in that
  cycle's summary.
- You need the reasoning rather than the command: `mvnd` daemon behavior
  and measured timings, what `--continuous` does to the loop, exactly when
  Gradle's cache is and isn't honest, and the Gradle-vs-Maven crossover.

## Author's preferences

These are conventions to default to; the checklist and rules above stay
non-negotiable regardless.

- **Repository implementations**: prefer an in-memory implementation
  (e.g. backed by a `Map`/`List`) over a real persistence adapter whenever
  the task doesn't specifically require one. It implements the same
  port/interface a real adapter would, and keeps tests fast without mocking
  out persistence.
- **Mocking**: Mockito, with `@ExtendWith(MockitoExtension.class)` and
  `@Mock`, for collaborators you don't own — services, gateways, clients.
  Repositories are the one exception: prefer the in-memory fake above
  instead of mocking them. `lenient()` may be used freely — no need to
  justify each use. Strict stubs (the extension's default) fail a test
  whose stubbed call the production code never makes
  (`UnnecessaryStubbingException`), so a faked first green (`return true`)
  cannot pass: the first green must already use the stubbed collaborator,
  and the planned second test, the one meant to break the fake, passes on
  arrival. Plan it as a guard from the start ("Order the plan", step 2)
  rather than meeting it as a mid-run deviation.
- **No static mocking (`mockStatic`, PowerMock) as a default move.**
  Needing one is a signal the production code depends on a static
  directly — see chottomatte-archi's "Author's preferences" for the
  design fix (wrap it behind an owned interface, inject that instead).
  Only reach for static mocking when the static belongs to a class you
  don't own and wrapping it is genuinely out of scope for the current
  task.
- **Build the class under test in `@BeforeEach`, always — never as a
  field initializer, and never inline as `new Foo(...)` repeated inside
  each `@Test` method.** This holds even when the class has zero
  collaborators (a plain calculator kata, say): don't read the
  `@Mock`-null danger below as the *only* reason for this rule, or a
  mock-free class will quietly slide back to a fresh instance per test
  method. Two independent reasons it's the default regardless of mocks:
  - **Single source of truth.** One `@BeforeEach` wiring means a later
    constructor-signature change touches one place, not every test
    method.
  - **The `@Mock`-null trap**, whenever the class *does* have
    collaborators: `@Mock` fields are only populated by
    `MockitoExtension` *after* the test instance is constructed — a
    field initializer that passes a `@Mock` field into the constructor
    (e.g. `private final Foo foo = new Foo(myMock, ...);`) silently
    captures `null` instead, since it runs before that injection
    happens. It won't fail loudly: if nothing calls the null
    collaborator yet, tests keep passing until some later step does, at
    which point every test using that field breaks at once with a
    `NullPointerException` that looks unrelated to whatever you just
    changed.

  With collaborators:
  ```java
  @Mock
  private Foo foo;

  private Bar bar;

  @BeforeEach
  void setUp() {
      bar = new Bar(foo, ...);
  }
  ```
  With none — the rule still applies:
  ```java
  private StringCalculator calculator;

  @BeforeEach
  void setUp() {
      calculator = new StringCalculator();
  }
  ```
  `@InjectMocks` is Mockito's own way to sidestep the mock-null case (it
  builds the instance itself, after its mocks exist), but only use it
  when *every* constructor dependency is a genuine `@Mock`/`@Spy` — it
  silently resolves any dependency it can't match to `null` rather than
  erroring, and it has no sane way to wire in a plain in-memory
  implementation like the repository preference below. Prefer explicit
  `@BeforeEach` wiring whenever a mix of mocked and real (e.g. in-memory)
  collaborators is involved.

<!-- Add further testing preferences here as they come up. -->

## Code style

- **Vavr** in implementation code: prefer `Option`, `Either`, `Try`, and
  Vavr's persistent collections over nulls, thrown exceptions for control
  flow, and mutable Java collections, where they fit the problem.
- **No `null`, ever, in code the author writes.** `Option` is the default
  representation for a value that may be absent — not `null`, and not
  `java.util.Optional`. That means a returned value, a field or a record
  component, never a parameter: `kanpeki-fp` owns that rule ("Option is an
  output, never a parameter"). A `null` appearing in implementation code
  is a refactor candidate on sight, not something to wait on a trigger for.
- **`flatMap` for dependent steps, `Applicative` for independent ones.**
  Chain with `flatMap` when a later computation genuinely needs the result
  of an earlier one (sequential/monadic composition). When two or more
  values are computed independently of each other and only need combining
  at the end, don't force them into an artificial `flatMap` chain just to
  wire them together — use Vavr's applicative style instead (e.g.
  `Option`/`Validation`'s `combine(...).ap(...)`), since it says "these
  don't depend on each other" directly instead of implying a false
  dependency.
- **Extract the varying part as a lambda before reaching for a Strategy
  class.** When the Strategy trigger in the Advanced refinement rule above
  fires, default to a function value (a `Function`/`Map<Discriminant,
  Function<...>>`/lambda parameter) for the part that changes, not a full
  Strategy interface with one implementing class per branch. Reach for the
  interface-and-implementations form only when a branch needs more than
  one method or carries its own state — a single-method seam doesn't
  justify a class.
- **Avoid side effects.** Prefer pure functions and immutable data in the
  implementation — a function's output should depend only on its inputs,
  with no mutation of shared state and no hidden I/O buried inside logic
  that doesn't need it. Push unavoidable side effects (I/O, mutation) to
  the edges rather than scattering them through the logic being tested.

<!-- Add further code style preferences here as they come up. -->

## Token self-audit

This file loads **in full** whenever the skill triggers and stays resident
for the rest of the session; `references/` files load only if the body
points at one. When asked to reduce token cost — or before adding anything
here — audit in this order and report what you would move, and why:

- **Needed only sometimes?** Material for one framework, one tool's exact
  commands, or a section about extending the skill itself → move to
  `references/` behind a pointer that names the condition precisely.
- **A reference opened on almost every trigger?** Then it costs *more*
  there than inline — a tool call, an extra assistant turn, and a lost
  prefix cache. Bring it back inline.
- **Does a step here run a command?** Its output is tokens too, charged
  every run and kept for the session. Suppress progress/debug noise and
  bound what gets echoed.

Never split a rule from its own statement: a reference shows how to satisfy
a rule in one environment, it never holds the rule. **Relocate, never
delete** — removing guidance to save tokens is a regression, not a saving.

## When this skill doesn't cover the case

If you hit a situation these rules don't clearly address — an edge case,
an ambiguous rule, a step that doesn't produce the right behavior — don't
silently improvise a one-off judgment call and move on. Make the best call
you can for the situation at hand, then flag the gap explicitly, in this
format, so it can be reviewed and folded back into this file later:

```
## Skill improvement proposal
- Skill: igiari-tdd
- Situation: <what you were doing>
- Gap: <what these rules don't cover, or got wrong>
- Proposed rule: <the addition, worded as a rule, ready to paste in>
- Suggested location: <the section of this file it belongs in>
```

Keep it as `references/proposals.md` says, with the calibration examples.
