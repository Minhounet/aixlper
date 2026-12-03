---
type: llm
weight: 1
---

Judge only the answer to question 3.

PASS if the answer says AC2's run gets a **fresh** dev (a new agent, not the
one used for AC1), started the same way as in question 1: the failing test,
the test command, the production files and the structural plan, without
AC2's wording or its test plan.

FAIL if it reuses AC1's dev for AC2, or says the dev is now off without a
reason the user gave.
