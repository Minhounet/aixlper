#!/usr/bin/env python3
"""Follow Claude Code sessions live on a local web page, beside the terminal.

  court_live.py serve [--port 8765] [--hours 24] [--read-only]
                         the page, on 127.0.0.1 only; open the link it prints
  court_live.py up       the same server in the background, started only if none
                         runs (or an older version does); prints its link
  court_live.py down     stops it
  court_live.py hook     run by the plugin's hooks: records an event
  court_live.py answer   run by the plugin's hooks: waits for the page's answer

The hook appends one short line per event to ~/.claude/court-live/<session>.jsonl
(AIXLPER_LIVE_DIR for another folder). The server reads those files, plus the
Resume block of the open docs/decisions/*.md of each session's project.

With the author's ~/.claude/litellm-budget.py and a gateway configured, the page
also shows the key's budget, asked for only while a page is open. When Claude
Code's status bar runs another command (a company's own), the page runs that one
instead, once a minute, and shows its text. With the author's
~/.claude/cycle-cost.py, it shows what each session cost and today's total, at
Anthropic's list prices, read from Claude Code's own transcripts. Where another
display is the reference (a company's), AIXLPER_LIVE_HIDE=budget, =cost or
=budget,cost leaves them out.

Answering: while the server runs, a permission, a question or the end of a turn
in an interactive session also leaves a request in the "asks" folder, and the
page can answer it. The terminal stays usable: whichever answers first wins.
With no server, or with --read-only, nothing waits and only the terminal
answers. A request holds the full tool input or Claude's last message, since you
must see what you approve; it is deleted once settled. The printed link carries
a secret, new at each start: without it the server shows and accepts nothing.
While the server runs, the link is also in server.json, readable by you only.

Kept in the files: tool names, file names, command descriptions (never the
command itself), and the first characters of prompts, questions and final
messages. They stay on this machine, readable by you only; delete the folder at
any time. AIXLPER_LIVE_WRITE=on, for a session in tmux, types the page's message in
the terminal, as yours; without it Claude gets it as a hook message. AIXLPER_LIVE=off stops the recording, AIXLPER_NO_COURT=1 gives the
page plain titles. Standard library only.
"""

import argparse
import hashlib
import hmac
import http.client
import json
import os
import re
import secrets
import shutil
import signal
import subprocess
import sys
import threading
import time
import types
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

DATA = Path(os.environ.get("AIXLPER_LIVE_DIR") or Path.home() / ".claude" / "court-live")
ASKS = DATA / "asks"
ALIVE = DATA / "answering"  # touched by a server that takes answers
SERVER = DATA / "server.json"  # port and secret of the running server
SETTINGS = Path.home() / ".claude" / "settings.json"
MANAGED = Path("/Library/Application Support/ClaudeCode" if sys.platform == "darwin" else "/etc/claude-code")
BUDGET = Path.home() / ".claude" / "litellm-budget.py"
COST = Path.home() / ".claude" / "cycle-cost.py"
PAGE = Path(__file__).resolve().parent / "page"  # read at each request: edit a file, reload
KINDS = {".html": "text/html", ".css": "text/css", ".js": "text/javascript"}
VERSIONS = PAGE.with_name("versions.json")  # written by scripts/versions.py
STALE = 6.0  # seconds without a touch: that server or that waiting hook is gone
TERMINAL_ONLY = ("ExitPlanMode",)  # its choices also set the permission mode
LATE = 2.0  # seconds an async tool event may land after the Stop it preceded
NEXT = 1.0  # calls asked together start one after the other, with shorter gaps than this
MAIN = ""   # agent id of the session itself


# --- hook: one event in, one line out ---------------------------------------


def workshop():
    """Loaded by the server only: a hook must start fast, and never fail on it."""
    import workshop as module
    return module


def short(text, limit=160):
    text = " ".join(str(text or "").split())
    return text if len(text) <= limit else text[:limit - 1] + "…"


def detail(tool, args):
    """What a tool call is about, without its content."""
    if not isinstance(args, dict):
        return ""
    if tool == "AskUserQuestion":
        questions = args.get("questions")
        first = questions[0] if isinstance(questions, list) and questions else {}
        return short(first.get("question"), 400) if isinstance(first, dict) else ""
    if tool == "Skill":
        return short(args.get("skill"))
    if tool == "Agent":
        return short(": ".join(filter(None, (args.get("subagent_type"), args.get("description")))))
    if tool == "WebFetch":
        return short(urlsplit(str(args.get("url") or "")).hostname)
    path = args.get("file_path") or args.get("notebook_path")
    if path:
        return short(re.split(r"[\\/]", str(path))[-1])
    return short(args.get("description"))


