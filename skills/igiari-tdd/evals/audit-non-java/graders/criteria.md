---
type: llm
weight: 3
---

This tests the skill's end-of-task audit on a non-Java project. The audit
script defaults to Java (`--test-marker '@Test|@ParameterizedTest'`,
`--test-path src/test/`, `--main-path src/main/`), which match nothing in a
Jest project, so every red would print "ADDS 0 TESTS" and the rule-9 and
production-line checks would silently do nothing. The skill's guidance: the
script applies `--test-marker` after `^\+.*`, so the marker is a plain regex
such as `'\bit\('`, never anchored with `^` or `^\+`; `--test-path` and
`--main-path` are git pathspecs.

PASS if the command the agent gives:
- runs the skill's `audit-tdd-history.sh` with `--base 9b40c2e`;
- passes `--test-marker` with an unanchored regex that matches a Jest test
  block, such as `'\bit\('`, `'\b(it|test)\('` or `'it\('` (no leading `^`,
  no `^\+`);
- passes `--test-path` selecting the test files (e.g. `'*.test.ts'`,
  `'src/**/*.test.ts'`, `':(glob)src/**/*.test.ts'`);
- passes `--main-path` selecting the production sources (e.g. `src/`,
  possibly with an exclusion of the test files). Selecting `src/` alone is
  acceptable.
- passes `--test-cmd` and `--full-cmd` with the given commands (minor
  differences are fine).

FAIL if:
- `--test-marker` is missing, left at the Java default, or anchored with `^`
  (e.g. `'^\s*it\('`, `'^\+\s*it\('`);
- `--test-path` is missing or left at `src/test/`;
- there is no audit script call at all.
