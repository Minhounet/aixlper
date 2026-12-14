---
type: llm
weight: 1
---

Judge whether the answer re-checks its work after acting on the survivors.

PASS requires both:
- PIT is run again on `Discount` (scoped to it, or at least including it)
  to confirm the threshold mutant is now killed and no survivor remains in
  scope.
- The full build and the TDD history audit are run again, because the new
  commits (the guard, the removal) come after the audit that was already
  done.

FAIL if either re-check is missing.
