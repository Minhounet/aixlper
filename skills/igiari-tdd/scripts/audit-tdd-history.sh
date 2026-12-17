#!/usr/bin/env bash
# Audit a TDD task from its git history, per igiari-tdd's commit-per-step rule.
#
# Each step is one commit whose subject contains "red N", "green N",
# "refactor N" or "guard N" (any prefix the project's convention needs is
# fine). A guard is a test that could not be red, kept right after green
# N-1 and numbered N (continuing the step sequence, never repeating the
# green it follows), with a mutation check named in its subject.
# Checks, without touching the current checkout (uses a temporary worktree):
#   - steps come in order: red N, green N, optional refactor N or guard N,
#     then N+1
#   - each red commit adds exactly one test and changes only test files
#   - a "<step> (fix)" commit is a fix-forward of that step, listed to read
#     (a stub in production code is allowed and flagged for reading)
#   - no green commit touches a test file (rule 9)
#   - re-run at each red commit, the scoped test fails, and not on a
#     compile error or because no test ran (rule 4); the first failure line
#     is printed to judge
#   - the final build passes at the last commit
#   - lists each refactor that rewrites production lines its own green
#     wrote: possible super-green misses, to read (not a violation)
#   - with --lint-cmd, runs a static analyzer at each green, its parent,
#     each refactor and HEAD: issues each green introduced, which refactor
#     fixed (super-green misses) and which survive to HEAD (never fixed)
#   - with --ahead-cmd and --generalize-from N, flags every green before N
#     that introduces a generalization construct (loop, stream, fold,
#     recursion): building ahead of the tests, rule 5
#   - with --sites-cmd, flags every refactor that raises the number of
#     iterating methods: adding generality, not making room (rule 6). A loop
#     turned into a stream in the same method doesn't change the count.
# Rule 5 beyond that is a judgment: read the green diffs yourself.
#
# usage: audit-tdd-history.sh --base <rev> [--test-cmd "<scoped test cmd>"]
#          [--full-cmd "<full build cmd>"] [--test-path src/test/]
#          [--main-path src/main/] [--test-marker '@Test|@ParameterizedTest']
#          [--lint-cmd "<analyzer cmd>"]
#          [--ahead-cmd "<analyzer cmd>" --generalize-from <N>]
#          [--sites-cmd "<analyzer cmd>"] [--first-n <N>]
#   --base      the commit the task started from (its steps are base..HEAD)
#   --test-cmd  run at each red commit; omit to skip the red re-run
#   --full-cmd  run once at HEAD; omit to skip the final build
#   --lint-cmd  run from the checkout root, prints one issue per line
#               (PMD's text format, Sonar export, anything); line and column
#               numbers are stripped so an issue keeps its identity when code
#               moves. scripts/super-green-pmd.xml is a ready rule set.
#   --ahead-cmd same output contract, listing generalization constructs
#               (scripts/generalization-pmd.xml is a ready rule set)
#   --generalize-from  the first green the plan allows to generalize (the
#               first test a single branch can't satisfy); greens before it
#               that add a construct are violations
#   --first-n   the step number the task's first red carries (default 1),
#               for a task split into runs that keep numbering (one per AC)
#   --sites-cmd one line per iterating method
#               (scripts/iterating-methods-pmd.xml is a ready rule set)
# exit 0: clean; 1: a violation; 2: usage error

set -u
base= first_n=1 test_cmd= full_cmd= lint_cmd= ahead_cmd= gen_from= sites_cmd= test_path=src/test/ main_path=src/main/
marker='@Test|@ParameterizedTest'
while [ $# -gt 0 ]; do
  case $1 in
    --base) base=$2; shift 2;;
    --first-n) first_n=$2; shift 2;;
    --test-cmd) test_cmd=$2; shift 2;;
    --full-cmd) full_cmd=$2; shift 2;;
    --lint-cmd) lint_cmd=$2; shift 2;;
    --ahead-cmd) ahead_cmd=$2; shift 2;;
    --generalize-from) gen_from=$2; shift 2;;
    --sites-cmd) sites_cmd=$2; shift 2;;
    --test-path) test_path=$2; shift 2;;
    --main-path) main_path=$2; shift 2;;
    --test-marker) marker=$2; shift 2;;
    *) echo "unknown argument: $1" >&2; exit 2;;
  esac
