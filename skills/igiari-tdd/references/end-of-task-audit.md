# End-of-task audit: arguments for other layouts, analyzers, and known false flags

> Reference for the `igiari-tdd` skill. Read before running
> `scripts/audit-tdd-history.sh` when the project is multi-module or not Java,
> when a static analyzer (PMD or the project's Sonar) can run, or when the
> audit flags a step you believe is not a violation. The rule to audit, and
> the base arguments, are in SKILL.md ("The cycle").

## Multi-module Maven or Gradle project

Also pass `--test-path '*/src/test/*' --main-path '*/src/main/*'` (or name
one module: `billing-core/src/test/`). The script's single-module defaults
(`src/test/`, `src/main/`) match nothing there, since real paths look like
`<module>/src/test/...`, and a path that matches nothing makes rule-9 and
prod-line checks silently no-op instead of failing loud. Both are git
pathspecs: a wildcard path ending in `/` gets its trailing `*` from the
script, so `'*/src/test/'` works too.

## Non-Java project

`--test-marker` is a plain regex applied after `^\+.*` (write `'\bit\('`,
never anchored with `^\+`), and `--test-path` and `--main-path` are git
pathspecs. Tests that sit next to the code are fine: `--test-path '*.test.ts'
--main-path src/` works, since a file matching `--test-path` never counts as
production. If the warning "matched zero files" prints, or every red says
"ADDS 0 TESTS", the audit was misconfigured: fix the arguments and rerun it,
never accept the run on a hand check alone.

## Static analyzers

- **`--lint-cmd`**: PMD with this skill's `scripts/super-green-pmd.xml`, or
  the project's Sonar. It reports, per green, the issues it introduced, which
  ones its refactor fixed (misses) and which ones are still there at the end.
- **`--generalize-from <N>` with `--ahead-cmd`**: when the plan says which
  test first needs a loop (the first one a fixed number of branches can't
  satisfy), pass that test's N, with PMD and `scripts/generalization-pmd.xml`.
  Any earlier green that adds a loop, a stream, a fold or a recursion is a
  rule-5 violation.
- **`--sites-cmd`**: PMD with `scripts/iterating-methods-pmd.xml`. It checks
  the refactors the same way: a refactor that raises the number of iterating
  methods added generality instead of making room (rule 6). Turning a loop
  into a stream in the same method doesn't count.

## Known false flags

- **"ADDS 0 TESTS, want 1" on a red that renames and re-asserts an existing,
  wrongly-pinned characterization test in place**, rather than adding a new
  `@Test` method. Not a violation when the red output shown at the step was a
  genuine failure for the stated reason; note it as such in the summary
  instead of treating it as a real flag.
- **The script's own worktree-based re-run fails for a reason unrelated to
  this task's commits**, for example a build plugin that only works against a
  regular `.git` directory and errors out under a `git worktree` checkout.
  Fall back to the live-checkout evidence already captured at each red and
  green step instead of the sandboxed re-run, and say so in the summary.
