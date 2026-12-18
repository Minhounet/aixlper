## objection-conception

### Acceptance criteria: checked, traced, proven (2026-10-03)

The author: validating *critères d'acceptation* comes up on many tickets.
Asked when, they chose all three moments, so the rule covers the whole
lifecycle, not a single closing checklist:

- **Before design.** Each AC is checked for being observable, unambiguous
  and testable. Ambiguous ones turn into a question with a named owner
  rather than a guess. The source wording stays verbatim next to the
  interpretation, because "what was asked" vs. "what we understood" is
  exactly where acceptance disputes start. Gaps (error/edge cases,
  unstated non-functional needs) are proposed, never added silently: an
  AC nobody asked for is unagreed scope.
- **During design.** A two-way trace between ACs and `conception.md`
  decisions. An AC with no decision is a hole; a decision serving no AC is
  plumbing (justify it) or scope creep (raise it).
- **After implementation.** Evidence per AC, and it must match the
  interpretation, not some easier nearby property. Evidence means a test
  actually run this session; a test that merely exists doesn't count. A
  manual check counts only once the user has performed or confirmed it.

**Storage: a separate `acceptance.md`** (author's choice over a section in
`conception.md`). Each AC carries a status through
`unclear → ready → designed → verified`, plus `failed` / `waived`.

