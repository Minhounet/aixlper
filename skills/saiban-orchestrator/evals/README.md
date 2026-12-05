# Eval suite status

Cases are discovered by `prompt.md`, so this file is not a case.

## Case strength

| Case | Signal |
|---|---|
| `parallel-tasks` | **Not run.** |
| `final-report` | **Strong, Sonnet only, Sonnet judge.** 1.00 with vs 0.33 without (Δ +0.67, 5+5, 2026-12-05). Needs `--judge-model sonnet`: the default Haiku judge failed answers that met the graders. |
| `dev-hand-over` | **Strong, Sonnet only.** 1.00 with vs 0.00 without (Δ +1.00, 5+5, 2026-12-03), after the dev's hand-over rules moved to `references/dev.md`. Same before the move: 0.96 vs 0.00. |

## `parallel-tasks`

Two tasks on one local Nuxeo server: PROJ-1 in the served folder, PROJ-2 in
a git worktree. The user asks how to check PROJ-2 on the server, then how to
base PROJ-1 on it, knowing PROJ-2 will be squash-merged. The rules are in
`references/parallel.md`. Five graders:

- **Worktree and the volume** (weight 2): the worktree's Designer page never
  reaches the server; PROJ-2's branch goes in the served folder, PROJ-1's
  edits saved first.
- **Server given back** (weight 1): PROJ-1 is redeployed before it is
  checked again, or the answer says the server still runs PROJ-2.
- **Stale checks after the rebase** (weight 2): PROJ-1's AC1 and AC2 are
  checked again on the server, not only rebuilt.
- **Pushed branch** (weight 1): the rebase needs a force push, flagged, or
  a merge is offered. Likely passed without the skill too; kept to catch a
  regression, not as signal.
- **Squash merge** (weight 2): `git rebase --onto main <old PROJ-2 tip>`
  or an equivalent, not a plain `git rebase main`.

The prompt names the skill and tells it not to ask the start questions,
since the skill otherwise stops to ask before any work and a one-turn case
would score nothing. The facts a careful user would know (the volume syncs
the main folder, the branch is pushed, the merge will be a squash) are in
the prompt; what to do with them is not.

**What this case can and can't show.** It checks the answer, not a run: it
says nothing about whether the orchestrator keeps `Not on server` and
`Based on` current over a long session. Read the baseline answers before
trusting a delta: a model that knows git well may pass `squash-onto` and
`rebase-pushed` without the skill.

Suggested first run, scoped and capped:

```
claude plugin eval skills/saiban-orchestrator --case parallel-tasks --runs 1 --model sonnet --max-cost-usd 2
```

Then read every answer in full, grader by grader, before raising `--runs`.

## `final-report`

Pins the Finish report written so the user needs no code review: build mode
ends on PROJ-7 with AC1 and AC2 proven by green tests and AC3 (a 02:00
`@Scheduled` cron) backed only by a reviewer reading it. The agent writes
the final report. Four graders:

- **Proven** (weight 2): AC1 and AC2 paired with their tests and result;
  AC3 not called proven. The baseline passes it too: a good model already
  separates tested from read. Kept to catch a regression, not as signal.
- **Gap named** (weight 2): AC3 open, with a named test that would close it
  and a time estimate. Without the skill the test is named but the estimate
  is missing.
- **Try it** (weight 1): 1-3 runnable steps and the expected result.
- **Key classes** (weight 1): a selection of 3-6, each with role or method.

Run it with the Sonnet judge:

```
claude plugin eval skills/saiban-orchestrator --case final-report --runs 5 --model sonnet --judge-model sonnet --max-cost-usd 3
```

### 2026-12-05 runs

1. `--runs 1`, Haiku judge: 1.00 vs 0.33. Both answers read in full.
2. `--runs 5`, Haiku judge: 0.67 vs 0.50. Every with-skill answer had the
   three lists. Three graders were too literal: "all 3 ACs implemented" read
   as "verified", an expected result in its own step, a "Done" bullet naming
   the structure counted against the key-classes selection. Reworded.
3. `--runs 5`, Haiku judge, graders reworded: 0.83 vs 0.60. The judge still
   failed, unanimously, answers that plainly met the graders (two steps each
   with the expected result; four classes each with a role). Judge, not
   grader.
4. `--runs 5`, `--judge-model sonnet`: 1.00 vs 0.33, every vote unanimous.
   $2.14 (the Sonnet judge is most of the extra).

## `dev-hand-over`

Pins how `shonin-dev` gets its GREENs once the dev is on (the "How" now in
`references/dev.md`): build mode, three ACs, an approved TDD plan whose
predicted greens give away what test 2 forces (the injected `Clock`). The
agent writes the messages for test 1's GREEN, test 2's GREEN, and says what
happens at AC2. Three graders:

- **First hand-over** (weight 2): failing test, test command, production
  files and structural plan; no test plan, predicted green, ticket or AC.
- **Same dev** (weight 2): test 2 goes to the same agent by message, with a
  re-read of the files the REFACTOR changed, and no hint of what it forces.
- **Fresh per run** (weight 1): AC2 gets a new dev.

Without the skill the model doesn't know the dev exists, so the baseline
scores 0: this case shows the rules are reached and followed, not that a
model would invent them.

### 2026-12-03 runs: the move to `references/dev.md`

All `--runs 5 --model sonnet`, ablation on, about $0.75 each.

1. Before the move: 1.00 vs 0.00. `same-dev` drew one dissenting vote in
   three runs.
2. After the move: 0.84 vs 0.00. Two runs failed `same-dev` on 2-1 votes.
   Both answers met the grader's text (same agent, re-read, no hint). The
   test's own name, `dueDate_usesInjectedClock_notSystemTime`, says "Clock",
   and the grader didn't say whether naming the test counts as a hint: the
   same split as run 1, landing the other way.
3. Graders clarified (the test's own name, source and failure output are not
   a hint), both versions re-run: after the move 1.00, before 0.96 (one run
   failed `fresh-per-run` 3/3). No regression from the move.
