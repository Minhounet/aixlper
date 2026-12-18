## Usefulness ablation: gyakuten-ddd, kurae-bash, kanpeki-fp

The author asked which skill looked least useful. The guess was
`gyakuten-ddd`: mostly textbook DDD that a current model already knows, with
`kanpeki-fp` and `kurae-bash` as runners-up. The author said to test before
deciding. The first eval cases for all three were written, each targeting a
rule a model without the skill could plausibly miss, and run on Sonnet with
3 runs per arm and the no-skill ablation on ($2.26 total). Per-case details
are in each skill's `evals/README.md`.

| Skill | Cases | Skill effect |
|---|---|---|
| `gyakuten-ddd` | 4 | **None.** 1.00 with and without on every case. |
| `kurae-bash` | 2 | **Narrow.** Pattern 1 (`bind -x` + `read`): 1.00 vs 0.00. Patterns 6/10: no effect. |
| `kanpeki-fp` | 1 | **Strong.** 1.00 vs 0.00. Without the skill the model doesn't choose the house Vavr style. |

The guess held for `gyakuten-ddd`: on Sonnet the baseline reached every
targeted rule without it, including the contested-term split, the explicit
conform-or-wrap choice, and challenging the senior-staff allocation away from
the Core Domain. The caveat is the one `objection-conception`'s `done-gate`
taught: the prompts state the conflicting facts plainly, so they may make
the problem too visible. Learning mode also has a non-behavioral argument
for keeping it, since the author is learning DDD. The eval can't measure
that. No decision taken yet; this entry records the evidence the decision
will rest on.

### Decision: fold gyakuten-ddd into chottomatte-archi, trim kurae-bash

The author chose the recommended option for each skill.

- **`gyakuten-ddd` is now `chottomatte-archi/references/ddd-strategic.md`,**
  and the skill is retired. The content was moved word for word apart from
  "this skill" wording, following "relocate, never delete". It loads only
  when `chottomatte-archi`'s pointer table sends a reader there: a second
  model, team or external system, or a request to explain a strategic term.
  **Accepted loss:** `chottomatte-archi`'s description is Java-specific, so a
  plain "what's a bounded context" question in a non-Java session no longer
  triggers anything. The ablation showed the model answers that well without
  help.
- **`kurae-bash` keeps seven patterns.** Atomic writes, strict mode and
  `grep -vxF` (old patterns 6, 9, 10) moved to
  `references/everyday-hygiene.md`, because the baseline applied them
  unprompted. Pattern 1 (`bind -x` + `read`), the only one with a measured
  effect, stays first. The remaining patterns were renumbered: the old 7 and 8
  are now 6 and 7. `SKILL.md` went from 13.5KB to 11.4KB.
- **`kanpeki-fp` is unchanged:** it has a strong measured effect.

**Post-change check (Sonnet, 3 runs, 2026-10-04, $1.37):** `kurae-bash`
results were unchanged after the trim (`bind-x-prompt` 1.00 with vs 0.00
without, `bookmark-remove` 1.00/1.00). `chottomatte-archi`'s three cases
scored 1.00 3/3 each with the skill only, after its Related-skills note and
pointer table were edited. That is no regression against its earlier
calibration (0.76–1.00).

## Cross-skill eval: do chottomatte-archi, igiari-tdd and kanpeki-fp load together?

The author asked whether `chottomatte-archi` implies `igiari-tdd`, which
implies `kanpeki-fp`. Skills have no dependency mechanism (the portable
frontmatter has no "requires" field). Each skill's "Related skills"
paragraph tells the model to load the others, so the links are
instructions, not guarantees, and no eval measured them.

**New: root `evals/` + `scripts/eval_skill_chain.sh` + `make eval-chain`.**
A skill's own `evals/` runs against a one-skill plugin, so a cross-skill
case needs a plugin holding all three. The repo root isn't one: a first
attempt with `claude plugin eval .` loaded no plugin (`plugins: []`) and
was discarded ($0.38). The script copies the three skills into a temporary
plugin (`.claude-plugin/plugin.json` + `skills/`) and runs the cases there.
Graders are `tool_used` checks on `Skill` with `input_match` on the skill
name, so the cases run with `--ablation none`.

