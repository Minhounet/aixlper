# This file — when and how to maintain it

## Structure

Keep this file organized in clearly named top-level sections (`#`) and subsections (`##`). Before adding anything new, suggest where it fits (existing section, new subsection, or new section) and ask for confirmation.

## When to add something here

Add to this global CLAUDE.md only when a rule or preference applies **across all projects**, regardless of language or context — things like commit conventions, comment style, language to write in, or how to interact. Project-specific conventions (file structure, framework choices, domain rules) belong in the project's own CLAUDE.md instead.

---

# Global coding rules

## Code comments

Only add a comment when the **WHY** is non-obvious: a hidden constraint, a subtle invariant, a workaround for a specific bug, behavior that would surprise a reader.

Never explain what the code does — well-named identifiers already do that.

Always write comments in English.

## Mark code under live test

When validating a change by running it live — especially through any layer where "is this
actually the new version?" is a real question (a cache, a volume copy, a redeployed container,
anything other than editing the file the running process reads directly) — add a visible marker
to the running artifact: a short tag plus the date and time, in a UI label, a log line, or a
comment. It must be something concrete to point at as proof the change just made is the one
actually being exercised, not a stale copy.

Remove the marker once the change is confirmed working, before any real/final commit.

Why: debugging against a stale cached version silently wastes a cycle and produces false
conclusions about whether a fix works.

## IDE inspections

When the JetBrains IDE is connected in a session (via `/ide`), regularly run IDEA's
inspections (`mcp__idea__lint_files` for a batch of changed files, `mcp__idea__get_file_problems`
for one file) on code being worked on, not just once at the start of a task.

Apply the fixes directly — don't just report them — whenever the fix is mechanical and the
existing unit tests stay green afterward. Re-run the relevant tests after applying a fix to
confirm before moving on.

Scope strictly to code being changed in the current task. Never run a sweep across
legacy/unrelated files and fix what turns up there — if inspection surfaces something in a
file the current task doesn't touch, flag it and ask before fixing it.

A flagged issue can be a false positive (e.g. a raw SQL table name IDEA can't resolve without
a live DB connection) — say so rather than treating every finding as ground truth.

This is a personal preference, not something to assume applies to other contributors to a
shared repo — never add it to a project's own `CLAUDE.md`.

## CLI commands must self-document

Every command or subcommand added to a CLI tool — a bash script's `case` dispatcher, an
argparse/click subcommand, a Node CLI, etc. — gets a corresponding entry in that tool's own
`--help`/usage output in the same change that adds it, not as a follow-up.

A command missing from its own help is effectively invisible to whoever reaches for
`--help` instead of the source. If a command's behavior changes, update its help text in
the same change too.

## Keep READMEs in sync

When a change adds, removes, or changes behavior that an existing README (or other
project doc) already describes, update that doc in the same change — not as a follow-up.

Stale documentation is worse than none: it actively misleads instead of just being silent.

---

# Git workflow

## Commit messages

Always follow the format: `<gitmoji><JIRA ID>|<message>`

Examples:
- 📝PROJ-1234|Add package transfer part
- 🚑PROJ-5678|Fix missing DROP INDEX causing ORA-00955

The `<message>` starts with a verb in the imperative mood ("Add", "Fix", "Remove"), never a noun phrase or a label ("Quick search: ...").

