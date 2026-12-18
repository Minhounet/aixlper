## shoko-playwright: layout ACs at each viewport; Nuxeo reference placeholder

The author asked whether responsive Nuxeo work should get its own agent, as
too specific for `iterate`. Decided: no agent (none of the five criteria
applies, and the loop is UI mode's own), no new mode (same process, only the
knowledge differs), and nothing in `iterate`'s `SKILL.md` (loaded in every
mode, so Nuxeo rules there would be dead weight). The parts went where each
belongs:

- **`shoko-playwright/SKILL.md`, new section "Layout ACs":** a layout AC is
  checked at each viewport it is about. Sizes from the AC, then the project,
  else ask; one run per size, named after AC and size; viewport set before
  load (a resize is another AC); assert what the user sees, never CSS values
  or classes; a screenshot per size as evidence, no pixel baselines unless
  the project already uses them; device emulation only when the AC needs it.
  Generic, since it holds for any web front end.
- **`shoko-playwright/references/nuxeo.md`, new, placeholder:** the questions
  a Nuxeo Web UI check needs answered (URL, login, test data, ready signal,
  locators; breakpoints, where the page scrolls, narrow-screen navigation),
  each with why. Like `tonosaman-deploy`'s Nuxeo reference, it waits for the
  author's real setup and must not be filled from memory. Pointed to from a
  table under "Project specifics".

If rules on *building* the layout responsively (not proving it) grow past a
page, they go in their own skill or `global/nuxeo.md`, and `iterate` gets one
pipeline row for them. Not dogfooded.

Correction, same session: the author can't provide a Nuxeo setup, and the
real need was making the project's **custom Web UI pages** responsive. So
`references/nuxeo.md` stops waiting for a setup that won't come: its
questions are answered from the project being worked on each time (the
custom element's source and styles, its config, its specs), never from
general Nuxeo knowledge. It is scoped to custom pages: find the page and its
entry point in the source, assert only on it (a broken stock Web UI is a
finding, not the AC failing), read breakpoints from the page's own styles
and ask when they disagree with the AC, and treat adding a test id or label
to the project's own element as a valid change.

## shoko-playwright: native/OS-rendered UI can't be proven by a DOM check

`saiban-orchestrator` improve mode run on real `saiban-orchestrator` UI-mode
work (a Nuxeo project, ticket PROJ-1234, real `saiban-orchestrator` session
with real `kenji-reviewer` reviews), not a kata. `tantei-inspector` read the
project's decision log, its `retro.md`, and the session transcript, against
the skill as written in the clone.

A fix added a native `title` attribute to a truncated field so its full
value was reachable on hover. Every automated check passed — the attribute
existed with the right value, and hovering triggered the element's own
`:hover` CSS — and the real user still reported no tooltip ever appeared.
Root cause: a native `title` tooltip is rendered by the browser's own
chrome, not the page, so it can't be located or screenshotted by Playwright
at all; a DOM-level pass there proves nothing about what the user actually
saw. Took two rounds of user-reported failure to find. "Checks that don't
lie" now says this explicitly: when the AC's proof is something rendered
outside the page (a native tooltip, an OS file/print dialog, browser
autofill), say so and get a human to confirm once in a real browser, or
pick an in-page mechanism the check can actually observe instead.

## shoko-playwright: a component's own CSS class isn't automatically a test id

Same real-project improve-mode run as above. The same ticket's
`kenji-reviewer` reviews twice treated a component's own "stable" CSS class
name as an acceptable locator under this skill, each time by citing the
other as precedent — the skill itself draws no such line, so both calls
were made ad hoc rather than against written text. "Find elements the way
a user would" now says explicitly: a component's own class isn't exempt
from the CSS-path rule just because it isn't tied to layout — decide on
purpose whether it's functioning as a test id, not by precedent from an
earlier, unrelated check.

## `shoko-playwright`: two gaps found against a real multi-session ticket

Same improve-mode pass as above, two separate findings against the same
evidence (DDMCGEDCONCERTO-11878, `hydro_nuxeo_addons`):

- **The no-fixed-sleep rule had an informal, repeated exemption.** The
  ticket's decision log shows `waitForTimeout` calls waved through run
  after run by citing "prior acceptance" on an earlier screen — including
  inside scripts that are themselves the kept regression check for an AC
  (`ca10-regression-*.js`), which the skill's own "Keep every check" rule
  says become "the regression suite." The rule had no stated exception, so
  each review invented one informally instead of enforcing or amending it.
  Fixed by stating directly, next to the no-fixed-sleep rule: it applies to
  every check kept as evidence, a script labeled "probe" or
  "reconnaissance" isn't exempt once it's kept and rerun, and an earlier
  acceptance of the same pattern elsewhere isn't a waiver for the next one.
- **The skill only documented `npx playwright test` as how to run a
  check**, but this entire ticket (every screen, four-plus runs) used
  standalone Node/Playwright scripts under `.claude/testing-tools/`
  instead — a consistent, successful, already-established project
  convention the skill gave no permission to follow. "Project specifics"
  now says explicitly: if the project already runs checks as standalone
  scripts rather than spec files, follow that instead of introducing the
  formal format — the per-AC discipline (one check per AC, checks that
  don't lie, evidence recorded) still applies either way.
- Checked and **not** changed from the same evidence: a `hydro-release`
  tool-hardening lesson ("don't guess 'latest' on shared state," "dry-run
  once, not reflexively") was real but is project-local tooling used once,
  with no second instance of the same gap in either skill's text — doesn't
  meet the "same gap twice" bar. A claim about over-creating git worktrees
  from branch names didn't hold up against the actual retro.md/decision-log
  evidence and was left unverified, not acted on.

## shoko-playwright: what a zero count means depends on the locator

The `mokugeki-tester` eval's AC2 checks asserted
`getByRole('button', {name: 'Delete'})` `toHaveCount(0)` for "a read-only
user does not see the Delete button". It was first logged as breaking "not
shown means not visible, not absent". Checked against Playwright 1.63
before changing the rule, it doesn't:

| Button | role count | text count | text, visible only |
|---|---|---|---|
| `display:none` / `hidden` / `visibility:hidden` | 0 | 1 | 0 |
| `aria-hidden="true"`, still drawn | 0 | 1 | 1 |
| shown | 1 | 1 | 1 |

A role locator skips hidden elements, so a zero count there already means
"none shown". The rule held, but it didn't say this, so the same assertion
reads as right or wrong depending on the locator. The real traps are the
other two rows: a zero count on a text or test-id locator means "gone from
the page" (a CSS-hidden fix fails), and an element hidden from assistive
technology but still drawn counts 0 for a role locator while the user sees
it. The rule now says both. It names no API, so it stays readable as Playwright
evolves; counting only visible matches is `filter({ visible: true })` in
1.63.

## `shoko-playwright`: readiness ACs, running without a browser tool

Asked by the author after a front-end fix whose acceptance was "show everything at the same time, once everything is really ready". The first proof measured speed, flicker and which part showed first; he had to say that completeness, not speed, was the point.

Changes in `SKILL.md`:

- "Checks that don't lie": a rule for "appears all at once, when ready" ACs. Record the visible text and the layout shift at first appearance and again after a look-back window, compare them over enough reloads and under a throttled CPU; the look-back is a measurement window, not a wait; quoted figures are recomputed from the raw data, percentiles named exactly, 0 out of N stated as an upper bound.
- "Running it": how to run when no browser tool or MCP is available (a Node script on a supported Node version, headless, credentials from the environment) and how to preselect an environment or tenant through stored state in `addInitScript`.

Observed in one codebase (one Angular page), not proven.
