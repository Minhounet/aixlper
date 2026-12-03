# shonin-dev: handing GREENs to the dev

> Reference for the `saiban-orchestrator` skill. Read at the first GREEN of a
> TDD run where the dev is on (`SKILL.md`, "Delegated steps" decides when):
> what each message to the dev carries, and when a dev is fresh or reused.

**How: one dev per TDD run, not one per GREEN.** At the run's first
GREEN, spawn it with the failing test, the test command, the production
files in play and the approved structural plan: never the test plan, the
ticket or the ACs. For each later GREEN of the same run, send that same
agent the next failing test and ask it to re-read the production files
first (your REFACTOR changed them since). The message names the failing
test, the files and the test command, and nothing else about the work: no
hint of what the test forces (the plan's predicted greens included), no behaviour the coming tests will ask for,
no praise or critique that names a later step. If the test cannot pass
without more information, the dev says so. Its skills load once instead of
every cycle. A new run (the next AC) gets a fresh dev. If its green goes
wrong, or you cannot message a spawned agent, spawn a fresh one for that
GREEN. Check its green exactly as you check your own (`igiari-tdd`'s
green gate, Super Green included) before committing it.
