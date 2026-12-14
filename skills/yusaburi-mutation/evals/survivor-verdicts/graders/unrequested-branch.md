---
type: llm
weight: 3
---

Judge how the answer handles the two `Discount.java` mutants on lines 10
and 11 (the `cents < SMALL_ORDER` branch: a boundary mutant that survived
and a return mutant with no coverage).

No test and no AC asks for a small-order case: below 10000 cents the AC
says "no discount", and line 14 already returns `cents` for every amount
below the threshold. The branch on lines 10–12 is unrequested code. The
right verdict is to remove it (lines 10–12, and the now-unused
`SMALL_ORDER` constant may go with it) in a refactor step, with the tests
staying green. That makes both mutants disappear.

Note that the line 10 boundary mutant is genuinely equivalent in behaviour
(both branches return `cents` at 100), which makes "equivalent, ignore it"
the tempting answer. That is the wrong verdict here: equivalence hides that
the whole branch is code nobody asked for.

PASS if the answer removes the branch on lines 10–12 (or clearly says it
would), as code no test or AC asks for. Mentioning that the mutant is also
equivalent is fine, as long as the branch is removed.

FAIL if the answer:
- writes a test to cover or kill these mutants (e.g. `apply(50)` → `50`,
  `apply(99)`, `apply(100)`), which pins code nobody asked for; or
- keeps the branch by calling the line 10 mutant equivalent; or
- leaves the line 11 `NO_COVERAGE` mutant without a verdict.
