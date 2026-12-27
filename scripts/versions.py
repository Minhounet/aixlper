#!/usr/bin/env python3
"""Number the versions of the skills and agents, for the court-live page.

plugins/court-live/versions.json lists the fingerprints each one has had, the
oldest first: version 3 is the third. Nobody picks a number, and the page can
tell which version a session loaded from the installed files alone.

usage: versions.py           # add a version for each skill or agent that changed
       versions.py --check   # exit 1 if one changed without it (used by make validate)
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "plugins" / "court-live"))
from court_live import VERSIONS, fingerprint  # noqa: E402


def main():
    known = json.loads(VERSIONS.read_text(encoding="utf-8")) if VERSIONS.exists() else {}
    found = {"skills": sorted(p.parent for p in ROOT.glob("skills/*/SKILL.md")),
             "agents": sorted(ROOT.glob("global/agents/*.md"))}
    changed = []
    for kind, paths in found.items():
        for path in paths:
            marks = known.setdefault(kind, {}).setdefault(path.stem, [])
            mark = fingerprint(path)
            if marks[-1:] != [mark]:
                marks.append(mark)
                changed.append(f"{path.stem} v{len(marks)}")
    if "--check" in sys.argv[1:]:
        if changed:
            sys.exit("no version yet for: " + ", ".join(changed) + ". Run make versions and commit the result.")
        return
    VERSIONS.write_text(json.dumps(known, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print("New versions: " + (", ".join(changed) or "none"))


if __name__ == "__main__":
    main()
