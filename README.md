# aixlper

![aixlper — agent skills for Claude Code, each one named after a courtroom cry](docs/assets/banner.webp)

**[See the presentation page](https://minhounet.github.io/aixlper/)** ([Français](https://minhounet.github.io/aixlper/fr/))

Reusable AI agent **skills**, written once and used in both
[Claude Code](https://code.claude.com) and [Gemini CLI](https://github.com/google-gemini/gemini-cli).
Each skill is a `SKILL.md` under `skills/<name>/`, following the open
[Agent Skills](https://code.claude.com/docs/en/skills.md) standard.

## Skills

| Skill | What it does |
|---|---|
| [`igiari-tdd`](skills/igiari-tdd/SKILL.md) | Strict one-test-at-a-time TDD for Java, with a refactor step every cycle. |
| [`kanpeki-fp`](skills/kanpeki-fp/SKILL.md) | Functional style for Java with Vavr: pure guards, Either/Option, named pipelines. |
| [`chottomatte-archi`](skills/chottomatte-archi/SKILL.md) | Dependency inversion for Java: use cases depend only on interfaces. |
| [`kaizen-refactor`](skills/kaizen-refactor/SKILL.md) | Safe refactoring of existing Java code, driven by IDE inspection findings. |
| [`yusaburi-mutation`](skills/yusaburi-mutation/SKILL.md) | PIT mutation testing: checks that tests catch a change, not just run the code. |
| [`tantei-debug`](skills/tantei-debug/SKILL.md) | Finds where a Java bug is by bisection with a debugger, with a resumable note. |
| [`tonosaman-deploy`](skills/tonosaman-deploy/SKILL.md) | Builds a Java app and runs it in a local Docker or Podman container. |
| [`shoko-playwright`](skills/shoko-playwright/SKILL.md) | Validates a web UI change against its acceptance criteria with Playwright. |
| [`objection-conception`](skills/objection-conception/SKILL.md) | Keeps a ticket's design and acceptance criteria on disk, and traces them to the code. |
| [`mujitsu-documentum`](skills/mujitsu-documentum/SKILL.md) | Idempotent bash scripts for Documentum DQL/API work. *Unverified: not yet run on a real docbase.* |
| [`kurae-bash`](skills/kurae-bash/SKILL.md) | Hardening patterns for interactive bash CLI tools. |
| [`dajare-humour`](skills/dajare-humour/SKILL.md) | One French pun about the work just done; learns the author's taste. Just for fun. |
| [`saiban-orchestrator`](skills/saiban-orchestrator/SKILL.md) | **Claude Code only.** Runs a known development process end to end, stopping only at real decisions. |

## Install

### Claude Code

```bash
curl -fsSL https://raw.githubusercontent.com/Minhounet/aixlper/main/scripts/install.sh | bash
```

Copies every skill into `~/.claude/skills/`. Run it again to update. Use
`AIXLPER_TARGET=.claude/skills` to install into one project instead.

### Gemini CLI

```bash
curl -fsSL https://raw.githubusercontent.com/Minhounet/aixlper/main/scripts/install-gemini.sh | bash
```

Copies the skills into `~/.gemini/skills/` and four helper agents
(`kenji-reviewer`, `shonin-dev`, `mokugeki-tester`, `tantei-inspector`; list them with `/agents`)
into `~/.gemini/agents/`. It leaves out the Claude-only skills listed in
[`scripts/gemini-exclude.txt`](scripts/gemini-exclude.txt).

Alternative: `gemini extensions install https://github.com/Minhounet/aixlper --auto-update`
updates itself, but ships every skill, Claude-only ones included. Use one or the other.

> Not yet checked against a live Gemini CLI install. If it fails, please open an issue.

## Plugins (Claude Code)

| Plugin | What it does |
|---|---|
| [`court-notify`](plugins/court-notify/notify.sh) | Desktop popup when Claude needs you (**🦔 NOT SO FAST!**) or has finished (**⚖️ Court adjourned.**). Windows toast (from WSL or native), macOS, `notify-send`, or a terminal bell. |
| [`court-live`](plugins/court-live/court_live.py) | A live local web page beside the terminal: what waits for you, who is working (session and subagents), the open `docs/decisions/` cases. Answer permissions, questions and finished turns from it, or keep using the terminal. Needs `python3`. |

```
/plugin marketplace add Minhounet/aixlper
/plugin install court-notify@aixlper
/plugin install court-live@aixlper
```

Each chat has its colour and an emoji for its subject, a dot pulses while it works, and chats of the
same git repository (worktrees included) share one frame. A permission shows one line and names risky words such as `rm`; the whole command is a click away. The hedgehog shouts NOT SO FAST! over the page when a
chat starts waiting for you, the fox OBJECTION! when `kenji-reviewer` starts. With the `dajare-humour` skill,
its pun pops up in a corner; where the skills are linked to a clone, you can vote and the skill learns from it.

`court-live` records the sessions started after its install. This starts its page in the background
(or finds the one already running) and prints the link to open; `down` instead of `up` stops it:

```
python3 "$(ls -td ~/.claude/plugins/cache/aixlper/court-live/*/ | head -1)court_live.py" up
```

With the author's global config (`scripts/install-global.sh`), none of this is needed: `ci` loads the plugin,
starts the page and prints the link, and `court` prints it again. The page then also shows the LiteLLM
gateway budget, when one is configured.

Each session is a card you can fold. Folded (the default), it gives the state of the work: the task, the current
step, a time bar (working, held for your answer, your turn), the cost, the skills and the helper agents. Unfolded,
it adds the conversation. The page remembers what you unfolded.

You can answer in the page or in the terminal: the first answer wins. Permissions and Claude's questions work
well from the page. A free message at the end of a turn reaches Claude as a hook message, not as yours: Sonnet
refused to take an approval from it. `chottomatte-archi` and `igiari-tdd` ask for their plans as questions, so you
can approve or edit those from the page. Claude Code's own plan mode, and the next message after you press Esc, are for the
terminal only.

**Option, off by default: write to Claude from the page.** With `export AIXLPER_LIVE_WRITE=on` in `~/.bashrc`, `ci`
runs inside `tmux`, and the message box at the end of a turn types your text in the terminal, as a real prompt of
yours. It types only when the input line is empty: with a draft there, or a dialog open, the message goes the
usual way. A leading `!` never runs a shell command. Without `ci`, start `claude` inside `tmux` with that variable
set. The first message of a chat is still for the terminal. In `tmux`, hold Shift to select text with the mouse.

What works, what was tested and what is left: [docs/court-live.md](docs/court-live.md).

**For who edits the skills:** where they are linked to a clone (`install.sh --link`), a second tab, *Workshop*, lists
the suggestions that `ci` runs left in your projects' `docs/decisions/`, takes your quick notes, and gives the command
that starts improve mode on the ones you pick. It changes no skill. Everything it keeps is in `~/.claude/aixlper-notes.md`.

Start the server before the question comes; with no server,
or with `--read-only`, nothing waits for the page.

It listens on this machine only, and the link carries a secret that changes at each start: whoever has it can
approve commands for you, so don't share it. The page shows its own version,
and the version of each of this repo's skills and agents a session loaded: `v2`, `v1, v2 is out` (your copy is
old), or `edited or newer` (not in the plugin's list). It is for Claude Code only. The events stay in
`~/.claude/court-live/`: tool and file names, command
descriptions, the start of prompts, questions and final messages. Nothing removes them for you: delete the
folder whenever you like. The page has a courtroom style; start the server with `AIXLPER_NO_COURT=1` for a plain one.
With the author's global config, the page also shows what each session cost and today's total, at Anthropic's
list prices. If Claude Code's status bar runs another command, such as a company's budget display, the page
shows that text in place of the budget bar. `AIXLPER_LIVE_HIDE=budget,cost` hides these figures.
`AIXLPER_LIVE=off` stops the recording; `court_live.py --help` has the rest.
It doesn't cover Gemini CLI, and native Windows is not tested.

`court-notify` is on when installed; `/plugin disable court-notify` turns it off. Settings
(`AIXLPER_NOTIFY=off` to mute, `AIXLPER_NO_COURT=1` for plain titles, ...):
`bash <plugin dir>/notify.sh --help`. The Windows toast shows Harinezumi-bengoshi, the repo's hedgehog lawyer (`assets/objection.png`)
(`AIXLPER_NOTIFY_ICON=<path>` for another image, `off` for none). Windows' Do not disturb hides the toasts.
Native Windows (Claude started from PowerShell) is not tested yet.

## Quick start

1. Install for the client you use (above).
2. Start a session in a Java project and describe a small change:
   - Claude Code: `/igiari-tdd add a method that sums a list of ints`
   - Gemini CLI: describe the same task; Gemini proposes the matching skill from its description and asks you to confirm.
3. Watch it go one failing test at a time. That is the skill working.

When a process is known and you want it run for you, use the orchestrator:
[`docs/tutorial-saiban.md`](docs/tutorial-saiban.md) ([Français](docs/tutorial-saiban.fr.md)).

## More

- [`CONTRIBUTING.md`](CONTRIBUTING.md): testing, repo layout, Gemini agents, and the author's global config.
- [`CLAUDE.md`](CLAUDE.md): design rules and the working agreement for maintaining both clients.

## License

[MIT](LICENSE).