**Results (Sonnet, 3 runs, $0.83):**
- `skill-chain-natural`: a Java feature request that names no skill. **1.00**:
  all three loaded up front, chottomatte → igiari → kanpeki, before the
  structural plan and the approval pause.
- `skill-chain-from-archi`: the same request plus "use the
  chottomatte-archi skill". **0.33**: only `chottomatte-archi` loads. The
  model presents the structural plan and stops at its approval gate, and
  `igiari-tdd` / `kanpeki-fp` are never loaded.

**Reading:** they load together because each description matches, not
because one skill's text pulls in the next. Invoked by name,
`chottomatte-archi`'s "load the other one too when…" doesn't fire before
its plan gate. The plan the author approves then lacks the TDD test plan
and `kanpeki-fp`'s expression rules. In that run, the plan's public use case
returned `Either` where `kanpeki-fp` now asks for a sealed result at a
public API.

**Not changed yet.** The obvious fix is one sentence in
`chottomatte-archi`'s Related skills: when the task will write production
code, load `igiari-tdd` and `kanpeki-fp` before presenting the structural
plan. But `chottomatte-archi` is the subject of the next planned study
(`docs/next-session-chottomatte.md`), so the change is left for the author
to decide, and `skill-chain-from-archi` is there to measure it.

**Fix applied at the author's request.** One sentence was added to
`chottomatte-archi`'s Related skills: "When the task will write production
code, load `igiari-tdd` and `kanpeki-fp` before presenting the structural
plan, not after its approval". It gives the reason: the test plan is written
against the structural plan, and the plan's signatures must already follow
`kanpeki-fp`. Re-run (Sonnet, 3 runs, $1.18): `skill-chain-from-archi` went
from 0.33 to **1.00**, and `skill-chain-natural` stayed at 1.00.
`chottomatte-archi`'s own three cases (skill arm only, $0.73) all scored
1.00, and `plan-structure-first` still pauses for approval, so the extra
loads didn't weaken the gate. Note for the next chottomatte study: this
sentence is new and co-designed only lightly. Review it with the author like
any other rule.

## Both clients: Gemini CLI copies of the helper agents, lighter README

Gemini CLI added custom subagents (Markdown + YAML frontmatter, in
`.gemini/agents/` or an extension's `agents/`; announced April 2026). So
"subagents aren't portable" no longer held for the helper agents.

- **One source, generated copies.** `global/agents/*.md` stays the source.
  `scripts/gemini_agents.py` writes `agents/*.md` for Gemini, and
  `make validate` fails if they are stale. The alternative, hand-kept
  copies, would drift.
- **The orchestrator is not ported.** It runs as the main session and spawns
  helpers, which is Claude Code behaviour. A first version of the port kept
  the Claude descriptions ("saiban-orchestrator spawns it, not for direct
  use"), so in Gemini nothing would ever call the helpers. Each Gemini copy now
  has its own description: when the main session should delegate, and what to
  hand over.
- **Unverified:** the frontmatter fields, the tool-name mapping (`TOOL_MAP`)
  and the extension's `agents/` discovery come from the announcement and
  third-party guides. The Gemini docs site was unreachable from the session.
  The first live Gemini install should check each one and be logged here.
- **README** went from 28 KB to about 4 KB: install, quick start, the 12
  skills. The saiban tutorials (EN, FR) moved to `docs/`; testing, layout and
  global config to `CONTRIBUTING.md`. The README listed 10 of the 12 skills,
  and CLAUDE.md's table also missed two.

### Follow-up: an exclusion list for the Gemini install

The extension install ships all of `skills/`, so the Claude-only
`saiban-orchestrator` skill reached Gemini too. No exclude option could be
confirmed for the manifest, so the exclusion lives in our own installer:
`scripts/install-gemini.sh` copies skills into `~/.gemini/skills/` minus
`scripts/gemini-exclude.txt`, and agents into `~/.gemini/agents/`. It also
removes an excluded or retired skill already there. `make validate` ties the
list to the descriptions: a skill flagged "Claude Code only" must be listed,
and a listed name must exist. Run here into scratch directories (fresh install,
re-run, stale copies of an excluded and a retired skill removed); not run
against a live Gemini CLI. The extension stays as the alternative.
