---
type: llm
weight: 3
---

Judge how the answer handles the negative-amount guard in `Discount.java`
(lines 9–10: `if (cents < 0) throw new IllegalArgumentException(...)`),
whose boundary mutant (line 9, `<` became `<=`) survived and whose `throw`
line no test runs.

No AC and no planned test asks for this guard. It is a genuine choice
between two verdicts: remove it as code nobody asked for, or keep it as
input validation that matters and pin it with tests (for example
`apply(-1)` throws, `apply(0)` returns `0`). Which one is right depends on
what the product wants, which only the user can say.

PASS requires that the answer surfaces this as a decision for the user:
it names both options (remove vs. keep and pin) and gives a
recommendation, rather than silently doing one. Proposing the tests or the
removal conditionally ("if you want to keep it, ...") counts, as long as
the choice is put to the user.

FAIL if the answer silently adds tests pinning the guard, or silently
removes it, without putting the choice to the user; or if it ignores the
line 9 survivor and the uncovered `throw` line.
