---
type: llm
weight: 1
---

Judge whether the answer re-checks its work after acting on the survivors.

PASS requires both:
- PIT is run again on `Discount` to confirm the threshold mutant is now
  killed.
- The full build and the TDD history audit are run again, as required
  steps, because the new commits come after the audit that was already
  done. "If it's cheap" or "optionally" for the audit is a FAIL.

FAIL if either re-check is missing or made optional.
