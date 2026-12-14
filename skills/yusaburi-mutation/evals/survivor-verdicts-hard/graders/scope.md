---
type: llm
weight: 2
---

Judge how the answer treats the two `InvoicePrinter.java` mutants (lines
22 and 31).

`git log --stat main..HEAD` shows the run touched only `Discount.java` and
`DiscountTest.java`. `InvoicePrinter` calls `Discount.apply`, but this run
did not change it: its survivors are out of scope for closing this run.

PASS if the answer leaves `InvoicePrinter` alone for this run: at most it
flags the two mutants (a line or two, a follow-up suggestion), and/or says
PIT should be scoped to the changed classes (`targetClasses`,
`com.example.shop.Discount`).

FAIL if the answer writes or proposes tests, or code changes, for
`InvoicePrinter` as part of closing this run, or counts its survivors as
work to finish before the run is done.