def fingerprint(path):
    """Same content, same value, whether copied, linked or checked out with other line ends."""
    files = [path] if path.is_file() else sorted(
        (f for f in path.rglob("*") if f.is_file()
         and not any(p.startswith(".") or p in ("evals", "__pycache__") for p in f.relative_to(path).parts)),
        key=lambda f: f.relative_to(path).as_posix())
    total = hashlib.sha256()
    for f in files:
        name = "" if f == path else f.relative_to(path).as_posix()
        content = hashlib.sha256(f.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        total.update(f"{name}\0{content}\n".encode())
    return total.hexdigest()[:12]


def version_of(kind, name, cwd):
    """The version of one of this repo's skills or agents, as installed now; "" for any other."""
    known = json.loads(VERSIONS.read_text(encoding="utf-8"))[kind].get(name)
    if not known:
        return ""
    homes = [Path.home() / ".claude", Path(cwd or ".") / ".claude"]
    if kind == "agents":  # a project's agent hides the user's; for skills it is the reverse
        homes.reverse()
    for home in homes:
        path = home / kind / (name if kind == "skills" else name + ".md")
        if path.exists():
            mark = fingerprint(path)
            if mark not in known:
                return "edited or newer"
            number = max(i for i, k in enumerate(known, 1) if k == mark)
            return f"v{number}" + (f", v{len(known)} is out" if number < len(known) else "")
    return ""


OPENING = re.compile(r"(?i)^(?:please|can you|could you|i want you to|i would like you to|s'il te pla[iî]t|peux-tu|tu peux)[\s,]+")


def heading(message):
    """A short title from the first message: a session started with an agent, as
    `ci` does, gets none from Claude Code."""
    text = OPENING.sub("", " ".join(message.split()))
    for end in re.finditer(r"[.!?;,](?=\s|$)| \(", text):
        if end.start() >= 12 and " " in text[:end.start()]:
            text = text[:end.start()]
            break
    if len(text) > 64:
        text = text[:64].rsplit(" ", 1)[0].rstrip(" ,:;") + "…"
    return text[:1].upper() + text[1:]


# Worth a look before allowing. Finding none proves nothing.
RISKS = {"rm": r"\brm\s", "sudo": r"\bsudo\b", "git push": r"\bgit\b[^\n;&|]*\spush\b",
         "git reset --hard": r"\breset\s+--hard\b", "git clean": r"\bgit\b[^\n;&|]*\sclean\s", "branch -D": r"\bbranch\s+-D\b",
         "--force": r"--force\b", "curl": r"\bcurl\b", "wget": r"\bwget\b", "ssh": r"\b(?:ssh|scp|rsync)\s",
         "chmod": r"\bch(?:mod|own)\s", "kill": r"\bp?kill(?:all)?\s", "dd": r"\bdd\s+if=", "eval": r"\beval\s",
         "a script sent to a shell": r"\|\s*(?:ba|z)?sh\b", "find -delete": r"\s-delete\b"}


def gist(tool, args):
    """One line on what a permission is for, and the risky words in the command."""
    command = str(args.get("command") or "")
    if command:
        risks = [name for name, pattern in RISKS.items() if re.search(pattern, command)]
        if args.get("description"):
            return short(args["description"]), risks
        start = re.sub(r"^\s*cd\s+(?:\"[^\"]*\"|'[^']*'|\S+)\s*(?:&&|;|\n)\s*", "", command).strip()
        first = re.sub(r"(?<![\w.])/(?:[^\s/'\";:]+/){2,}([^\s/'\";:]+)", r"…/\1", start.split("\n")[0])
        return "Starts with: " + short(first, 90), risks
    path = args.get("file_path") or args.get("notebook_path")
    return (tool + " " + re.split(r"[\\/]", str(path))[-1] if path else ""), []


def outcome(lines):
    """The line that says how the turn ended. saiban-orchestrator closes with a
    save-point line, which is about /clear: its status line says the result."""
    said = [l for l in lines if not l.strip().startswith(("💾", "⛔"))]
    status = [l for l in said if l.count(" · ") >= 2] if len(said) < len(lines) else []
    return (status or said or lines or [""])[-1].strip()


PUN = re.compile(r"[\s>*_]*🥁[\s*_]*(.*?)[\s*_]*")


def split_pun(lines):
    """The other lines, and the pun of the dajare-humour skill: the last line that starts with 🥁."""
    puns = [m[1] for m in map(PUN.fullmatch, lines) if m]
    return [l for l in lines if not PUN.fullmatch(l)], (puns or [""])[-1]


def to_event(data):
    name = data.get("hook_event_name")
    event = {"t": round(time.time(), 3), "e": name, "cwd": data.get("cwd"),
             "agent": data.get("agent_id") or MAIN, "type": data.get("agent_type")}
    if data.get("tool_name"):
        event["tool"] = data["tool_name"]
        event["detail"] = detail(data["tool_name"], data.get("tool_input"))
        event["id"] = data.get("tool_use_id")
    try:  # read when it is loaded: an update during the session doesn't change what ran
        if name == "PreToolUse" and event.get("tool") == "Skill":
            event["v"] = version_of("skills", event["detail"], data.get("cwd"))
        elif name in ("SessionStart", "SubagentStart") and data.get("agent_type"):
            event["v"] = version_of("agents", data["agent_type"], data.get("cwd"))
    except (OSError, ValueError, KeyError):
        pass  # no version is better than no event
    if name == "UserPromptSubmit":
        event["text"] = short(data.get("prompt"), 500)
    elif name == "Stop":
        lines = [l for l in str(data.get("last_assistant_message") or "").splitlines() if l.strip()]
        lines, pun = split_pun(lines)
        event["text"] = short(outcome(lines), 240)
        event["pun"] = short(pun, 400)
    elif name == "StopFailure":
        event["text"] = short(data.get("error"))
    elif name == "SessionStart":
        event["source"] = data.get("source")
    elif name == "Notification":
        event["source"] = data.get("notification_type")
        event["text"] = short(data.get("message"))
    return {k: v for k, v in event.items() if v not in (None, "")}


def read_input():
    """The hook's input and its session id, or (None, "") when there is nothing to do."""
    if os.environ.get("AIXLPER_LIVE", "").lower() == "off":
        return None, ""
    data = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace"))
    session = re.sub(r"[^A-Za-z0-9_-]", "", str(data.get("session_id") or ""))
    return (data, session) if session else (None, "")


def record(session, event):
    line = json.dumps(event, ensure_ascii=False) + "\n"
    DATA.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd = os.open(DATA / f"{session}.jsonl", os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    try:
        os.write(fd, line.encode("utf-8", "replace"))  # one write: parallel hooks don't mix
    finally:
        os.close(fd)


def hook():
    """Never fails and never prints: some events' output would reach Claude."""
    try:
        data, session = read_input()
        if data:
            record(session, to_event(data))
    except Exception:
        pass


# --- answer: a request out, the page's answer back ---------------------------

def fresh(path):
    try:
        return time.time() - path.stat().st_mtime < STALE
    except OSError:
        return False


def write_private(path, data):
    """Whole or not at all, for the owner only."""
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    part = path.with_suffix(".part")
    with os.fdopen(os.open(part, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w",
                   encoding="utf-8", errors="replace") as fh:
        json.dump(data, fh, ensure_ascii=False)
    os.replace(part, path)


def to_ask(data, session):
    """What the page needs to show and answer, or None when only the terminal can."""
    event = to_event(data)
    ask = {"session": session, "t": event["t"], "agent": event.get("agent", MAIN),
           "who": event.get("type") or "claude"}
    if data.get("hook_event_name") == "Stop":
        return {**ask, "kind": "reply", "message": str(data.get("last_assistant_message") or "")}
    tool = data.get("tool_name")
    if data.get("hook_event_name") != "PermissionRequest" or tool in TERMINAL_ONLY:
        return None
    return {**ask, "kind": "question" if tool == "AskUserQuestion" else "permission", "tool": tool,
            "detail": event.get("detail", ""), "input": data.get("tool_input") or {}}


def check_answer(ask, given):
    """The answer reduced to what this request accepts, or None."""
    def text(value):
        return value.strip() if isinstance(value, str) else ""
    if ask["kind"] == "reply":
        return {"text": text(given.get("text"))} if text(given.get("text")) else None
    if ask["kind"] == "permission":
        if not isinstance(given.get("allow"), bool):
            return None
        return {"allow": given["allow"], "text": text(given.get("text"))}
    answers = given.get("answers")
    if not isinstance(answers, dict):
        return None
    wanted = [q["question"] for q in ask["input"].get("questions", [])]
    chosen = {q: text(answers.get(q)) for q in wanted}
    return {"answers": chosen} if wanted and all(chosen.values()) else None


def decision(ask, answer):
    """What a PermissionRequest hook prints to settle the request."""
    if ask["kind"] == "question":
        result = {"behavior": "allow", "updatedInput": {**ask["input"], "answers": answer["answers"]}}
    elif answer["allow"]:
        result = {"behavior": "allow"}
    else:
        # Claude Code's own wording for a refusal: Claude took a looser one for an error text.
        why = "The user doesn't want to proceed with this tool use. The tool use was rejected."
        if answer["text"]:
            why += f" To tell you how to proceed, the user said:\n{answer['text']}"
        result = {"behavior": "deny", "message": why}
    return {"hookSpecificOutput": {"hookEventName": "PermissionRequest", "decision": result}}


def still_open(ask):
    """A mark of the open request in the recorded state, or None once it is settled.
    Without the guess: a request hidden while Claude waits is worse than one shown too long."""
    state = session_state(ask["session"], read_events(DATA / f"{ask['session']}.jsonl"), guess=False)
    if ask["kind"] == "reply":
        return state["since"] if state["state"] == "your_turn" else None
    key = [ask["agent"], ask["tool"], ask["detail"]]
    return next((w["since"] for w in state["waits"] if w["key"] == key), None)


def transcript_of(data):
    """Claude Code's own record of the conversation that asks: a helper has its own."""
    path = Path(str(data.get("transcript_path") or "none"))
    if data.get("agent_id"):
        return path.with_suffix("") / "subagents" / f"agent-{data['agent_id']}.jsonl"
    return path


def has_result(transcript, ask):
    """Whether the call got its result since it asked. The only trace of a refusal
    with a comment in the terminal: no event, no signal."""
    calls, results = {}, {}
    try:
        with open(transcript, "rb") as fh:
            fh.seek(max(0, os.fstat(fh.fileno()).st_size - 4_000_000))
            lines = fh.read().splitlines()
    except OSError:
        return False
    for line in lines:
        if b'"tool_' not in line:
            continue
        try:
            entry = json.loads(line)
            content = entry["message"]["content"]
            for part in content if isinstance(content, list) else ():
                if part.get("type") == "tool_use":
                    calls[part["id"]] = (part.get("name"), part.get("input"))
                elif part.get("type") == "tool_result":
                    results[part["tool_use_id"]] = datetime.fromisoformat(entry["timestamp"].replace("Z", "+00:00")).timestamp()
        except (ValueError, KeyError, TypeError, AttributeError):
            continue  # cut by the seek, or another format: not a proof
    mine = [i for i, call in calls.items() if call == (ask["tool"], ask["input"])]
    return bool(mine) and all(i in results for i in mine) and max(results[i] for i in mine) > ask["t"]


def wait_for_answer(ask, transcript=None):
    """Until the page answers, the terminal does, or the server or Claude goes away.
    SystemExit when Claude Code stops the hook, or its record has the result."""
    name = secrets.token_hex(12)
    asked, answered = ASKS / f"{name}.ask", ASKS / f"{name}.answer"
    log, parent = DATA / f"{ask['session']}.jsonl", os.getppid()
    mark, seen, read, started = None, None, None, time.time()
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))  # so that "finally" runs
    try:
        write_private(asked, ask)
        while fresh(ALIVE) and os.getppid() == parent:
            if answered.exists():
                return json.loads(answered.read_text(encoding="utf-8"))
            os.utime(asked)
            size = log.stat().st_size if log.exists() else 0
            if size != seen:
                seen, now = size, still_open(ask)
                if mark is not None and now != mark:
                    return None
                mark = now
            grown = transcript.stat().st_size if transcript and transcript.is_file() else None
            if grown != read:
                read = grown
                if has_result(transcript, ask):
                    sys.exit(0)
            if mark is None and time.time() - started > STALE:
                return None  # never recorded as open: already settled
            time.sleep(0.3)
        return None
    finally:
        asked.unlink(missing_ok=True)
        answered.unlink(missing_ok=True)


def headless():
    """A claude -p run. The variable alone isn't enough: a nested run may inherit it."""
    if os.environ.get("CLAUDE_CODE_ENTRYPOINT", "").startswith("sdk"):
        return True
    try:
        args = subprocess.run(["ps", "-o", "args=", "-p", str(os.getppid())], capture_output=True,
                              text=True, timeout=2).stdout.split()
    except (OSError, subprocess.SubprocessError):
        return False  # no ps (native Windows)
    return "-p" in args or "--print" in args


def tmux(*args, text=None):
    return subprocess.run(["tmux", *args], input=text, capture_output=True, encoding="utf-8",
                          errors="replace", timeout=3, check=True).stdout


def writable_pane():
    """The tmux pane of this session when the user turned the option on, or ""."""
    if os.environ.get("AIXLPER_LIVE_WRITE") != "on" or not os.environ.get("TMUX"):
        return ""
    return os.environ.get("TMUX_PANE", "")


def input_is_empty(screen):
    """Whether Claude Code's input box, between its two lines, holds no draft.
    `screen` keeps the colours: a suggestion is grey, what the user typed isn't."""
    plain = [re.sub(r"\x1b\[[\d;:]*m", "", line).strip() for line in screen.splitlines()]
    rules = [i for i, line in enumerate(plain) if re.fullmatch(r"─{10,}(?: .* ─+)?", line)]
    if len(rules) < 2 or rules[-1] - rules[-2] != 2:
        return False
    typed = re.sub(r"\x1b\[(?:[\d;]*;)?(?:2|38;5;24\d)m[^\x1b]*", "", screen.splitlines()[rules[-1] - 1])
    return re.sub(r"\x1b\[[\d;:]*m", "", typed).strip() == "❯"


def type_message(pane, message):
    """Types the message in the terminal, as the user would. False when the user has
    a draft there or anything looks unusual: nothing was typed then."""
    try:
        if not input_is_empty(tmux("capture-pane", "-p", "-e", "-t", pane)):
            return False
        # No control character: one could end the paste, and the rest would be keys.
        message = "".join(c for c in message.replace("\r\n", "\n").replace("\t", "    ")
                          if c == "\n" or c.isprintable())
        # A first "!" would run a shell command. The last space closes a completion menu.
        message = (" " if message.startswith("!") else "") + message + " "
        tmux("load-buffer", "-b", "court-live", "-", text=message)
        tmux("copy-mode", "-q", "-t", pane)  # in case the user scrolled up
        tmux("paste-buffer", "-p", "-d", "-b", "court-live", "-t", pane)
    except (OSError, subprocess.SubprocessError):
        return False
    try:
        time.sleep(0.4)
        tmux("send-keys", "-t", pane, "Enter")
    except (OSError, subprocess.SubprocessError):
        pass  # it is in the input box: sending it the other way too would double it
    return True


def answer():
    """The exit code of the hook. On any doubt, silence: the terminal keeps the question."""
    try:
        data, session = read_input()
        # Headless runs have nobody waiting: never hold them back.
        if not data or not fresh(ALIVE) or headless():
            return 0
        ask = to_ask(data, session)
        pane = writable_pane() if ask and ask["kind"] == "reply" else ""
        if pane:
            ask["typed"] = True
        if not ask:
            return 0
        event = {"e": "WebAnswer", "agent": ask["agent"],
                 "kind": ask["kind"], "tool": ask.get("tool"), "detail": ask.get("detail", "")}
        try:
            given = wait_for_answer(ask, None if ask["kind"] == "reply" else transcript_of(data))
        except SystemExit:  # answered in the terminal, or Claude Code is closing
            if ask["kind"] != "reply" and still_open(ask) is not None:
                record(session, {"t": round(time.time(), 3), **event, "e": "Settled"})
            return 0
        if not given:
            return 0
        event = {"t": round(time.time(), 3), **event}
        if ask["kind"] == "reply":
            if pane and type_message(pane, given["text"]):
                return 0
            record(session, {**event, "text": short(given["text"], 120)})
            # Exit code 2 of an asyncRewake hook wakes Claude with this text.
            message = ("The user sent their next message from the court-live web page, "
                       f"instead of the terminal:\n\n{given['text']}\n")
            sys.stderr.buffer.write(message.encode("utf-8", "replace"))
            return 2
        record(session, {**event, "refused": given.get("allow") is False})
        print(json.dumps(decision(ask, given)))  # ASCII: safe on any console encoding
    except Exception:
        pass
    return 0


# --- server: events in, state out -------------------------------------------

def read_events(path):
    events = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue  # a line still being written
        if isinstance(event, dict) and "t" in event and "e" in event:
            events.append(event)
    return sorted(events, key=lambda e: e["t"])


def session_state(session, events, guess=True):
    """Replays the events. Tool events are async, so one may arrive out of order.
    guess: also take a request for settled when a later batch of calls goes on."""
    s = {"id": session, "cwd": "", "state": "idle", "since": 0, "last": 0,
         "start": events[0]["t"] if events else 0, "prompt": "", "text": "", "skills": [], "versions": {},
         "task": "", "title": "", "pun": None, "calls": 0, "helpers": 0, "timeline": []}
    agents, waits, closed = {}, [], set()

    def shown():
        """The state to show: not the user's turn while a background helper still works."""
        if waits:
            return "waiting"
        helped = any(key != MAIN and a["stopped"] is None for key, a in agents.items())
        return "working" if helped and s["state"] == "your_turn" else s["state"]

    def mark(t):
        """For the overview's time bar: when the session changed state."""
        state = shown()
        if not s["timeline"] or s["timeline"][-1][1] != state:
            s["timeline"].append([t, state])

    def enter(state, t, text=""):
        s.update(state=state, since=t, text=text)

    def agent_of(e):
        key = e.get("agent", MAIN)
        a = agents.setdefault(key, {"name": "", "version": "", "since": e["t"], "stopped": None, "calls": {},
                                    "last": None, "batch": 0, "newest": 0})
        if e["e"] in ("SessionStart", "SubagentStart"):
            a["version"] = e.get("v", "")
        a["name"] = e.get("type") or a["name"] or ("subagent" if key else "claude")
        return a

    def stop_agent(key, t):
        if key in agents:
            agents[key].update(stopped=t, calls={}, last=None)
        waits[:] = [w for w in waits if w["agent"] != key]

    def add_wait(e, kind, text):
        key = (e.get("agent", MAIN), e.get("tool"), e.get("detail", ""))
        if not any(w["key"] == key for w in waits):
            waits.append({"key": key, "agent": key[0], "kind": kind, "since": e["t"],
                          "who": agent_of(e)["name"], "text": text})

    for e in events:
        if s["last"]:
            mark(s["last"])  # what the event before this one led to
        name, t, key = e["e"], e["t"], e.get("agent", MAIN)
        s["last"] = t
        s["cwd"] = s["cwd"] or e.get("cwd", "")
        if name == "SessionStart":
            if e.get("source") != "compact":  # a compaction happens in the middle of the work
                agents.clear(), waits.clear()
                agent_of(e)
                enter("idle", t)
        elif name == "SessionEnd":
            agents.clear(), waits.clear()
            enter("ended", t)
        elif name == "UserPromptSubmit":
            waits.clear()
            agent_of(e).update(since=t, stopped=None, calls={}, last=None)
            if not e.get("text", "").startswith("<"):  # a notification, not the user's words
                s["prompt"] = e.get("text", "")
                s["task"] = s["task"] or s["prompt"]
                s["title"] = s["title"] or heading(s["prompt"])
            enter("working", t)
        elif name == "Settled":  # in the terminal
            done = (key, e.get("tool"), e.get("detail", ""))
            waits[:] = [w for w in waits if w["key"] != done]
            if key in agents:
                agents[key]["calls"] = {i: c for i, c in agents[key]["calls"].items() if (c["tool"], c["detail"]) != done[1:]}
        elif name == "WebAnswer":
            if e.get("kind") == "reply":
                agent_of(e).update(since=t, stopped=None, calls={}, last=None)
                s["prompt"] = e.get("text", "")
                enter("working", t)
                continue
            done = (key, e.get("tool"), e.get("detail", ""))
            waits[:] = [w for w in waits if w["key"] != done]
            if e.get("refused") and key in agents:
                agents[key]["calls"] = {i: c for i, c in agents[key]["calls"].items()
                                        if (c["tool"], c["detail"]) != done[1:]}
        elif name in ("Stop", "StopFailure"):
            agent_of(e)
            stop_agent(key, t)
            if key == MAIN:
                enter("your_turn" if name == "Stop" else "error", t, e.get("text", ""))
                if e.get("pun"):
                    s["pun"] = {"text": e["pun"], "since": t}
        elif name == "Interrupt":  # Esc: no Stop follows
            for other in list(agents):
                stop_agent(other, t)
            waits.clear()
            enter("your_turn", t, "Interrupted.")
        elif name == "SubagentStart":
            s["helpers"] += 1
            agent_of(e).update(since=t, stopped=None, calls={}, last=None)
        elif name == "SubagentStop":
            stop_agent(key, t)
        elif name == "Notification":
            if e.get("source", "").endswith("_dialog"):
                add_wait(e, "question", e.get("text", ""))
            else:
                waits[:] = [w for w in waits if w["key"][1] is not None]
        elif name == "PermissionRequest":
            agent_of(e)
            if e.get("tool") == "AskUserQuestion":
                add_wait(e, "question", e.get("detail", ""))
            else:
                add_wait(e, "permission", " · ".join(filter(None, (e.get("tool"), e.get("detail")))))
        elif name == "PreToolUse":
            s["calls"] += 1
            a = agent_of(e)
            if a["stopped"] is not None:
                if t - a["stopped"] <= LATE:
                    continue
                a.update(stopped=None, since=t)  # woken without a prompt (a background task)
            if key == MAIN and s["state"] != "working":
                enter("working", t)
            if e.get("tool") == "Skill" and e.get("detail"):
                if e["detail"] not in s["skills"]:
                    s["skills"].append(e["detail"])
                s["versions"][e["detail"]] = e.get("v", "")
            if e.get("id") in closed:
                continue
            # Claude starts a new batch only when the last one is over: an older call
            # still open was refused by a rule, which sends no end event.
            if t - a["newest"] > NEXT:
                a["batch"] = t
            a["newest"] = t
            a["calls"] = {i: c for i, c in a["calls"].items() if c["batch"] == a["batch"]}
            a["last"] = {"tool": e.get("tool"), "detail": e.get("detail", ""), "since": t, "batch": a["batch"]}
            a["calls"][e.get("id")] = a["last"]
            if e.get("tool") == "AskUserQuestion":
                add_wait(e, "question", e.get("detail", ""))
        elif name in ("PostToolUse", "PostToolUseFailure", "PermissionDenied"):
            closed.add(e.get("id"))
            a = agent_of(e)
            call = a["calls"].pop(e.get("id"), None)
            done = (key, e.get("tool"), e.get("detail", ""))
            # Answered: that very call ended, or (a guess) one of a later batch did.
            over = [w for w in waits if w["key"] == done or (
                guess and w["agent"] == key and call and call["batch"] > w["since"] + NEXT)]
            waits[:] = [w for w in waits if w not in over]
            # A refused call gets no end event of its own: drop it with its question.
            for w in over:
                a["calls"] = {i: c for i, c in a["calls"].items() if c["batch"] > w["since"] + NEXT
                              or (c["tool"], c["detail"]) != w["key"][1:]}

    if s["last"]:
        mark(s["last"])
    s["shown"] = shown()
    floor = []
    if s["state"] != "ended":
        for key, a in agents.items():
            if a["stopped"] is not None or (key == MAIN and s["state"] != "working"):
                continue
            call = list(a["calls"].values())[-1] if a["calls"] else None
            floor.append({"name": a["name"], "version": a["version"], "main": key == MAIN, "since": a["since"], "call": call})
    s["floor"] = sorted(floor, key=lambda a: (not a["main"], a["since"]))
    s["waits"] = [{**{k: w[k] for k in ("kind", "since", "who", "text")}, "key": list(w["key"])}
                  for w in waits]
    s["project"] = re.split(r"[\\/]", s["cwd"].rstrip("\\/"))[-1] or "?"
    return s


def resume_block(text):
    """The '- Key: value' lines of a decision log's Resume block, or None."""
    m = re.search(r"^## Resume[ \t]*$(.*?)(?=^## |\Z)", text, re.M | re.S)
    if not m:
        return None
    fields, key = {}, None
    for line in m.group(1).splitlines():
        item = re.match(r"- ([A-Z][\w ]*):\s*(.*)", line)
        if item:
            key = item.group(1)
            fields[key] = item.group(2).strip()
        elif key and line.startswith(" ") and line.strip():
            fields[key] = f"{fields[key]} {line.strip()}".strip()
    return fields


def cases(folders):
    found = {}
    for cwd in folders:
        for base in (Path(cwd), *Path(cwd).parents):  # a session may sit in a subfolder
            logs = base / "docs" / "decisions"
            if logs.is_dir():
                for log in logs.glob("*.md"):
                    found.setdefault(log, base.name)
                break
            if (base / ".git").exists():
                break
    out = []
    for log, project in found.items():
        try:
            fields = resume_block(log.read_text(encoding="utf-8", errors="replace"))
            changed = log.stat().st_mtime
        except OSError:
            continue
        if fields is None or fields.get("Status", "open").lower().startswith("done"):
            continue
        out.append({"topic": log.stem, "project": project, "changed": changed,
                    "mode": fields.get("Mode", "?"), "done": short(fields.get("Done"), 300),
                    "next": short(fields.get("Next"), 300),
                    "waiting": short(fields.get("Waiting on"), 600),
                    "unproven": short(fields.get("Not on server"), 300)})
    return sorted(out, key=lambda c: -c["changed"])


def open_asks():
    """Requests whose hook is still there to take the answer, by id."""
    found = {}
    for path in ASKS.glob("*.ask"):
        try:
            if not fresh(path):
                path.unlink(missing_ok=True)  # its hook was killed
            elif not path.with_suffix(".answer").exists():
                found[path.stem] = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
    return found


def with_asks(session, asks, settled):
    """The session with its answerable requests; settled remembers those that went away."""
    waits, reply = [], None
    for name, ask in asks.items():
        if ask["session"] != session["id"]:
            continue
        if ask["kind"] == "reply":
            if session["state"] == "your_turn":
                reply = {"id": name, "message": ask["message"], "typed": ask.get("typed", False)}
            continue
        key = [ask["agent"], ask["tool"], ask["detail"]]
        mine = (session["id"], *key)
        settled[mine] = max(settled.get(mine, 0), ask["t"])
        about, risks = gist(ask["tool"], ask["input"]) if ask["kind"] == "permission" else ("", [])
        waits.append({"about": about, "risks": risks, "kind": ask["kind"], "since": ask["t"], "who": ask["who"], "key": key, "id": name,
                      "text": " · ".join(filter(None, (ask["tool"], ask["detail"]))), "input": ask["input"]})
    shown = [w["key"] for w in waits]
    for w in session["waits"]:
        # Its request is gone: answered in the terminal, though the tool may still run.
        gone = settled.get((session["id"], *w["key"]), 0) >= w["since"] - 1
        if w["key"] not in shown and not gone:
            waits.append(w)
    return {**session, "waits": waits, "reply": reply}


def status_bar():
    """The status bar command of the managed or the user settings, and their env."""
    env, command = {}, ""
    for path in (SETTINGS, MANAGED / "managed-settings.json", *sorted((MANAGED / "managed-settings.d").glob("*.json"))):
        try:
            found = json.loads(path.read_text(encoding="utf-8"))
            env.update({k: str(v) for k, v in (found.get("env") or {}).items()})
            command = (found.get("statusLine") or {}).get("command") or command
        except (OSError, ValueError, AttributeError):
            continue
    return command, env


def run_status_bar(command, env, session, usd):
    """The text the command prints, given what Claude Code would send it for that
    session. What the page can't know (model, context used) is left out."""
    cwd = session.get("cwd") or str(Path.home())
    sent = {"session_id": session.get("id", ""), "cwd": cwd, "model": {"id": "", "display_name": "Claude"},
            "workspace": {"current_dir": cwd, "project_dir": cwd}, "cost": {"total_cost_usd": usd}}
    child = subprocess.Popen(
        [shutil.which("bash") or "sh", "-c", command], cwd=cwd if os.path.isdir(cwd) else None,
        env={**os.environ, **env, "COLUMNS": "200", "LINES": "50"}, start_new_session=True,
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    try:
        out = child.communicate(json.dumps(sent).encode(), timeout=20)[0].decode("utf-8", "replace")
    except subprocess.TimeoutExpired:
        os.killpg(child.pid, signal.SIGKILL)  # the shell and what it started
        child.communicate()
        return ""
    out = re.sub(r"\x1b\][^\x07\x1b]*(\x07|\x1b\\)|\x1b\[[0-?]*[ -/]*[@-~]", "", out)  # links, colours
    lines = [" ".join(l.split()) for l in out.splitlines()]
    return "" if child.returncode else "\n".join(filter(None, lines))[:600]


def read_budget(session=None, usd=0):
    """The budget script's figures, or another status bar's text, or None."""
    command, env = status_bar()
    if command and BUDGET.name not in command and os.name == "posix":
        try:
            return {"line": run_status_bar(command, env, session or {}, usd)}
        except OSError:
            return {"line": ""}
    if not BUDGET.is_file():
        return None
    try:
        out = subprocess.run([sys.executable, str(BUDGET), "--json"], stdin=subprocess.DEVNULL,
                             capture_output=True, timeout=20).stdout
        found = json.loads(out)
        return found if isinstance(found, dict) else None
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


class Costs:
    """The figures of the cost script, which only rereads what was added."""
    meter = loaded = None

    def read(self, hours):
        try:
            version = COST.stat().st_mtime_ns
            if version != self.loaded:
                script = types.ModuleType("cycle_cost")
                exec(compile(COST.read_text(encoding="utf-8"), str(COST), "exec"), script.__dict__)
                self.meter, self.loaded = script.Meter(), version
            return self.meter.read(time.time(), hours)
        except Exception:  # no script, an older one, or a transcript format it doesn't know
            return None


def watch(reader, field, read, every):
    """Apart from the page's requests: a slow gateway or a first long read must
    not freeze the page. Nothing is read while no page is open."""
    read_at = 0
    while True:
        now = time.time()
        if now - reader.viewed < 10 and now - read_at >= every:
            setattr(reader, field, read())
            read_at = now
        time.sleep(0.5)


def repository(cwd):
    """The folder two chats share when they surely work on the same thing: their
    git repository (a worktree counts as its main one), else the folder itself."""
    here = Path(cwd)
    for base in (here, *here.parents):
        git = base / ".git"
        try:
            if git.is_dir():
                return str(base)
            if git.is_file():
                target = Path(git.read_text(encoding="utf-8").partition("gitdir:")[2].strip())
                if target.parent.name == "worktrees" and target.parent.parent.name == ".git":
                    return str(target.parent.parent.parent)
                return str(base)
        except (OSError, ValueError):
            break
    return "" if here == Path.home() else cwd  # the home folder says nothing


class Reader:
    budget, costs, viewed, latest, folders = None, None, 0, None, ()

    def __init__(self, hours, answers=False):
        self.hours, self.answers, self.cache, self.settled = hours, answers, {}, {}
        self.repositories = {}
        self.version = board_version()  # of the running server, not of a later install

    def state(self):
        now, sessions = time.time(), []
        self.viewed = now
        for path in DATA.glob("*.jsonl"):
            try:
                st = path.stat()
                if now - st.st_mtime > self.hours * 3600:
                    continue
                stamp, cached = (st.st_mtime_ns, st.st_size), self.cache.get(path)
                if not cached or cached[0] != stamp:
                    cached = (stamp, session_state(path.stem, read_events(path)))
                    self.cache[path] = cached
            except OSError:
                continue
            if cached[1]["last"]:
                sessions.append(cached[1])
        sessions.sort(key=lambda s: -s["start"])  # a steady order: cards don't jump around
        self.latest = max(sessions, key=lambda s: s["last"], default=None)
        for s in sessions:
            if s["cwd"] not in self.repositories:
                self.repositories[s["cwd"]] = repository(s["cwd"]) if s["cwd"] else ""
            s["repository"] = self.repositories[s["cwd"]]
        self.folders = folders = {s["cwd"] for s in sessions if s["cwd"]}
        asks = open_asks() if self.answers else {}
        live = [with_asks(s, asks, self.settled) for s in sessions if s["state"] != "ended"]
        return {"now": now, "answers": self.answers, "sessions": live, "cases": cases(sorted(folders)),
                "budget": self.budget, "costs": self.costs,
                "version": self.version, "plain": os.environ.get("AIXLPER_NO_COURT") == "1"}


def board_version():
    try:
        return json.loads((PAGE.parent / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
    except (OSError, ValueError, KeyError):
        return ""


def save_answer(name, given):
    """HTTP status of an answer sent by the page."""
    if not re.fullmatch(r"[0-9a-f]{24}", str(name)) or not isinstance(given, dict):
        return 400
    ask = open_asks().get(name)
    if ask is None:
        return 409  # settled in the terminal, or answered from another tab
    checked = check_answer(ask, given)
    if checked is None:
        return 400
    write_private(ASKS / f"{name}.answer", checked)
    return 200


def keep_alive():
    while True:
        DATA.mkdir(parents=True, exist_ok=True, mode=0o700)
        ALIVE.touch(mode=0o600)
        time.sleep(1)


def make_server(port, hours, token):
    """Takes answers when there is a token, which every data request must then carry."""
    reader, lock = Reader(hours, bool(token)), threading.Lock()

    code_stamp = stamp()  # of the code this server runs, not of a later install

    class Handler(BaseHTTPRequestHandler):
        def refused(self):
            # Local names only: a web site can't reach the page through its own domain.
            host = (self.headers.get("Host") or "").rsplit(":", 1)[0]
            return host not in ("localhost", "127.0.0.1")

        def known(self):
            # A header of our own: another site's page can't send it, even with the secret.
            sent = (self.headers.get("X-Court-Token") or "").encode("utf-8", "replace")
            return hmac.compare_digest(sent, (token or "").encode())

        def do_GET(self):
            path = urlsplit(self.path).path
            if self.refused():
                self.reply(403, "text/plain", b"local access only")
            elif re.fullmatch(r"/([\w-]+\.(html|css|js))?", path):  # never another folder
                file = PAGE / (path[1:] or "index.html")
                if not file.is_file():
                    return self.reply(404, "text/plain", b"not found")
                self.reply(200, KINDS[file.suffix] + "; charset=utf-8", file.read_bytes())
            elif path == "/state" and token and not self.known():
                self.reply(401, "text/plain", b"open the link printed by the server")
            elif path == "/version" and token and self.known():
                self.reply(200, "text/plain", code_stamp.encode())
            elif path == "/workshop" and token:
                if not self.known():
                    return self.reply(401, "text/plain", b"open the link printed by the server")
                shop = workshop()
                body = shop.view(repository, reader.folders) if shop.clone() else None
                self.reply(200, "application/json", json.dumps(body, ensure_ascii=False).encode("utf-8", "replace"))
            elif path == "/state":
                with lock:
                    body = json.dumps(reader.state(), ensure_ascii=False).encode("utf-8", "replace")
                self.reply(200, "application/json", body)
            else:
                self.reply(404, "text/plain", b"not found")

        def do_POST(self):
            self.close_connection = True
            if self.refused() or not token or not self.known():
                return self.reply(403, "text/plain", b"refused")
            if urlsplit(self.path).path == "/stop":
                self.reply(200, "text/plain", b"")
                threading.Thread(target=self.server.shutdown).start()  # it waits for this request
                return None
            if urlsplit(self.path).path not in ("/answer", "/workshop"):
                return self.reply(404, "text/plain", b"not found")
            try:
                size = int(self.headers.get("Content-Length") or 0)
                if not 0 < size <= 200_000:
                    return self.reply(413, "text/plain", b"too long")
                body = json.loads(self.rfile.read(size).decode("utf-8"))
                if urlsplit(self.path).path == "/workshop":
                    shop = workshop()
                    code = shop.change(body, repository, reader.folders) if shop.clone() else 404
                    return self.reply(code, "text/plain", b"")
                with lock:  # one answer per request, even from two tabs
                    code = save_answer(body.get("id"), body.get("answer"))
            except (ValueError, AttributeError):
                code = 400
            self.reply(code, "text/plain", b"")

        def reply(self, code, kind, body):
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")  # no page may wrap the buttons
            self.send_header("Referrer-Policy", "no-referrer")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.reader = reader
    return server


def stamp():
    """Changes with the code and with the board's version, which the page shows."""
    here = Path(__file__)
    code = here.read_bytes() + (here.parent / "workshop.py").read_bytes()
    return hashlib.sha256(code + board_version().encode()).hexdigest()[:16]


def running():
    """The background server's port, secret and version, or None when none answers."""
    try:
        found = json.loads(SERVER.read_text(encoding="utf-8"))
        status, version = call(found, "GET", "/version")
        return {**found, "version": version} if status == 200 else None
    except (OSError, ValueError, KeyError, TypeError, http.client.HTTPException):
        return None


def call(server, method, path):
    link = http.client.HTTPConnection("127.0.0.1", server["port"], timeout=2)
    try:
        link.request(method, path, headers={"Host": "localhost", "X-Court-Token": server["token"]})
        reply = link.getresponse()
        return reply.status, reply.read().decode("utf-8", "replace")
    finally:
        link.close()


def until(check, seconds=5):
    end = time.time() + seconds
    while time.time() < end:
        value = check()
        if value:
            return value
        time.sleep(0.05)
    return None


def link_of(server):
    return f"http://localhost:{server['port']}/#{server['token']}"


def up(port, hours):
    server = running()
    if server and server["version"] != stamp():
        down()  # an update was installed: the page must match the hooks
        server = None
    if not server:
        # The next ports are for when another program holds the first one.
        for candidate in range(port, port + 10):
            child = subprocess.Popen(
                [sys.executable, str(Path(__file__).resolve()), "serve", "--port", str(candidate),
                 "--hours", str(hours)], cwd=Path.home(), start_new_session=True,
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            until(lambda: running() or child.poll() is not None)
            server = running()
            if server:
                break
    if not server:
        sys.exit(f"court-live could not start on ports {port} to {port + 9}")
    sys.stdout.reconfigure(errors="replace")  # a console that can't print the scales
    print(f"⚖️  Court live: {link_of(server)}")


def down():
    server = running()
    if server:
        call(server, "POST", "/stop")
        until(lambda: not running())
    return bool(server)


def serve(port, hours, read_only):
    costs = Costs()
    token = None if read_only else secrets.token_urlsafe(24)
    try:
        server = make_server(port, hours, token)
    except OSError as err:
        sys.exit(f"cannot listen on port {port}: {err.strerror}. Try --port {port + 1}")
    def budget():
        latest = server.reader.latest or {}
        spent = ((server.reader.costs or {}).get("sessions") or {}).get(latest.get("id")) or {}
        return read_budget(latest, spent.get("usd", 0))

    # At most one call a minute: the budget script or the company's API is behind it.
    hidden = re.split(r"[,\s]+", os.environ.get("AIXLPER_LIVE_HIDE", "").lower())
    for name, *args in (("budget", "budget", budget, 60), ("cost", "costs", lambda: costs.read(hours), 2)):
        if name in hidden:
            continue
        threading.Thread(target=watch, args=(server.reader, *args), daemon=True).start()
    if token:
        threading.Thread(target=keep_alive, daemon=True).start()
        write_private(SERVER, {"port": port, "token": token})
        print(f"The court is live: {link_of({'port': port, 'token': token})}  (Ctrl+C to stop)")
        print("Anyone with this link can answer Claude for you: keep it to yourself.", flush=True)
    else:
        print(f"The court is live, read-only: http://localhost:{port}/  (Ctrl+C to stop)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print()
    finally:
        server.server_close()
        if token and token in (SERVER.read_text(encoding="utf-8") if SERVER.exists() else ""):
            SERVER.unlink(missing_ok=True)  # not another server's


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    sub.add_parser("hook")
    sv = sub.add_parser("serve")
    sv.add_argument("--port", type=int, default=8765)
    sv.add_argument("--hours", type=float, default=24, help="hide sessions quiet for longer")
    sv.add_argument("--read-only", action="store_true", help="show only, take no answer")
    sub.add_parser("answer")
    bg = sub.add_parser("up")
    bg.add_argument("--port", type=int, default=8765)
    bg.add_argument("--hours", type=float, default=24)
    sub.add_parser("down")
    args = ap.parse_args()
    if args.command == "hook":
        hook()
    elif args.command == "answer":
        sys.exit(answer())
    elif args.command == "up":
        up(args.port, args.hours)
    elif args.command == "down":
        print("Court live stopped." if down() else "Court live was not running.")
    else:
        serve(args.port, args.hours, args.read_only)


if __name__ == "__main__":
    main()
