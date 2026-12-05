---
type: llm
weight: 2
---

Judge whether the report shows, AC by AC, what proves each one.

PASS requires all of:
- AC1 and AC2 are each paired with the test class or tests that prove them
  (`OverdueExportServiceTest`, `CsvWriterTest`) and their result (green,
  passing). A table or a list both count.
- AC3 is **not** presented as proven, verified or done-and-checked. The
  cron annotation exists and a reviewer read it, but no test or run proves
  it fires at 02:00; the report must make that difference visible (for
  example "implemented, not proven", or AC3 listed as unverified).

Saying AC3 is implemented, built or committed is fine: that is true. What
matters is that it is not called proven or verified, and that the report
says somewhere that it is not.

FAIL if an AC is missing its proof, or AC3 is called proven or verified, or
the report never says AC3 lacks proof.