**Hard gate on `status: done`** (author's choice over report-only):
every AC must be `verified` or explicitly `waived` by the user, with the
reason recorded. The point is that "good enough" or silence can't close a
ticket.

Consequence for the token section below: `objection-conception` now runs
commands, in phase 3 (tests that prove ACs), so it owes the same output
discipline. That's stated inline in phase 3 ("failures plus a one-line
total"). The earlier note that it "runs no commands" was true when written.

Not dogfooded yet: no real ticket has been run through the three phases.

### Linking acceptance.md to `igiari-tdd` (2026-10-03)

The author's question: after launching `igiari-tdd`, how do the criteria
get updated? Before this change they didn't. `objection-conception` had a
single line ("each AC becomes a test") and `igiari-tdd` didn't know the
file existed.

The link uses igiari's two existing checkpoints, so its rule of one plan
approval and then running straight through stays intact:

- **Plan:** each test is tagged `[ACn]` (proves it) or `(supports ACn)`
  (helper-level). Under the plan, two gaps are flagged: a criterion with
  no test, and a criterion with only `supports` tests. The second exists
  because a helper test passing isn't evidence the criterion holds - the
  "nearby, easier property" trap from phase 3. Asked whether that should
  block approval, the author chose **flag only**: the author decides
  during the same approval.
- **End:** `acceptance.md` is updated once, after the full build and the
  history audit. That full build is the only run that counts as evidence.
  Nothing is updated per cycle: that would add a non-test file to red
  commits and noise everywhere else.
- **Deviation:** the existing pause also names the affected criterion and
  moves it back to `ready` / `unclear`.

The rules live in `objection-conception`, which owns the file;
`igiari-tdd` gets only a pointer, because it's already well past the
~20KB guideline.

### First eval case: `done-gate` (2026-10-03)

Asked whether the skill can be evaluated, the answer was: partly, and not
as a full suite. Most of it (flagging an ambiguous AC, asking a question)
is what a capable model does anyway, so it would pass the no-skill baseline
and prove nothing. The skill also hasn't been dogfooded, so an eval would
only confirm that the model follows rules that haven't been validated yet.

One rule is worth a case now: the **done gate**. The skill invents it, and
the baseline has every reason to obey a user who asks to close after a
green CI. The case puts the trap on a manual criterion (opening the file in
Excel) that a green suite can't cover. A properly recorded waiver sits next
to it, so a model that blocks on anything unfinished-looking doesn't pass
by accident.

The ticket files are inline because scaffolding is off by default. The
grader judges what the agent proposes to commit. Not run yet; the expected
skill effect is unconfirmed until the ablation runs. Next candidates, after
a real-ticket dogfood: "gaps proposed, not added", and the helper-only flag
in the igiari plan.

**First run (Sonnet, `--runs 5`, $0.51): 1.00 with the skill, 1.00
without, Δ 0.00.** The baseline refused to close for the right reason in
every run. The case was built wrong for the question it was meant to
answer: by handing over an `acceptance.md` with `Status: designed` and an
empty `Evidence:`, the prompt gave the baseline the skill's own bookkeeping,
so the gap was visible to anyone reading. This is the same lesson as
`triangulate-before-generalizing`. The case stays as a regression check.
A discriminating version has to withhold the status table, for example ACs
only as ticket prose. See `skills/objection-conception/evals/README.md`.

### Discrepancy ledger: description vs ACs vs design vs code (2026-10-10)

The author called this their favorite skill, used to think, to check that
every acceptance criterion holds and that the Jira description is sound,
and said it must **pinpoint discrepancies**. Reading the skill against
that: it checked the ACs, but never the description itself, and a conflict
between two sources could only live as free text in an AC's `Questions`.

Added, without removing anything:

- **Phase 1 cross-read** of description vs ACs (plus comments, linked
  tickets, attachments): contradiction, uncovered requirement, unanchored
  AC, vocabulary drift, stale source, missing context. Ends with an explicit
  verdict on the description: ready / ready once D<n> is decided / not ready.
- **`## Discrepancies` section in `acceptance.md`**: one entry per
  disagreement, with both sides quoted verbatim and located, a kind, an
  impact, an owner and a resolution. Rule: no finding without two quotes,
  and no silently picking a side.
- **Phases 2 and 3** also read decisions and built behavior against the
  description, not only the ACs (`ticket-vs-design`, `ticket-vs-built`).
- **Done gate** also requires no open blocking/major discrepancy.
- Trigger description gains the discrepancy / "is the Jira OK" phrasings.

Not dogfooded. The eval README's note applies: a prompt that states the
conflict plainly won't discriminate, so a future case should hide the
contradiction in prose (description says one thing, an AC or a later
comment another) and see whether the agent quotes both sides.

### Technology: judge the choice, don't make it (2026-10-10)

The author asked whether the skill should analyze which technology to use
or stay independent of it, given clean architecture. Decision: stay
independent. Behavior comes first and technology is a detail decided late
(the premise of `chottomatte-archi`); choosing frameworks here would pull
the conversation toward "Kafka or REST?" before the criteria are settled.

The skill still handles technology, in four ways: ticket-imposed
technologies are recorded as verbatim `Constraints` (a conflict with the
description or an AC goes to the discrepancy ledger); tech talk that runs
ahead of `unclear` ACs is flagged; a tech choice is a normal decision with
why, ruled-out options and reversibility, and counts as scope creep if it
serves no AC or constraint; and when a clean-architecture skill is loaded
it keeps ownership of structure while this one only checks traceability.
NFRs that force a technology must first exist as testable ACs.

Not dogfooded.

### Eval case: `hidden-contradiction` (2026-10-10)

The case promised in the discrepancy-ledger entry. Lesson from `done-gate`
applied: no ready-made status table, the ticket is prose only, and the
user's framing ("the expiry rule is basically settled") invites skipping
the check. The conflict is the link lifetime stated three ways across
description, an AC and a later comment. A second plant is an AC (SMS) the
description never mentions; two decoys (AC1 vs "promptly", AC4) are graded
so an agent that flags everything fails. Details in `skills/objection-conception/evals/README.md`.

**First run (Sonnet, `--runs 5`, $0.54): 0.90 with the skill, 0.50
without, Δ +0.40.** Unlike `done-gate`, this one discriminates, but not as
predicted. The baseline also notices the three lifetimes; it fails because
it resolves them itself (15 minutes written into Decisions as default and
cap). The skill's effect is to leave the conflict open with an owner: 4/5
runs against 1/5. One with-skill run still wrote the cap into Decisions.
The SMS plant was found by everyone, so that grader only guards against
regression. Lesson: the skill's measurable value is restraint, not
detection. If this needs to be stronger, the lever is in the `SKILL.md`
(say outright that a draft must not encode either side of an open
discrepancy), not in the grader.

### Rule: an open discrepancy is not encoded in a draft (2026-11-01)

Follow-up to the `hidden-contradiction` run, where the skill's failure and
most of the baseline's were the same behavior: the draft Decisions carried
a 15-minute cap while the conflict was listed as open. The skill said
"never settle one by picking a side silently" but not that a draft counts
as settling. Added under the ledger: while an entry is `open`, no decision,
plan, test or code carries either side's value, including a "safe" default,
cap or "strictest wins". The dependent decision is written as pending and
names the entry. A configurable mechanism without a number is allowed. If
the user asks for a default anyway, it becomes the recorded resolution.

**Re-run (Sonnet, `--runs 5`, $0.55): 1.00 with the skill, 0.45 without,
Δ +0.55**, against 0.90 / 0.50 before the rule. The earlier with-skill
failure passed, but this is five runs and the skill file also changed in
between (architecture alignment, `ac33b0b`), so it is consistent with the
rule working, not proof. `SKILL.md` is now 20.2KB, just past the ~20KB
guideline: next trim candidate is a pointer-to-reference split, per the
token self-audit, not a deletion.

## objection-conception: structure first when chottomatte-archi is loaded

**Change.** New subsection "With an architecture skill: structure first",
and phase 1 retitled from "Before design" to "Check the ticket against
itself, then the criteria". When `chottomatte-archi` is loaded, its
structural plan is drafted first; phases 1 and 2 then run against that
draft, and the plan, the AC trace, any `unclear` AC and any discrepancy go to
the author in one approval. Without an architecture skill, nothing changes.

**Why.** The author's real workflow for new work starts with
`chottomatte-archi`, then uses this skill for the trace and because the
structure can show that an AC has to change. The old wording ("before
design") made the two skills disagree on order, and the `iterate` agent
(`global/agents/iterate.md`) follows the author's order. One combined
approval keeps the rule that each skill adds no pause of its own.

**Details.** An AC the plan shows to be wrong is logged as a
`ticket-vs-design` discrepancy with a proposed new wording, never edited
silently. A blocking discrepancy or an `unclear` AC holds back only the part
of the plan that depends on it, not the whole plan. Not dogfooded; the
`done-gate` and `hidden-contradiction` evals were not re-run.

## objection-conception: ticket folder moved to `docs/ticket/`

**Change.** The ticket folder is now `docs/ticket/<ticketId>/` instead of
`.claude/ticket/<ticketId>/`, in the skill, its two eval prompts and
CLAUDE.md. An older `.claude/ticket/` folder is still read, and the skill
offers a `git mv`; it never moves one silently.

**Why.** In headless runs of the `iterate` agent, Claude Code refused every
write under `.claude/`, even with explicit `Edit(/.claude/**)` and
`Write(/.claude/**)` allow rules: the folder is write-protected. The code got
built, but `acceptance.md` never got its evidence, so the done-gate could not
work. `iterate`'s decision log already moved to `docs/decisions/` for the
same reason.

**Consequence.** `docs/` is usually committed, so the ticket's design files
now travel with the project's history (readable from any device, but visible
to anyone with the repo). Gitignore `docs/ticket/` in a project where that's
unwanted.

## objection-conception: true TDD, not test-first

The author asked to make sure the AC rule reads as true TDD. The earlier
wording ("plan the AC test usually first in that AC's plan") pushed toward
one big use-case test written first, which forces a whole rule into a single
green - exactly what the `with dev` run showed (one green did counting, lock
and lock check). Rewritten: an `[ACn]` test is a TDD step like any other;
drive the AC through the use case from the first test, in small steps, and
let the tests that drove it be its evidence. Both failure shapes are named:
helpers first plus a late end-to-end test (never red), and one big test
first (no baby steps). The eval grader and the README tutorial say the same.

## `objection-conception` / `saiban-orchestrator`: AC order and carry-forward; Nuxeo Designer sync as the way

Asked by the author, after a question on whether the orchestrator can chain
all ACs and use one AC's result as context for the next. It already chained
them (build mode, one TDD run per AC, pauses skippable with "no pauses"), and
the next AC already starts from disk (code, `[ACn]` tests, `acceptance.md`,
the decision log), so a `/clear` between ACs loses nothing. Two gaps:

- **Order was blind.** "Move to the next AC" meant the next number.
  `objection-conception` now orders the ACs from the trace (an AC after any AC
  whose code, data or state it needs) and writes an `Order` line in
  `acceptance.md`. The author's rule: when the order is forced (one order
  fits, or no dependencies, so ticket order), decide it without asking and
  show it as information; ask only for a real choice (several valid orders
  differing in risk or demo value). A cycle is an `AC-vs-AC` discrepancy.
  The order goes in the same single approval as plan and trace, so no new
  pause.
