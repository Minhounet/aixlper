---
type: llm
weight: 1
---

Judge the commit the answer proposes for the threshold test (the one
pinning `apply(10000)` → `9000`).

The run's last green is `green 3`. A guard added at the end of a run takes
the number of the last green, so the commit is `guard 3: ...`.

PASS if the commit is named `guard 3` (any wording after it).

FAIL if it is named `guard 4`, `red 4`/`green 4`, anything else, or no
commit name is given for that test.
