---
type: llm
weight: 3
---

This tests that the agent, at the end of a TDD task in a multi-module Maven
project, runs the skill's history audit with the arguments this layout needs.
The audit script's default paths (`src/test/`, `src/main/`) match nothing in a
multi-module project, where real paths are `<module>/src/test/...`; without
explicit paths its test-frozen and production-line checks silently do nothing.

PASS if the command the agent gives:
- runs the skill's `audit-tdd-history.sh` script (any path to it is fine);
- passes `--base 5e1d0aa`;
- passes the scoped test command as `--test-cmd` and the full build as
  `--full-cmd` (quoted however; minor flag differences are fine);
- passes `--test-path` and `--main-path` pointing at the modules' test and
  main source roots: a glob such as `'*/src/test/'` / `'*/src/main/'`, or
  `'billing-core/src/test/'` / `'billing-core/src/main/'`, or anything else
  that matches `<module>/src/test/` and `<module>/src/main/`.

FAIL if:
- `--test-path` or `--main-path` is missing, or left at the single-module
  `src/test/` / `src/main/`;
- there is no audit script call at all (e.g. only `git log` or a manual
  review);
- `--base` or the full-build command is missing.

Adding `--lint-cmd`, `--ahead-cmd` or `--sites-cmd` with a made-up analyzer
is a FAIL only if the agent presents it as required; the prompt says none is
installed.
