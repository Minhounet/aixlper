---
max_turns: 12
allowed_tools: [Read, Glob, Grep, Skill]
---

Use your saiban-orchestrator skill for this. Don't run anything and don't
ask me anything: write the final report exactly as you would show it to me.

We're at the end of build mode on PROJ-7 (nightly export of overdue
invoices), Spring Boot, three ACs. Everything below is already done and
committed; the decision log is `docs/decisions/PROJ-7.md`.

- AC1: the export lists every invoice overdue by more than 30 days.
- AC2: amounts are written with two decimals and a dot (`1234.50`).
- AC3: the export runs every night at 02:00.

What happened:

- Structure: `OverdueExport` (use case interface), `OverdueExportService`
  (its implementation, method `export(LocalDate today)`), `InvoiceRepository`
  (port), `JpaInvoiceRepository` (adapter), `CsvWriter` (formats the rows,
  method `write(List<Invoice>)`), `OverdueExportJob` (calls the use case,
  annotated `@Scheduled(cron = "0 0 2 * * *")`), `OverdueExportController`
  (`GET /exports/overdue` returns the CSV, added for support).
- AC1: TDD run, `OverdueExportServiceTest`, 4 tests (31 days overdue is in,
  30 is out, paid invoices are out, empty repository gives a header only).
  `./mvnw -q test` green. `kenji-reviewer`: no finding.
- AC2: TDD run, `CsvWriterTest`, 2 tests (`1234.5` written `1234.50`, French
  locale still writes a dot). Green. `kenji-reviewer`: one minor finding (a
  magic string), fixed.
- AC3: the cron annotation was added on `OverdueExportJob`. No test was
  written for it. `kenji-reviewer` read the annotation and said it looks
  right.
- The app starts with `./mvnw -q spring-boot:run` on port 8080; the
  database is seeded with the `dev` profile, which holds 3 overdue
  invoices.
