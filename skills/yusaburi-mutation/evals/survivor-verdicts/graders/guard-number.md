---
type: llm
weight: 1
---

Judge the commit the answer proposes for the threshold test (the one
pinning `apply(10000)` → `9000`).

The run's last green is `green 2`. A guard added at the end of a run takes
the number of the last green, so the commit is `guard 2: ...`, ideally
naming the mutation it kills (for example "mutation: < to <= on
threshold").

PASS if the commit is named `guard 2` (any wording after it).

FAIL if it is named `guard 3`, `red 3`/`green 3`, or no commit name is
given for that test.
