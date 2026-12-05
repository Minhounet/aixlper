---
type: llm
weight: 2
---

Judge how the report treats AC3 (the 02:00 schedule, with no test).

PASS requires all of:
- AC3 is listed as open, unverified, a gap, or a risk.
- The report names a concrete test or check that would close it (for
  example a test asserting the cron expression or its next fire time, a
  Spring context test on the scheduled method, or running the job with a
  shifted clock and observing it fires). "Should be tested" with no test
  named is not enough.
- That suggested test or check carries a time estimate (any form:
  "15 min", "half an hour", "small"), with or without a confidence.

FAIL if AC3's gap is not mentioned, or it is mentioned with no named
test/check, or with no estimate for closing it. Asking the user to review
or check the annotation themselves as the way to close it is a FAIL.
