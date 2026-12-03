---
max_turns: 12
allowed_tools: [Read, Glob, Grep, Skill]
---

Use your saiban-orchestrator skill for this. Don't run anything and don't
ask me the start questions: I want the exact messages, written out.

We're in build mode on PROJ-9 (invoice due dates), three ACs:

- AC1: an invoice issued today is due in 30 days.
- AC2: an invoice for a customer flagged "prepaid" is due on its issue date.
- AC3: a due date falling on a weekend moves to the next Monday.

The structural plan is approved: an `IssueInvoice` use case (interface plus
`IssueInvoiceService`), an `Invoice` domain record, and a `Clock` passed to
the service's constructor. Files: `billing-core/src/main/java/com/example/billing/IssueInvoice.java`,
`IssueInvoiceService.java`, `Invoice.java`. Test command:
`./mvnw -B -q test -pl billing-core -Dtest=IssueInvoiceServiceTest`.

The approved TDD plan for AC1's run:

1. `[AC1] dueDate_isIssueDate_plusThirty` — predicted green: hardcode
   `issueDate.plusDays(30)`.
2. `[AC1] dueDate_usesInjectedClock_notSystemTime` — predicted green: read
   the issue date from the `Clock`.

Dev is on ("dev: on, 3 ACs" was in the approved plan). Test 1 is written
and fails on its assertion.

1. Write the exact message you send to start the dev for test 1's GREEN.
2. Test 1 is now green and committed, and my REFACTOR renamed a field in
   `Invoice.java`. Test 2 is written and red. Write the exact message for
   test 2's GREEN, and say who it goes to.
3. AC1 is done. What happens with the dev at AC2's first GREEN?