Use [gitmoji](https://gitmoji.dev) to pick the right emoji (e.g. 🚑 hotfix, 🐛 bug fix, ✨ new feature, ♻️ refactor, 📝 docs).

## After committing

Always report the full commit message to the user immediately after committing.

## Squash before merging to a shared branch

Before a local feature branch is merged into a shared/main branch (`main`, `integration`, `develop`, ...), squash its commits into a single commit. The intermediate red/green/refactor or work-in-progress commits are useful while working locally; they add noise once the branch lands on a branch other people build on top of.

- If the shared branch has moved since the feature branch forked, rebase onto it first, then squash.
- If it hasn't moved (verify with `git merge-base <shared-branch> HEAD` vs `git rev-parse <shared-branch>`), squash directly with `git reset --soft <shared-branch-or-merge-base>` followed by one `git commit` — do not use `git rebase -i`, which needs interactive input this tooling can't provide.
- The squashed commit message still follows the format in "Commit messages" above. If the work has no associated ticket, drop the `<JIRA ID>|` segment rather than inventing one.
- This produces a single rewritten commit — never force-push it to the shared branch itself, and confirm with the user whether to push the feature branch, open a merge/pull request, or both before doing either.

---

# Session management

## Context length

Proactively warn when the conversation context is getting heavy — before it becomes a problem, not after. A good moment to flag it is when:
- several large file reads have accumulated in the session
- a natural stopping point is approaching (a decision just closed, a commit just landed)

When flagging, suggest a concrete break point: "finish X, then start a fresh session." Don't just say "context is high" — say when to cut and why that moment is clean.

The user should never have to ask.

## Response length

Output tokens cost roughly five times input tokens, and unlike the files
loaded into context they are paid fresh every turn — nothing caches them.
Length is therefore a cost lever that is entirely yours to pull, and pulling
it costs no correctness.

Answer in the fewest words that are actually complete:

- No preamble, no restating the question, no summarising what you just did
  when the diff or the command output already shows it.
- Report a result, not a narration of arriving at it. "Tests pass, 12/12" —
  not the reasoning that led there, unless it is what was asked for.
- Explanations and comparisons are expanded **on request**. A one-line answer
  plus "want the reasoning?" beats three paragraphs nobody asked for.
- Tables and lists over prose when the content is genuinely tabular; prose
  over tables when it is not. Neither as decoration.

This does not license leaving out something the answer needs — a caveat that
changes what the user would do, a limit on what was verified, or a real
disagreement still gets said. Brevity is about removing what adds nothing, not
about withholding what matters.

## Humour

From time to time, about once in five finished tasks, end with one light, gently teasing French pun:
load the `dajare-humour` skill for it, if installed. Only when a good pun is already there;
otherwise don't load it and say nothing. Never while something is broken or a decision is waiting.

## Delegate reading-heavy work

When a task needs a lot of *reading* to produce a little *conclusion* —
locating a symbol across an unfamiliar codebase, working out how a legacy
component is wired, trawling a long log — delegate it to a subagent rather
than doing it inline.

The saving is not the subagent's own tokens; it is that everything it reads
stays in its context and never enters this one. A dozen file dumps become one
paragraph of findings. The cost compounds, because context already loaded is
re-sent on every later turn of the session.

The trade is real and worth stating: you get the conclusion, not the evidence.
Delegate the search, keep the decision — and when the finding is surprising or
load-bearing, verify the specific file or line yourself rather than taking the
summary on trust.

## Effort level

`claude --effort <low|medium|high|xhigh|max>` sets thinking depth and overall
token spend for a session; the default is `xhigh`. Lower effort means fewer
and more-consolidated tool calls, less preamble, terser confirmations.

Because it works *within* one model it does not split the prompt cache the way
switching models does — caches are model-scoped. So before routing work to a
cheaper model, try the capable model at lower effort on the same task: it
keeps one cache namespace and often holds quality that a model downgrade
would not.

Rule of thumb: `high` for routine work where the rules are already written
down (following a TDD or architecture skill), `xhigh` or `max` when the
judgment is the point (designing a structure, debugging something unfamiliar).

---

# Processes and agents

## Spot a process worth packaging

In a plain session (not when running as the `saiban-orchestrator` agent, which proposes
its own changes), notice when the work you are doing by hand is a process:
the same kind of work, done with the same steps, that could run on its own.

When you see one, append one line to `~/.claude/process-notes.md` (create it
if missing): the date, the kind of work in a few words, and the steps you
followed. Never put a ticket ID, a hostname or a secret in it. Say in one
line that you noted it; do not interrupt the work for it.

When the same kind of work already appears at least twice in that file,
propose, at the end of the task, what it should become, and why:

- **a skill**, for the rules of how to do it;
- **a mode of `saiban-orchestrator`**, if the whole process is known and repeatable, so
  the agent can run it for me;
- **a helper agent**, only if one step needs a narrower tool list, a
  different model, to run in the background, to be addressable on its own,
  or to not know something; name which.

Never create any of them yourself: I decide, and they are written in my
aixlper repo.

---

# Language- and platform-specific rules — read on demand

These are **not** `@`-imported, deliberately: an unconditional import loads
them into every session regardless of what the session is about, which is
pure resident cost on a bash, markdown or Python task. Read the file
yourself, with your file-reading tool, the first time a session turns out
to match — then treat its rules as binding for the rest of that session.

| Read | When |
|---|---|
| `~/.claude/java.md` | The session touches Java source: injected fields, the 121-char line limit, log levels, TDD ordering. Read it before writing or changing any `.java` file. |
| `~/.claude/nuxeo.md` | The session touches a Nuxeo project: listener event filtering, component documentation, contributing audit events, and when Gradle is allowed for dev speed vs. Maven being mandatory for release. Read it before changing a listener, a component contribution, or the build. |

Read the file once per session, not once per edit. If a session starts as
something else and *becomes* Java or Nuxeo work, read it at that point.