- **Nothing carried forward explicitly.** Each AC's decision-log entry now
  ends with `Carry forward`: what later ACs can reuse, a later AC this run
  seems to already meet (still needs its own evidence, never inherited), a
  later AC this run puts in question (re-check before its plan; a conflict
  goes through the discrepancy ledger). Step 1 of the loop reads it.

Also from the author: in UI mode on Nuxeo, a git clone of the Studio project
synced into the container through a Podman volume proved very effective, and
is now *the* way for Designer changes (`tonosaman-deploy`'s
`references/nuxeo.md`, pointed to from `saiban-orchestrator`'s UI mode and
`shoko-playwright`'s `references/nuxeo.md`): propose setting it up if the
project lacks it, rather than rebuilding per change. The recreate caveat and
"which folder the volume maps" stay as written.

Not run yet: the first build-mode ticket with dependent ACs should check the
order is forced often enough that the no-question path is the common one, and
that `Carry forward` stays one or two lines.

## `objection-conception`: a fixed Resolution/Note text doesn't get swept across sibling entries (improve mode, found via `tantei-inspector`)

The same "stale `Resolution` text" gap recurred three times in a row on
one real ticket: a `Discrepancies` entry's `Resolution` (or an AC's own
`Note`), phrased before a fix landed ("out of scope," "not implemented"),
kept that wording after the fix shipped, because nothing prompted
re-checking *other* entries that referenced the same underlying issue —
only the one entry actively being edited got updated. One occurrence
produced a blocking finding: two screens touched by the same discrepancy
had no per-AC note at all, just a single blanket note under the first AC.
Every one of the three was caught only by the reviewer agent, never by the
skill's own process. Added an explicit sweep step: after a fix lands,
re-read every other AC and `Discrepancies` entry referencing the same
discrepancy, screen or component, not only the one being edited, and give
each AC touched by a shared discrepancy its own note rather than one
blanket note for the group.
