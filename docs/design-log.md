# Design log

Session-by-session history for the repo's actively-evolving skills: every
rule addition, correction, and worked example, with the reasoning behind
it, in the order it happened. Each `SKILL.md` remains the source of truth
for the exact current rules. The log explains how they got there, so
sessions don't re-litigate settled decisions.

**This file is only the index.** The log is split by topic under
`docs/design-log/` (about 300KB in all, too much to read in one go). Open
only the file for the skill in question, and inside it, list its entries
with `grep -n '^## '` before reading one. An entry that names several skills
sits in the file of the first one its heading names; to find every entry
about a skill, grep its name across `docs/design-log/`.

| File | What it holds |
|---|---|
| `design-log/igiari-tdd.md` | `igiari-tdd`, its audit script and Super Green calibration; the shared introduction to `igiari-tdd` and `chottomatte-archi`, and the kata runs |
| `design-log/chottomatte-archi.md` | `chottomatte-archi`, including the former `gyakuten-ddd` |
| `design-log/kanpeki-fp.md` | `kanpeki-fp` |
| `design-log/kaizen-refactor.md` | `kaizen-refactor` |
| `design-log/objection-conception.md` | `objection-conception` |
| `design-log/saiban-orchestrator.md` | `saiban-orchestrator` (formerly `iterate`, then `saiban`) and its helper agents: `kenji-reviewer`, `shonin-dev`, `mokugeki-tester`, `tantei-inspector`; improve-mode runs |
| `design-log/shoko-playwright.md` | `shoko-playwright` |
| `design-log/tonosaman-deploy.md` | `tonosaman-deploy` |
| `design-log/yusaburi-mutation.md` | `yusaburi-mutation` |
| `design-log/tantei-debug.md` | `tantei-debug` |
| `design-log/dajare-humour.md` | `dajare-humour` |
| `design-log/mujitsu-documentum.md` | `mujitsu-documentum` |
| `design-log/tokens.md` | Token cost across the repo: progressive disclosure, output discipline, `global/cycle-cost.py`, where a run's cost goes. Its first section also holds, as `###` subsections, the Java eval-suite runs and their grader-defect history, the permission allowlist, and early `igiari-tdd` history (split mode, delegated run, the audit script) |
| `design-log/general.md` | Cross-skill: the usefulness ablation (`gyakuten-ddd`, `kurae-bash`, `kanpeki-fp`; the only `kurae-bash` entry), the cross-skill eval, Gemini CLI support, the `court-live` plugin |

**Adding an entry:** append a `## <skill>: <what changed>` section to the end
of the matching file. A new skill gets its own file and a row here. Don't
remove or "clean up" entries without the author asking.
