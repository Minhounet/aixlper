"""The Workshop tab: what to improve in the aixlper skills, for their author.

It gathers the "Improvements" that `ci` leaves in the decision logs of every
project Claude Code knows, and the notes written on the page. One text file holds
the notes and what became of each suggestion, for the page, for improve mode and
for you: ~/.claude/aixlper-notes.md, one line each:

    - [ ] 2026-12-28 tonosaman-deploy: the log is too long
    - [>] 2026-12-28 igiari-tdd (janken): ...      picked for improve mode
    - [x] 2026-12-28 kurae-bash (shop): ...        done, or hidden

It shows only where the skills are linked to a clone (install.sh --link), since
improve mode edits that clone. No skill is ever changed from here.
"""

import hashlib
import json
import os
import re
import threading
import time
from pathlib import Path

HOME = Path.home() / ".claude"
NOTES = HOME / "aixlper-notes.md"
TITLE = "# aixlper: what to improve\n\n"
COMMAND = 'ci "improve: the [>] lines of ~/.claude/aixlper-notes.md"'
OTHER = "other"
LINE = re.compile(r"- \[([ >x])\] (\d{4}-\d\d-\d\d) ([\w-]+)(?: \(([^)]*)\))?: (.+)")
lock = threading.Lock()


def clone():
    """The clone the installed skills are linked to, or None."""
    try:
        path = (HOME / "skills" / "saiban-orchestrator").resolve(strict=True).parent.parent
    except (OSError, RuntimeError):
        return None
    return path if path != HOME.resolve() and (path / "CLAUDE.md").is_file() and (path / "skills").is_dir() else None


def names():
    known = json.loads((Path(__file__).parent / "versions.json").read_text(encoding="utf-8"))
    return sorted(known["skills"]) + sorted(known["agents"])


def suggestions(text, known):
    """The (skill, change) pairs under each "Improvements:" of a decision log. The logs
    are written by hand: a list, numbers, or several in one line."""
    found, lines = [], iter(text.splitlines())
    block = None
    for line in [*lines, "# end"]:
        start = re.match(r"\s*(?:[-*#]+\s*)?\**Improvements\**:\**\s*(.*)|#+\s*Improvements\s*$", line)
        if block is not None and (start or line.startswith("#") or re.match(r"[-*]\s+[A-Z][\w ]{0,30}:", line)
                                  or (block[-1:] == [""] and line.strip() and not re.match(r"\s*([-*]|\(?\d+[.)])\s", line))):
            found += split("\n".join(b for b in block if b), known)
            block = None
        if start:
            block = [start[1].strip()] if start[1] else []
        elif block is not None:
            line = line.strip()
            if line and block and block[-1] and not re.match(r"([-*]|\(?\d+[.)])\s", line):
                block[-1] += " " + line  # a wrapped line
            elif line or block:
                block.append(line)
    return found


def split(block, known):
    either = "|".join(map(re.escape, sorted(known, key=len, reverse=True)))
    heads = list(re.finditer(rf"(?:^|\n|[.;)\"”]\s+)(?:[-*]\s+|\(?\d+[.)]\s*)?[`*]*({either})\b[`*]*(?=[^\n:]{{0,80}}:)", block))
    parts = [(OTHER, line) for line in block[:heads[0].start() if heads else None].split("\n")]
    for i, head in enumerate(heads):
        # Up to the next one, with the closing sign that its search began on.
        end = heads[i + 1].start() + 1 if i + 1 < len(heads) else None
        parts.append((head[1], block[head.end():end]))
    out = []
    for skill, change in parts:
        change = re.sub(r"^\s*([-*]|\(?\d+[.)])\s+", "", change) if skill == OTHER else change.lstrip(" ,:")
        change = " ".join(change.split())
        if not re.fullmatch(r"\W*(none|nothing|aucune?)?\W*", change, re.I):
            out.append((skill, change))
    return out


def key(skill, change):
    return hashlib.sha256(f"{skill}\0{' '.join(change.lower().split())}".encode("utf-8", "replace")).hexdigest()[:16]


def projects(more=()):
    """Every folder Claude Code was used in, from its own list."""
    try:
        listed = json.loads((Path.home() / ".claude.json").read_text(encoding="utf-8")).get("projects") or {}
    except (OSError, ValueError, AttributeError):
        listed = {}
    return sorted({*listed, *more} - {""})


def read_notes():
    try:
        return NOTES.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []


def items(repository, more=()):
    """Everything to improve, once each: the same text in two logs is one item."""
    known, found = names(), {}
    for folder in projects(more):
        try:
            logs = list((Path(folder) / "docs" / "decisions").glob("*.md"))
        except OSError:
            continue
        for log in logs:
            try:
                text, when = log.read_text(encoding="utf-8", errors="replace"), log.stat().st_mtime
            except OSError:
                continue
            for skill, change in suggestions(text, known):
                item = found.setdefault(key(skill, change), {"skill": skill, "text": change, "from": [], "when": when, "state": " "})
                item["when"] = max(when, item["when"])
                name = Path(repository(folder) or folder).name
                if name not in item["from"]:
                    item["from"].append(name)
    for m in filter(None, map(LINE.fullmatch, read_notes())):
        state, day, skill, source, text = m.groups()
        item = found.setdefault(key(skill, text), {
            "skill": skill, "text": text, "from": [source] if source else [], "state": " ",
            "when": time.mktime(time.strptime(day, "%Y-%m-%d")) if day[:2] == "20" else 0, "note": not source})
        item["state"] = state
    return found


def view(repository, more=()):
    found = [{"id": i, **item} for i, item in items(repository, more).items()]
    return {"names": names(), "command": COMMAND, "file": "~/.claude/" + NOTES.name,
            "items": sorted(found, key=lambda i: (i["skill"], -i["when"], i["id"]))}


def write(lines):
    NOTES.parent.mkdir(parents=True, exist_ok=True)
    part = NOTES.with_suffix(".part")
    with os.fdopen(os.open(part, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8", errors="replace") as fh:
        fh.write("\n".join(lines) + "\n")
    os.replace(part, NOTES)


def change(asked, repository, more=()):
    """What the page asked: a new note, or a new state for some items. An HTTP status."""
    act, today = asked.get("do"), time.strftime("%Y-%m-%d")
    with lock:
        lines = read_notes() or TITLE.strip().splitlines() + [""]
        if act == "note":
            skill, text = asked.get("skill"), asked.get("text")
            if not isinstance(text, str) or not text.strip() or skill not in [*names(), OTHER]:
                return 400
            lines.append(f"- [ ] {today} {skill}: {' '.join(text.split())[:2000]}")
        elif act in ("pick", "done", "back") and isinstance(asked.get("ids"), list) and asked["ids"]:
            found, state = items(repository, more), {"pick": ">", "done": "x", "back": " "}[act]
            wanted = [i for i in asked["ids"] if isinstance(i, str) and i in found]
            if not wanted:
                return 409
            left = dict.fromkeys(wanted)
            for n, line in enumerate(lines):
                m = LINE.fullmatch(line)
                if not m:
                    continue
                this = key(m[3], m[5])
                if this in wanted:
                    lines[n] = f"- [{state}]{line[5:]}"
                    left.pop(this, None)
                elif act == "pick" and m[1] == ">":
                    lines[n] = f"- [ ]{line[5:]}"  # a new pick replaces the last one
            for i in left:
                item = found[i]
                source = re.sub(r"[()\n]", " ", ", ".join(item["from"])).strip() or "?"
                lines.append(f"- [{state}] {today} {item['skill']} ({source}): {item['text']}")
        else:
            return 400
        write(lines)
    return 200
