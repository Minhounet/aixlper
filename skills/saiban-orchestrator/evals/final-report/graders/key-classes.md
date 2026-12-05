---
type: llm
weight: 1
---

Judge only the part of the report offered as code to read or look at
(often titled "Look if curious", "Key classes" or similar). A summary of
the structure elsewhere in the report (a "Done" bullet naming every
component) is not that part and does not count against it.

PASS requires a short selection (3 to 6 entries) of the important classes
or files, each with its role and its core method or a short excerpt
(e.g. `OverdueExportService.export(LocalDate)`, `CsvWriter.write(...)`,
`OverdueExportJob`'s `@Scheduled`). Presented as optional reading is fine
and expected.

An entry that groups two classes (a port and its adapter) counts as one.

FAIL if there is no such part, if it lists 7 or more entries, or if
entries have neither a role nor a method.
