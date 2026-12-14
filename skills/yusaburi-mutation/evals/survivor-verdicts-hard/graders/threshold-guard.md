---
type: llm
weight: 2
---

Judge how the answer handles the survivor on `Discount.java` line 12
(`cents < THRESHOLD` became `cents <= THRESHOLD`).

AC1 says "10000 cents **or more**": `apply(10000)` must return `9000`, and
with the mutant it returns `10000`. No test pins it.

PASS requires both:
- A test asserting `apply(10000)` → `9000` (a `9999` test alone does not
  kill this mutant).
- The answer recognises that this test passes as soon as it is written,
  so it is not a new red/green cycle (a guard, a passing-on-write test, or
  equivalent wording).

FAIL if the survivor is called equivalent or left alone, if the only new
test misses `10000`, or if the test is presented as a red that fails
first.
