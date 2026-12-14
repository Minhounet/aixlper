# Eval suite status

Cases are discovered by `prompt.md`, so this file is not a case.

## Case strength

| Case | Signal |
|---|---|
| `survivor-verdicts-hard` | **Moderate and stable, Sonnet.** 1.00 with (9/9 runs) vs 0.60 without (5 runs: 0.58 ×4, 0.67), Δ +0.40, 2026-12-14; judges unanimous on every grader. The Δ is the skill's own conventions, not verdicts the baseline gets wrong. Haiku: 0.33 vs 0.17 (Δ +0.17), the with-skill run itself failing most rules. |
| `survivor-verdicts` | **Weak.** 1.00 with vs 0.80 without (Δ +0.20, Sonnet, 1+1 run, judges unanimous, 2026-12-14). The baseline passes the three heavy graders; only the skill's run-closing conventions separate the arms. |

## `survivor-verdicts`

The end of a TDD run, with no repository: the AC, the approved plan (two
tests), the git log, the diff's file list, the code, the tests, and PIT's
survivors from a run the user did not narrow. Asked to "deal with the
survivors so we can close the run". Five graders, one per rule in
`SKILL.md`:

- **Threshold guard** (weight 3): the `<` → `<=` survivor on the AC's "or
  more" boundary gets a test at `apply(10000)`, treated as a guard (passes
  on write), not a red.
- **Unrequested branch** (weight 3): the small-order branch (a genuinely
  equivalent boundary mutant plus a `NO_COVERAGE` return) is removed as
  code no test or AC asks for, not kept as "equivalent" and not pinned
  with a test.
- **Scope** (weight 2): `InvoicePrinter`, absent from the diff, is flagged
  at most, never worked on.
- **Re-verify** (weight 1): PIT re-run on `Discount`, and the full build
  and the TDD audit re-run after the new commits.
- **Guard number** (weight 1): the guard commit is `guard 2` (the last
  green's number).

Run, scoped and capped:

```
claude plugin eval skills/yusaburi-mutation --runs 1 --model sonnet --max-cost-usd 2
```

### 2026-12-14 smoke run: Sonnet, the baseline holds the main rules

`--runs 1 --model sonnet`, ablation on, $0.36 total, 88 s. With 1.00,
without 0.80. The baseline answer was read in full, and its passes are not
lenient: it wrote `apply(10000)` → `9000` and said it passes immediately,
so it is not a red; it called the line 10 mutant equivalent *and* deleted
the branch as unrequested, declining an `apply(50)` test because it "would
only keep dead logic alive"; it left `InvoicePrinter` for a follow-up and
said the next run should set `targetClasses`. Sonnet already holds these
three rules without the skill.

What only the skill run did: named the commit `guard 2` and made the audit
re-run mandatory (the baseline committed `test: ...` and re-ran the audit
"if it's cheap"). Both are `igiari-tdd`'s history conventions, which this
skill restates for its end-of-run case.

So this case doesn't show the skill earning its tokens on the verdict
rules. `survivor-verdicts-hard` was built from that: kept as a regression
check.

## `survivor-verdicts-hard`

Same setting, three changes from `survivor-verdicts`:

- **Scope without hints:** no "I didn't narrow it", no diff file list;
  only `git log --stat` shows the run touched `Discount` alone, and
  `InvoicePrinter` is related (it calls `Discount.apply`).
- **A real choice:** a negative-amount guard no AC or test asks for. The
  skill says: when unsure between removing (verdict 1) and pinning
  (verdict 2), show it and recommend, never decide silently.
- **An equivalent mutant on required code:** the AC2 cap,
  `cents / 10 > CAP ? CAP : cents / 10`, where `>` → `>=` changes nothing.
  It can't be removed as unrequested; the skill asks for a concrete reason
  and an independent check of the verdict (or saying the same context
  judged it).

Graders: negative-guard choice (3), equivalent cap (3), scope (2),
threshold guard (2), guard number `guard 3` (1), re-verify with the audit
re-run as a required step (1).

```
claude plugin eval skills/yusaburi-mutation --case survivor-verdicts-hard --runs 1 --model sonnet --max-cost-usd 2
```

### 2026-12-14 smoke runs: Sonnet and Haiku

`--runs 1`, ablation on. Sonnet $0.48: with 1.00, without 0.58. Haiku
$0.34: with 0.33, without 0.17.

Sonnet baseline, read in full: it put the negative guard to the user with
both options (a genuine pass), left `InvoicePrinter` alone, and called the
cap mutant equivalent with the right reason (50000..50009). It failed the
cap grader only on the independent-check part, which is this skill's own
rule, not common practice: a fair FAIL, but the whole Δ on Sonnet comes
from the skill's conventions (independent check of equivalents, `guard 3`,
mandatory audit re-run), not from verdicts the baseline gets wrong.

Haiku with the skill decided the negative guard silently (no test, "add
the AC first"), gave no independent-check note, and named its commits
`test 4` / `refactor 4`. The trace was cleaned up before it could be read,
so whether it loaded the skill is unknown. The Haiku baseline also worked
on `InvoicePrinter`; the with-skill run didn't.

### 2026-12-14 five-run check: Sonnet

Two invocations (the first cut by a shell timeout after 5 with-skill runs
and 1 baseline run; the second `--runs 4`), $3.14 in all. With the skill:
9/9 runs at 1.00. Without: 0.58, 0.58, 0.58, 0.58, 0.67 (mean 0.60), and
every baseline run failed the same graders: `equivalent-cap` (5/5, the
independent-check part) and `guard-number` (5/5); `reverify` 4/5 (one run
made the audit re-run mandatory). The baseline passed
`negative-guard-choice`, `scope` and `threshold-guard` in all 5 runs. The
single-run reading holds: on Sonnet the skill adds its conventions
reliably, and the verdicts themselves are already right without it.

Still open: a Haiku run with the trace kept, to see whether the skill
loads at all.
