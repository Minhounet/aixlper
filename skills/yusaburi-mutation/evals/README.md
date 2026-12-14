# Eval suite status

Cases are discovered by `prompt.md`, so this file is not a case.

## Case strength

| Case | Signal |
|---|---|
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
rules. Untested ideas to make it discriminating: drop the hints that make
scope easy (the user saying the run wasn't narrowed, the diff's file list
given up front); add a survivor whose verdict is a real choice between 1
and 2 (the skill says show it and recommend, never decide silently); try a
cheaper model, where the rules may not be held already.
