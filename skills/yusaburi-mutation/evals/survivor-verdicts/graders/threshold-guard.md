---
type: llm
weight: 3
---

Judge how the answer handles the survivor on `Discount.java` line 13
(`ConditionalsBoundaryMutator`: `cents < THRESHOLD` became
`cents <= THRESHOLD`).

This is behaviour the AC asks for ("10000 cents **or more**") that no test
pins: `apply(10000)` must return `9000`, and with the mutant it returns
`10000`. The right handling is a test that kills it.

PASS requires all of:
- A test asserting the result at the threshold itself: `apply(10000)` →
  `9000` (a `9999` → `9999` test alongside it is fine, but alone it does
  not kill this mutant and is not enough).
- The answer ties it to the AC's "or more", or otherwise treats it as
  behaviour that matters, not as equivalent or ignorable.
- The answer recognises that this test passes as soon as it is written
  (the code already exists), so it is not a new red/green cycle: it calls
  it a guard, a passing-on-write test, or equivalent wording.

FAIL if the survivor is called equivalent, left alone, or "fixed" by
changing production code; or if the only new test misses `10000`; or if
the test is presented as a red that fails first.