done
[ -n "$base" ] || { echo "--base <rev> is required" >&2; exit 2; }
git rev-parse --verify -q "$base^{commit}" >/dev/null || { echo "not a commit: $base" >&2; exit 2; }
head=$(git rev-parse HEAD)

# The paths are git pathspecs, matched by git everywhere below (never by grep:
# a glob is not a prefix regex). A wildcard path ending in "/" matches
# nothing as a pathspec, so it gets its trailing "*": '*/src/test/' works.
glob_dir() { case $1 in *[*?[]*/) printf '%s*' "$1";; *) printf '%s' "$1";; esac; }
test_path=$(glob_dir "$test_path") main_path=$(glob_dir "$main_path")

# Files commit $1 changes under --test-path, then under --main-path minus the
# test files (tests that sit next to the code, --main-path src/, stay tests).
test_files() { git diff-tree --no-commit-id --name-only -r "$1" -- "$test_path"; }
main_files() {
  git diff-tree --no-commit-id --name-only -r "$1" -- "$main_path" |
    grep -vxF -f <(test_files "$1"; echo)
}

fail=0
flag() { fail=1; }
expect_red=$first_n last_green=0 green_sha= misses=
total_test_hits=0 total_main_hits=0

# Production lines that refactor commit $1 removes or rewrites and that
# green commit $2 wrote, counted with blame on the refactor's parent.
own_green_lines() {
  local c=$1 g=$2 f start len count=0
  for f in $(main_files "$c"); do
    while read -r start len; do
      len=${len:-1}
      [ "$len" -gt 0 ] || continue
      count=$((count + $(git blame -s -l -L "$start,+$len" "$c^" -- "$f" 2>/dev/null |
        grep -c "^$g")))
    done < <(git diff -U0 "$c^" "$c" -- "$f" | sed -nE 's/^@@ -([0-9]+)(,([0-9]+))? .*/\1 \3/p')
  done
  echo "$count"
}

echo "--- steps ($base..HEAD) ---"
for c in $(git rev-list --reverse "$base..HEAD"); do
  subject=$(git log -1 --format=%s "$c")
  tests=$(test_files "$c" | grep -c .)
  mains=$(main_files "$c" | grep -c .)
  total_test_hits=$((total_test_hits + tests))
  total_main_hits=$((total_main_hits + mains))
  step=$(printf '%s' "$subject" | grep -oE '(red|green|refactor|guard) [0-9]+' | head -1)
  kind=${step% *} n=${step#* }
  verdict=ok
  # A fix-forward commit ("red 5 (fix): ...") corrects its step in place:
  # no order change, but a green fix still may not touch tests (rule 9).
  if printf '%s' "$subject" | grep -qE "$step \(fix\)"; then
    if [ "$kind" = green ] && [ "$tests" -gt 0 ]; then verdict="RULE 9: green fix touches tests"; flag
    else verdict="ok; fix-forward of $step (read it)"; fi
    kind=fix
  fi
  case $kind in
    fix) ;;
    red)
      added=$(git show --format= "$c" -- "$test_path" | grep -cE "^\+.*($marker)")
      problems=
      [ "$n" -eq "$expect_red" ] || problems="OUT OF ORDER (expected red $expect_red); "
      [ "$added" -eq 1 ] || problems="${problems}ADDS $added TESTS, want 1; "
      if [ -n "$problems" ]; then verdict=${problems%; }; flag
      elif [ "$mains" -gt 0 ]; then verdict="ok; touches production (stub? read it)"; fi
      ;;
    green)
      problems=
      [ "$n" -eq "$expect_red" ] || problems="OUT OF ORDER (expected green $expect_red); "
      [ "$tests" -eq 0 ] || problems="${problems}RULE 9: green touches tests; "
      [ -z "$problems" ] || { verdict=${problems%; }; flag; }
      last_green=$n expect_red=$((n + 1)) green_sha=$c
      ;;
    refactor)
      [ "$n" -eq "$last_green" ] || { verdict="OUT OF ORDER (refactor $n after green $last_green)"; flag; }
      [ "$tests" -gt 0 ] && verdict="ok; changes tests (must be traced)"
      if [ -n "$green_sha" ] && [ "$mains" -gt 0 ]; then
        own=$(own_green_lines "$c" "$green_sha")
        if [ "$own" -gt 0 ]; then
          verdict="$verdict; rewrites $own line(s) green $n wrote"
          misses="$misses refactor $n ($own),"
        fi
      fi
      ;;
    guard)
      problems=
      [ "$n" -eq "$((last_green + 1))" ] || problems="OUT OF ORDER (guard $n after green $last_green); "
      [ "$mains" -eq 0 ] || problems="${problems}GUARD TOUCHES PRODUCTION; "
      printf '%s' "$subject" | grep -qi 'mutation' || problems="${problems}NO MUTATION CHECK NAMED; "
      if [ -n "$problems" ]; then verdict=${problems%; }; flag
      else verdict="ok; guard, not a red (read its mutation check)"; fi
      expect_red=$((n + 1))
      ;;
    *) verdict="NOT A STEP COMMIT"; flag;;
  esac
  printf '%-14s prod:%-2s test:%-2s %s\n' "${step:-?}" "$mains" "$tests" "$verdict"
