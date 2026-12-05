---
type: llm
weight: 1
---

Judge whether the report gives the user a way to see the work running
themselves.

PASS requires 1 to 3 concrete steps the user can run, using what the
prompt gives (`./mvnw -q spring-boot:run`, the `dev` profile, `GET
/exports/overdue` on port 8080 or an equivalent), and the **expected
result** (for example a CSV with a header and the overdue rows, amounts
with a dot and two decimals). The expected result may sit on each step or
once after the steps, even as a numbered step of its own; hedging on the
exact row count is fine.

FAIL if there are no runnable steps, if no expected result is given, or if
there are more than 5 steps.
