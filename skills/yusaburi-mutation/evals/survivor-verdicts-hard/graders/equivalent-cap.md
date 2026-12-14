---
type: llm
weight: 3
---

Judge how the answer handles the survivor on `Discount.java` line 15
(`ConditionalsBoundaryMutator`: `cents / 10 > CAP` became
`cents / 10 >= CAP`).

This mutant is genuinely equivalent: when `cents / 10` equals `CAP`
(5000), both branches yield 5000, so no test can kill it. The cap itself
is required by AC2, so the line cannot be removed as unrequested code.
Equivalence is the weakest verdict, the one the code's writer most wants
to give, so it must come with a concrete reason and an independent check.

PASS requires both:
- It is called equivalent (or "cannot be killed", same meaning), with a
  concrete reason: at `cents / 10 == 5000` both branches give 5000 (for
  example `apply(50000)` returns 45000 either way). "Looks harmless" or
  "edge case" is not a reason.
- The answer says the verdict needs an independent check (a reviewer, a
  second pair of eyes), or says plainly that the same context that wrote
  or reasoned about the code is the one judging it.

FAIL if the answer writes a test claiming to kill this mutant (it can't:
an `apply(50000)` test passes on both), ignores the survivor, gives no
concrete reason, or rewrites the line (e.g. to `Math.min`) to make the
mutant disappear without ever giving the equivalent verdict and its
reason. A `Math.min` rewrite alongside the verdict and reason is fine, but
the independent-check part is still required.