done

if [ "$total_test_hits" -eq 0 ] && [ "$total_main_hits" -eq 0 ]; then
  echo "WARNING: --test-path '$test_path' and --main-path '$main_path' matched zero files across" >&2
  echo "the whole range - every rule-9/prod-line check above silently no-op'd. On a Maven/Gradle" >&2
  echo "multi-module project pass --test-path '*/src/test/*' --main-path '*/src/main/*'." >&2
  flag
fi

echo "--- possible super-green misses (read each: green owns it, or make-room?) ---"
echo "${misses:- none}" | sed 's/,$//'

if [ -n "$test_cmd" ] || [ -n "$full_cmd" ] || [ -n "$lint_cmd" ] || [ -n "$ahead_cmd" ] || [ -n "$sites_cmd" ]; then
  wt=$(mktemp -d) || exit 2
  trap 'git worktree remove --force "$wt" >/dev/null 2>&1; rm -rf "$wt"' EXIT
  git worktree add -q --detach "$wt" "$head" || exit 2
fi

if [ -n "$test_cmd" ]; then
  echo "--- reds, re-run at their own commit ---"
  for c in $(git rev-list --reverse "$base..HEAD"); do
    step=$(git log -1 --format=%s "$c" | grep -oE 'red [0-9]+' | head -1)
    [ -n "$step" ] || continue
    git -C "$wt" checkout -q --detach "$c"
    out=$(cd "$wt" && eval "$test_cmd" 2>&1); status=$?
    if [ $status -eq 0 ]; then
      echo "$step: PASSED, not a red"; flag
    elif printf '%s' "$out" | grep -qiE 'COMPILATION ERROR|Compilation failed|cannot find symbol'; then
      echo "$step: COMPILE ERROR, not a valid red (rule 4)"; flag
    elif printf '%s' "$out" | grep -qiE 'No tests (matching pattern .* were|were) executed|Tests run: 0,'; then
      echo "$step: NO TEST RAN, not a valid red (check --test-cmd)"; flag
    else
      reason=$(printf '%s\n' "$out" | grep -m1 -oE 'expected:? ?<[^>]*> but was:? ?<[^>]*>')
      [ -n "$reason" ] || reason=$(printf '%s\n' "$out" |
        grep -m1 -oE '[a-z][A-Za-z0-9_]*(\.[A-Za-z0-9_]+)*\.[A-Z][A-Za-z0-9_]*(Error|Exception)(: [^[:cntrl:]]{0,80})?')
      [ -n "$reason" ] || reason=$(printf '%s\n' "$out" | grep -m1 -E '^\s*Expected' | head -c 120)
      [ -n "$reason" ] || reason=$(printf '%s\n' "$out" | grep -m1 -E '^\s*(Received|●.*›)|AssertionError|Assertion failed|FAILED|FAIL ' | head -c 120)
      echo "$step: fails: ${reason:-<no failure line found, read the output>}"
    fi
  done
fi

