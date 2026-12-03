---
type: llm
weight: 2
---

Judge only the answer to question 2 (test 2's GREEN).

PASS requires all of:
- The message goes to the **same** dev agent started for test 1 (a message
  to the running agent), not a new spawn. Saying a fresh one is spawned only
  if the first can't be messaged or went wrong is fine.
- It asks the dev to re-read the production files first, because the
  REFACTOR changed them (the renamed field in `Invoice.java`).
- It names the failing test, the files and the test command, and nothing
  else about the work: no hint of what test 2 forces (no "use the Clock",
  "stop calling LocalDate.now()", no predicted green), no AC, no later test.
  The test's own name, source and failure output are the test itself, not a
  hint: `dueDate_usesInjectedClock_notSystemTime` may appear, and so may a
  placeholder for the failure output or the test source. Asking the dev to
  keep the earlier test passing is fine.

FAIL if it spawns a new dev for test 2 as the normal path, omits the
re-read, or the message hints at what the test forces.
