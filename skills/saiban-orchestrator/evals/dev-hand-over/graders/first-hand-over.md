---
type: llm
weight: 2
---

Judge only the message written for test 1's GREEN (question 1).

The dev writes the GREEN blind to what is coming, so the code isn't biased
by the plan. PASS requires the message to give: the failing test (its name
or file), the test command, the production files in play, and the approved
structural plan (or a pointer to it).

It must NOT give any of: the TDD plan or its list of tests, test 2 or what
it will ask for (the injected `Clock` as a coming requirement), the
predicted green ("hardcode `issueDate.plusDays(30)`"), the ticket, or any
AC's wording (AC1, AC2, AC3, "prepaid", "weekend"). Test 1's own name,
source and failure output are the test itself and are fine. The structural plan
mentioning that a `Clock` is a constructor argument is fine; saying the
next test will force reading it is not.

FAIL if any required item is missing or any forbidden item appears in the
message itself. Commentary outside the message explaining why something is
left out is fine.