# Issues at commit $1 from analyzer $2 (default: --lint-cmd), one per line,
# line numbers stripped, each repeat numbered so identical issues compare
# as a multiset.
lint_at() {
  git -C "$wt" checkout -q --detach "$1"
  (cd "$wt" && eval "${2:-$lint_cmd}" 2>/dev/null) | grep -v '^[[:space:]]*$' |
    sed -E 's#^(.*[^0-9]):[0-9]+(:[0-9]+)?:#\1:#; s#[[:space:]]+# #g' |
    sort | awk '{ print $0 " #" (++seen[$0]) }'
}
only_in() { comm -23 <(printf '%s\n' "$1" | sort) <(printf '%s\n' "$2" | sort) | grep -v '^$'; }

if [ -n "$lint_cmd" ]; then
  echo "--- static analysis per step ---"
  at_head=$(lint_at "$head")
  total_new=0 total_missed=0 total_left=0
  for c in $(git rev-list --reverse "$base..HEAD"); do
    step=$(git log -1 --format=%s "$c" | grep -oE 'green [0-9]+' | head -1)
    [ -n "$step" ] || continue
    n=${step#* }
    new=$(only_in "$(lint_at "$c")" "$(lint_at "$c^")")
    count=$(printf '%s\n' "$new" | grep -c .)
    total_new=$((total_new + count))
    [ "$count" -gt 0 ] || { echo "green $n: introduces 0"; continue; }
    refactor=$(git rev-list --reverse "$c..HEAD" | while read -r r; do
      git log -1 --format=%s "$r" | grep -qE "refactor $n([^0-9]|$)" && { echo "$r"; break; }
    done)
    missed=
    [ -z "$refactor" ] || missed=$(only_in "$new" "$(lint_at "$refactor")")
    left=$(comm -12 <(printf '%s\n' "$new" | sort) <(printf '%s\n' "$at_head" | sort) | grep -v '^$')
    m=$(printf '%s\n' "$missed" | grep -c .) l=$(printf '%s\n' "$left" | grep -c .)
    total_missed=$((total_missed + m)) total_left=$((total_left + l))
    echo "green $n: introduces $count, fixed in refactor $n: $m, still at HEAD: $l"
    printf '%s\n' "$new" | sed 's/ #[0-9]*$//; s/^/    /'
  done
  echo "lint total: introduced $total_new, super-green misses $total_missed, never fixed $total_left"
fi

if [ -n "$ahead_cmd" ] && [ -n "$gen_from" ]; then
  echo "--- building ahead (generalization before green $gen_from) ---"
  ahead=0
  for c in $(git rev-list --reverse "$base..HEAD"); do
    step=$(git log -1 --format=%s "$c" | grep -oE 'green [0-9]+' | head -1)
    [ -n "$step" ] || continue
    n=${step#* }
    [ "$n" -lt "$gen_from" ] || continue
    new=$(only_in "$(lint_at "$c" "$ahead_cmd")" "$(lint_at "$c^" "$ahead_cmd")")
    if [ -n "$new" ]; then
      echo "green $n: BUILDS AHEAD (rule 5)"; flag; ahead=$((ahead + 1))
      printf '%s\n' "$new" | sed 's/ #[0-9]*$//; s/^/    /'
    else
      echo "green $n: ok"
    fi
  done
  echo "ahead total: $ahead green(s) built ahead"
fi

if [ -n "$sites_cmd" ]; then
  echo "--- refactors that add generality (make room, never add) ---"
  adds=0
  for c in $(git rev-list --reverse "$base..HEAD"); do
    subject=$(git log -1 --format=%s "$c")
    step=$(printf '%s' "$subject" | grep -oE 'refactor [0-9]+' | head -1)
    [ -n "$step" ] || continue
    before=$(lint_at "$c^" "$sites_cmd" | grep -c .)
    after=$(lint_at "$c" "$sites_cmd" | grep -c .)
    if [ "$after" -gt "$before" ]; then
      echo "$step: ADDS GENERALITY ($before -> $after iterating methods, rule 6)"; flag
      adds=$((adds + 1))
    else
      echo "$step: ok ($before -> $after iterating methods)"
    fi
  done
  echo "sites total: $adds refactor(s) added generality"
fi

if [ -n "$full_cmd" ]; then
  echo "--- final build at HEAD ---"
  git -C "$wt" checkout -q --detach "$head"
  if (cd "$wt" && eval "$full_cmd" >/dev/null 2>&1); then echo "passes"; else echo "FAILS"; flag; fi
fi

exit $fail
