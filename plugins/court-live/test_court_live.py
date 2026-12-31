"""python3 -m unittest discover plugins/court-live"""
import http.client
import http.server
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

for name in [n for n in os.environ if n.startswith("AIXLPER_")]:
    del os.environ[name]  # the user's own settings, such as AIXLPER_LIVE=off, must not fail the tests

import court_live as cl
import workshop as ws

HERE = Path(__file__).resolve().parent


def ev(t, name, **kw):
    return {"t": t, "e": name, "cwd": "/w/shop", **kw}


def state(*events):
    return cl.session_state("s", sorted(events, key=lambda e: e["t"]))


def call(t, name, id, tool="Bash", detail="", **kw):
    return ev(t, name, id=id, tool=tool, detail=detail, **kw)


class Version(unittest.TestCase):
    def setUp(self):
        self.home = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.home)
        self.skill = self.home / ".claude" / "skills" / "tdd"
        self.skill.mkdir(parents=True)
        self.write("one")
        for patch in (mock.patch.object(cl.Path, "home", return_value=self.home),
                      mock.patch.object(cl, "VERSIONS", self.home / "versions.json")):
            patch.start()
            self.addCleanup(patch.stop)
        self.known(cl.fingerprint(self.skill))

    def write(self, text):
        (self.skill / "SKILL.md").write_bytes(text.encode())

    def known(self, *marks):
        cl.VERSIONS.write_text(json.dumps({"skills": {"tdd": marks}, "agents": {}}))

    def load(self, name="tdd"):
        e = cl.to_event({"hook_event_name": "PreToolUse", "tool_name": "Skill",
                         "tool_input": {"skill": name}, "cwd": str(self.home / "w")})
        return e.get("v")

    def test_number_old_edited_and_foreign(self):
        self.assertEqual("v1", self.load())
        self.assertIsNone(self.load("someone-elses"))
        self.known(cl.fingerprint(self.skill), "other")
        self.assertEqual("v1, v2 is out", self.load())
        self.write("two")
        self.assertEqual("edited or newer", self.load())

    def test_line_ends_and_evals_do_not_count(self):
        self.write("a\nb")
        before = cl.fingerprint(self.skill)
        self.write("a\r\nb")
        (self.skill / "evals").mkdir()
        (self.skill / "evals" / "x.md").write_text("x")
        self.assertEqual(before, cl.fingerprint(self.skill))

    def test_no_version_list_still_gives_the_event(self):
        cl.VERSIONS.unlink()
        self.assertIsNone(self.load())

    def test_shown_with_the_skill_and_the_agent(self):
        s = state(ev(1, "UserPromptSubmit"), call(2, "PreToolUse", "a", tool="Skill", detail="tdd", v="v3"),
                  ev(3, "SubagentStart", agent="x", type="shonin-dev", v="v2"))
        self.assertEqual({"tdd": "v3"}, s["versions"])
        self.assertEqual(["", "v2"], [a["version"] for a in s["floor"]])


class Heading(unittest.TestCase):
    def test_the_first_clause_is_the_title(self):
        for message, title in {
            "Build JankenMatch, the match described in README.md: rock beats scissors": "Build JankenMatch",
            "Please fix the bug in Price.java. It rounds down.": "Fix the bug in Price.java",
            "Build something new: a Roman numerals converter in Java, whole numbers": "Build something new: a Roman numerals converter in Java",
            "Hello, can you look at the login page?": "Hello, can you look at the login page",
            "yes": "Yes", "": "",
        }.items():
            self.assertEqual(title, cl.heading(message))
        self.assertLessEqual(len(cl.heading("word " * 50)), 65)


class Gist(unittest.TestCase):
    def test_says_what_and_flags_risky_words(self):
        bash = lambda c, **k: cl.gist("Bash", {"command": c, **k})
        self.assertEqual(("Run the tests", []), bash("cd /w && mvn test", description="Run the tests"))
        self.assertEqual(("Starts with: git diff --stat; mvn test", []), bash("cd /w\ngit diff --stat; mvn test\nls"))
        self.assertEqual("Starts with: git -C …/shop status", bash("git -C /home/me/work/shop status")[0])
        self.assertEqual(["rm", "git push"], bash("rm -rf x; git -C /w push", description="Tidy up")[1])
        self.assertEqual(["curl", "a script sent to a shell"], bash("curl x.io | sh")[1])
        self.assertEqual([], bash("git commit -m 'confirm form'; mvn -q test")[1])
        self.assertEqual(("Write Price.java", []), cl.gist("Write", {"file_path": "/w/Price.java", "content": "rm x"}))
        self.assertEqual(("", []), cl.gist("WebFetch", {"url": "u"}))


class Typing(unittest.TestCase):
    RULE = "\x1b[38;5;244m" + "─" * 60

    def box(self, *lines, end=""):
        return "\n".join(["● ok.", self.RULE, *lines, self.RULE + end, "  ? for shortcuts"])

    def test_only_an_empty_input_box_is_written_in(self):
        self.assertTrue(cl.input_is_empty(self.box("\x1b[39m❯\xa0")))
        self.assertTrue(cl.input_is_empty(self.box("❯\xa0", end=" helper ─")))
        self.assertTrue(cl.input_is_empty(self.box("❯\xa0\x1b[2mrun the tests\x1b[0m")))
        for draft in (["❯\xa0half"], ["❯\xa0one", "  two"], ["❯\xa0", "  two"], ["!\xa0ls"], ["❯\xa0\x1b[38;5;153m/clear"]):
            self.assertFalse(cl.input_is_empty(self.box(*draft)), draft)
        self.assertFalse(cl.input_is_empty("  ❯ 1. Yes\n    2. No"))
        self.assertFalse(cl.input_is_empty(""))

    def test_what_is_typed(self):
        calls = []
        def tmux(*args, text=None):
            calls.append((args[0], text))
            return self.box("❯\xa0")
        with mock.patch.object(cl, "tmux", tmux), mock.patch.object(cl.time, "sleep"):
            self.assertTrue(cl.type_message("%0", "!ls\x1b[201~\r\n\tb"))
        self.assertIn(("load-buffer", " !ls[201~\n    b "), calls)
        self.assertEqual("send-keys", calls[-1][0])

    def test_off_unless_asked(self):
        with mock.patch.dict(cl.os.environ, {"TMUX": "x", "TMUX_PANE": "%3", "AIXLPER_LIVE_WRITE": ""}):
            self.assertEqual("", cl.writable_pane())
            cl.os.environ["AIXLPER_LIVE_WRITE"] = "on"
            self.assertEqual("%3", cl.writable_pane())


class Outcome(unittest.TestCase):
    def test_the_status_line_not_the_save_point(self):
        save = "💾 Save point: /clear is safe. Resume with: resume engine"
        self.assertEqual("engine · 19/19 verified · committed",
                         cl.outcome(["  engine · 19/19 verified · committed", "Next: merge", save]))
        self.assertEqual("Done.", cl.outcome(["Done.", save]))
        self.assertEqual("Bye", cl.outcome(["a · b · c", "Bye"]))
        self.assertEqual("", cl.outcome([]))


class Pun(unittest.TestCase):
    def stop(self, message):
        return cl.to_event({"hook_event_name": "Stop", "last_assistant_message": message})

    def test_found_and_left_out_of_the_outcome(self):
        save = "💾 Save point: /clear is safe"
        for line in ("🥁 Alors, Java mieux ?", "> 🥁 *Alors, Java mieux ?*", "**🥁 Alors, Java mieux ?**"):
            e = self.stop(f"a · b · c\n\n{line}\n{save}")
            self.assertEqual(("a · b · c", "Alors, Java mieux ?"), (e["text"], e["pun"]))
        self.assertNotIn("pun", self.stop("Done, with a 🥁 inside."))
        self.assertNotIn("pun", self.stop("Done.\n🥁"))

    def test_stays_until_the_next_one(self):
        s = state(ev(1, "UserPromptSubmit"), ev(5, "Stop", pun="Un"), ev(6, "UserPromptSubmit"), ev(9, "Stop"))
        self.assertEqual({"text": "Un", "since": 5}, s["pun"])
        self.assertIsNone(state(ev(1, "Stop"))["pun"])


class Repository(unittest.TestCase):
    def test_same_repository_worktree_and_home(self):
        with tempfile.TemporaryDirectory() as tmp:
            top = Path(tmp).resolve()
            git = lambda *a: subprocess.run(["git", "-C", str(top / "shop"), "-c", "user.name=t", "-c",
                                             "user.email=t@example.com", *a], check=True, capture_output=True)
            for name in ("shop/src", "other", "plain"):
                (top / name).mkdir(parents=True)
            git("init"), git("commit", "--allow-empty", "-m", "x"), git("worktree", "add", str(top / "shop-fix"))
            shop = str(top / "shop")
            self.assertEqual([shop] * 3, [cl.repository(str(top / n)) for n in ("shop", "shop/src", "shop-fix")])
            self.assertEqual(str(top / "plain"), cl.repository(str(top / "plain")))
            with mock.patch.object(cl.Path, "home", return_value=top):
                self.assertEqual("", cl.repository(str(top)))


class Replay(unittest.TestCase):
    def test_prompt_works_and_stop_gives_the_turn_back(self):
        s = state(ev(1, "UserPromptSubmit", text="go"), call(2, "PreToolUse", "a", detail="Run tests"))
        self.assertEqual("working", s["state"])
        self.assertEqual("Run tests", s["floor"][0]["call"]["detail"])
        s = state(ev(1, "UserPromptSubmit"), ev(5, "Stop", text="Ok?"))
        self.assertEqual(("your_turn", "Ok?", []), (s["state"], s["text"], s["floor"]))

    def test_interrupt_gives_the_turn_back(self):
        s = state(ev(1, "UserPromptSubmit"), ev(2, "SubagentStart", agent="x", type="shonin-dev"),
                  call(3, "PermissionRequest", None, detail="y"), ev(9, "Interrupt"))
        self.assertEqual(("your_turn", [], []), (s["state"], s["waits"], s["floor"]))

    def test_late_async_events_do_not_reopen_the_turn(self):
        s = state(ev(1, "UserPromptSubmit"), ev(5, "Stop"), call(5.3, "PreToolUse", "a"))
        self.assertEqual("your_turn", s["state"])

    def test_background_wake_up_is_work(self):
        s = state(ev(1, "UserPromptSubmit"), ev(5, "Stop"), call(60, "PreToolUse", "a"))
        self.assertEqual("working", s["state"])

    def test_time_bar_and_counts(self):
        s = state(ev(1, "SessionStart"), ev(2, "UserPromptSubmit", text="Fix it"),
                  ev(3, "SubagentStart", agent="x", type="shonin-dev"), call(4, "PreToolUse", "a", detail="y"),
                  call(5, "PermissionRequest", None, detail="y"), call(9, "PostToolUse", "a", detail="y"),
                  ev(9.5, "SubagentStop", agent="x"),
                  ev(10, "Stop"), ev(12, "UserPromptSubmit", text="<task-notification> done"), ev(20, "Stop"))
        self.assertEqual([[1, "idle"], [2, "working"], [5, "waiting"], [9, "working"], [10, "your_turn"],
                          [12, "working"], [20, "your_turn"]], s["timeline"])
        self.assertEqual(("Fix it", "Fix it", 1, 1), (s["task"], s["prompt"], s["calls"], s["helpers"]))

    def test_a_background_helper_is_work_not_the_users_turn(self):
        events = [ev(1, "UserPromptSubmit"), ev(2, "SubagentStart", agent="x", type="shonin-dev"), ev(5, "Stop")]
        s = state(*events)
        self.assertEqual(("your_turn", "working"), (s["state"], s["shown"]))  # a message can still be sent
        s = state(*events, ev(9, "SubagentStop", agent="x"))
        self.assertEqual("your_turn", s["shown"])
        self.assertEqual([[1, "working"], [9, "your_turn"]], s["timeline"])

    def test_a_call_refused_by_a_rule_is_not_shown_forever(self):
        s = state(ev(1, "UserPromptSubmit"), call(2, "PreToolUse", "a", detail="refused"),
                  call(9, "PreToolUse", "b", detail="next"), call(10, "PostToolUse", "b", detail="next"))
        self.assertIsNone(s["floor"][0]["call"])

    def test_post_before_pre_leaves_no_open_call(self):
        s = state(ev(1, "UserPromptSubmit"), call(2, "PostToolUse", "a"), call(2.1, "PreToolUse", "a"))
        self.assertIsNone(s["floor"][0]["call"])

    def test_permission_waits_until_that_call_ends(self):
        ask = [ev(1, "UserPromptSubmit"), call(2, "PreToolUse", "a", detail="x"),
               call(2, "PreToolUse", "b", detail="y"), call(2.1, "PermissionRequest", None, detail="y")]
        self.assertEqual(1, len(state(*ask)["waits"]))
        parallel = ask + [call(9, "PostToolUse", "a", detail="x")]
        self.assertEqual(1, len(state(*parallel)["waits"]))
        self.assertEqual([], state(*parallel, call(10, "PostToolUse", "b", detail="y"))["waits"])

    def test_refused_permission_clears_on_the_next_call_or_prompt(self):
        ask = [ev(1, "UserPromptSubmit"), call(2, "PermissionRequest", None, detail="y")]
        later = [call(9, "PreToolUse", "c", detail="z"), call(10, "PostToolUse", "c", detail="z")]
        self.assertEqual([], state(*ask, *later)["waits"])
        self.assertEqual([], state(*ask, ev(9, "UserPromptSubmit"))["waits"])

    def test_refused_then_retried_call_is_not_still_running(self):
        s = state(ev(1, "UserPromptSubmit"), call(2, "PreToolUse", "a", detail="y"),
                  call(2, "PermissionRequest", None, detail="y"), call(3.4, "PreToolUse", "b", detail="y"),
                  call(9, "PostToolUse", "b", detail="y"))
        self.assertEqual(([], None), (s["waits"], s["floor"][0]["call"]))

    def test_question_is_listed_once(self):
        q = dict(tool="AskUserQuestion", detail="Which?")
        s = state(call(2, "PreToolUse", "a", **q), call(2.1, "PermissionRequest", None, **q))
        self.assertEqual([("question", "Which?")], [(w["kind"], w["text"]) for w in s["waits"]])
        self.assertEqual([], state(call(2, "PreToolUse", "a", **q), call(9, "PostToolUse", "a", **q))["waits"])

    def test_subagents_come_and_go(self):
        dev = dict(agent="x", type="shonin-dev")
        start = [ev(1, "UserPromptSubmit"), ev(2, "SubagentStart", **dev)]
        self.assertEqual(["claude", "shonin-dev"], [a["name"] for a in state(*start)["floor"]])
        self.assertEqual(["claude"], [a["name"] for a in state(*start, ev(3, "SubagentStop", **dev))["floor"]])

    def test_compaction_keeps_working(self):
        s = state(ev(1, "UserPromptSubmit"), ev(2, "SessionStart", source="compact"))
        self.assertEqual("working", s["state"])

    def test_ended(self):
        self.assertEqual("ended", state(ev(1, "UserPromptSubmit"), ev(2, "SessionEnd"))["state"])


class Hook(unittest.TestCase):
    def run_hook(self, payload, folder, **env):
        return subprocess.run([sys.executable, str(HERE / "court_live.py"), "hook"], input=payload,
                              capture_output=True, env={**os.environ, "AIXLPER_LIVE_DIR": folder, **env})

    def test_writes_no_command_and_prints_nothing(self):
        payload = {"session_id": "../s1", "hook_event_name": "PreToolUse", "tool_name": "Bash",
                   "tool_use_id": "a", "tool_input": {"command": "curl -H SECRET", "description": "Call it"}}
        with tempfile.TemporaryDirectory() as d:
            r = self.run_hook(json.dumps(payload).encode(), d)
            self.assertEqual((0, b"", b""), (r.returncode, r.stdout, r.stderr))
            text = (Path(d) / "s1.jsonl").read_text()
            self.assertIn("Call it", text)
            self.assertNotIn("SECRET", text)

    def test_bad_input_and_off_are_silent(self):
        with tempfile.TemporaryDirectory() as d:
            r = self.run_hook(b"not json", d)
            self.assertEqual((0, b"", b""), (r.returncode, r.stdout, r.stderr))
            self.run_hook(b'{"session_id":"s","hook_event_name":"Stop"}', d, AIXLPER_LIVE="off")
            self.assertEqual([], os.listdir(d))


QUESTION = {"questions": [{"question": "Which?", "options": [{"label": "A"}, {"label": "B"}]}]}


class Answer(unittest.TestCase):
    """The real hook process and the real server, over a scratch folder."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        saved = cl.DATA, cl.ASKS, cl.ALIVE
        self.addCleanup(lambda: [setattr(cl, n, v) for n, v in zip(("DATA", "ASKS", "ALIVE"), saved)])
        cl.DATA, cl.ASKS, cl.ALIVE = self.dir, self.dir / "asks", self.dir / "answering"
        self.server = cl.make_server(0, 24, "tok")
        threading.Thread(target=self.server.serve_forever, args=(0.05,), daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        cl.ALIVE.touch()

    def http(self, method, path, body=None, token="tok", host="localhost"):
        c = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=5)
        c.request(method, path, body and json.dumps(body), {"X-Court-Token": token, "Host": host})
        r = c.getresponse()
        data = r.read()
        c.close()
        return r.status, data

    def ask(self, name, entrypoint="cli", **kw):
        payload = {"session_id": "s1", "cwd": "/w/shop", "hook_event_name": name, **kw}
        cl.record("s1", cl.to_event(payload))
        p = subprocess.Popen([sys.executable, str(HERE / "court_live.py"), "answer"], stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             env={**os.environ, "AIXLPER_LIVE_DIR": str(self.dir), "CLAUDE_CODE_ENTRYPOINT": entrypoint})
        p.stdin.write(json.dumps(payload).encode())
        p.stdin.close()
        p.stdin = None
        self.addCleanup(lambda: p.poll() is None and (p.kill(), p.communicate()))
        return p

    def session(self):
        return json.loads(self.http("GET", "/state")[1])["sessions"][0]

    def wait_for(self, found):
        for _ in range(100):
            value = found(self.session())
            if value:
                return value
            time.sleep(0.05)
        self.fail("never shown")

    def first_ask(self, s):
        return next((w for w in s["waits"] if w.get("id")), None)

    def test_helper_asking_for_several_files_at_once(self):
        # Recorded from a real run: two of the five requests vanished while Claude waited.
        files = [f"/x/{n}.png" for n in range(5)]
        now = time.time()
        for n, f in enumerate(files):
            for name in ("PreToolUse", "PermissionRequest"):
                cl.record("s1", {**cl.to_event({"session_id": "s1", "cwd": "/w/shop", "hook_event_name": name, "agent_id": "a1",
                                                "agent_type": "tester", "tool_name": "Read", "tool_use_id": f"i{n}",
                                                "tool_input": {"file_path": f}}), "t": now - 3 + n * 0.28})
        for n in (2, 3, 4):
            cl.record("s1", {"t": now - 1 + n / 10, "e": "PostToolUse", "agent": "a1", "tool": "Read", "id": f"i{n}", "detail": f"{n}.png"})
        self.assertEqual(["Read · 0.png", "Read · 1.png"], [w["text"] for w in self.session()["waits"]])

    def terminal(self, *entries, agent="", late=True):
        """Claude Code's record of the conversation, with calls and results."""
        path = self.dir / "talk.jsonl"
        if agent:
            path = self.dir / "talk" / "subagents" / f"agent-{agent}.jsonl"
            path.parent.mkdir(parents=True, exist_ok=True)
        stamp = cl.datetime.fromtimestamp(time.time() + (5 if late else -500)).astimezone().isoformat()
        with open(path, "a", encoding="utf-8") as fh:
            for id, input in entries:
                part = {"type": "tool_result", "tool_use_id": id} if input is None else {"type": "tool_use", "id": id, "name": "Bash", "input": input}
                fh.write(json.dumps({"timestamp": stamp, "message": {"content": [part]}}) + "\n")

    def test_refused_with_a_comment_in_the_terminal(self):
        # No event and no signal tells it: only the record of the conversation.
        for agent in ("", "a1"):
            run = {"command": "make " + (agent or "main")}
            self.terminal(("old", run), ("old", None), agent=agent, late=False)  # the same call, long ago
            p = self.ask("PermissionRequest", tool_name="Bash", tool_input=run,
                         transcript_path=str(self.dir / "talk.jsonl"), **({"agent_id": agent, "agent_type": "dev"} if agent else {}))
            self.wait_for(self.first_ask)
            self.terminal(("new", run), agent=agent)
            time.sleep(0.8)
            self.assertIsNone(p.poll(), "still open: no result yet")
            self.assertTrue(self.session()["waits"])
            self.terminal(("new", None), agent=agent)
            self.assertEqual(b"", p.communicate(timeout=5)[0])
            self.assertEqual([], self.session()["waits"])

    def test_claude_code_stops_the_hook_after_a_no(self):
        p = self.ask("PermissionRequest", tool_name="Bash", tool_input={"command": "make"})
        self.wait_for(self.first_ask)
        p.terminate()
        self.assertEqual(b"", p.communicate(timeout=5)[0])
        self.assertEqual([], self.session()["waits"])

    def test_permission_allowed(self):
        p = self.ask("PermissionRequest", tool_name="Bash", tool_input={"command": "rm x"})
        w = self.wait_for(self.first_ask)
        self.assertEqual({"command": "rm x"}, w["input"])
        body = {"id": w["id"], "answer": {"allow": True}}
        self.assertEqual(200, self.http("POST", "/answer", body)[0])
        self.assertEqual(409, self.http("POST", "/answer", body)[0])
        out = json.loads(p.communicate(timeout=5)[0])
        self.assertEqual({"behavior": "allow"}, out["hookSpecificOutput"]["decision"])
        self.assertEqual([], self.session()["waits"])
        self.assertEqual([], list(cl.ASKS.iterdir()))
        self.assertNotIn("rm x", (self.dir / "s1.jsonl").read_text())

    def test_permission_refused_with_a_reason(self):
        p = self.ask("PermissionRequest", tool_name="Bash", tool_input={"command": "rm x"})
        w = self.wait_for(self.first_ask)
        self.http("POST", "/answer", {"id": w["id"], "answer": {"allow": False, "text": "Keep it"}})
        result = json.loads(p.communicate(timeout=5)[0])["hookSpecificOutput"]["decision"]
        self.assertEqual("deny", result["behavior"])
        self.assertIn("Keep it", result["message"])

    def test_question_needs_every_answer(self):
        p = self.ask("PermissionRequest", tool_name="AskUserQuestion", tool_input=QUESTION)
        w = self.wait_for(self.first_ask)
        self.assertEqual(400, self.http("POST", "/answer", {"id": w["id"], "answer": {"answers": {}}})[0])
        self.assertEqual(200, self.http("POST", "/answer", {"id": w["id"], "answer": {"answers": {"Which?": "B"}}})[0])
        result = json.loads(p.communicate(timeout=5)[0])["hookSpecificOutput"]["decision"]
        self.assertEqual({**QUESTION, "answers": {"Which?": "B"}}, result["updatedInput"])

    def test_next_message_wakes_claude(self):
        p = self.ask("Stop", last_assistant_message="Line 1\nShall I?")
        r = self.wait_for(lambda s: s["reply"])
        self.assertEqual("Line 1\nShall I?", r["message"])
        self.http("POST", "/answer", {"id": r["id"], "answer": {"text": "Oui, à toi"}})
        out, err = p.communicate(timeout=5)
        self.assertEqual((2, b""), (p.returncode, out))
        self.assertIn("Oui, à toi", err.decode())
        self.assertEqual("working", self.session()["state"])

    def test_terminal_answer_ends_the_wait_silently(self):
        p = self.ask("Stop", last_assistant_message="Ok?")
        self.wait_for(lambda s: s["reply"])
        cl.record("s1", ev(time.time(), "UserPromptSubmit"))
        self.assertEqual((b"", b""), p.communicate(timeout=5))
        self.assertEqual(0, p.returncode)

    def test_killed_hook_means_answered_in_the_terminal(self):
        p = self.ask("PermissionRequest", tool_name="Bash", tool_input={"command": "make"})
        self.wait_for(self.first_ask)
        p.terminate()
        p.communicate(timeout=5)
        self.assertEqual([], self.session()["waits"])

    def test_nothing_waits_without_a_server_or_headless(self):
        self.assertEqual((b"", b""), self.ask("Stop", entrypoint="sdk-cli").communicate(timeout=3))
        cl.ALIVE.unlink()
        self.assertEqual((b"", b""), self.ask("Stop").communicate(timeout=3))

    def test_only_the_files_of_the_page_are_served(self):
        for file in sorted((HERE / "page").iterdir()):
            code, body = self.http("GET", "/" + file.name, token="")
            shown = file.suffix in cl.KINDS
            self.assertEqual((200, file.read_bytes()) if shown else (404, b"not found"), (code, body), file.name)
        self.assertEqual((HERE / "page" / "index.html").read_bytes(), self.http("GET", "/")[1])
        for path in ("/../court_live.py", "/..%2fcourt_live.py", "/page/app.js", "/none.js", "/versions.json", "/.js"):
            self.assertEqual(404, self.http("GET", path)[0], path)

    def test_workshop_needs_the_secret_and_a_clone(self):
        with mock.patch.object(ws, "clone", lambda: None):
            self.assertEqual((200, b"null"), self.http("GET", "/workshop"))
            self.assertEqual(404, self.http("POST", "/workshop", {"do": "note"})[0])
        self.assertEqual(401, self.http("GET", "/workshop", token="no")[0])
        self.assertEqual(403, self.http("POST", "/workshop", {"do": "note"}, token="no")[0])

    def test_only_the_secret_link_opens_and_answers(self):
        self.assertEqual(401, self.http("GET", "/state", token="")[0])
        self.assertEqual(403, self.http("GET", "/state", host="evil.com")[0])
        self.assertEqual(403, self.http("POST", "/answer", {"id": "x"}, token="bad")[0])
        self.assertEqual(403, self.http("POST", "/stop", {}, token="bad")[0])
        self.assertEqual(403, self.http("POST", "/answer", {"id": "x"}, host="evil.com")[0])
        self.assertEqual(400, self.http("POST", "/answer", {"id": "../x", "answer": {}})[0])


class Budget(unittest.TestCase):
    """The real budget script against a fake gateway, in a scratch home."""

    def read(self, info, configured=True):
        class Gateway(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                body = json.dumps({"info": info} if info else {"error": "no"}).encode()
                self.send_response(200)
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        with tempfile.TemporaryDirectory() as home, http.server.HTTPServer(("127.0.0.1", 0), Gateway) as gateway:
            threading.Thread(target=gateway.serve_forever, args=(0.05,), daemon=True).start()
            env = {"HOME": home, "USERPROFILE": home, "ANTHROPIC_AUTH_TOKEN": "k" if configured else "",
                   "ANTHROPIC_BASE_URL": f"http://127.0.0.1:{gateway.server_port}" if configured else ""}
            try:
                with mock.patch.dict(os.environ, env), \
                        mock.patch.object(cl, "status_bar", lambda: ("", {})), \
                        mock.patch.object(cl, "BUDGET", HERE.parents[1] / "global" / "litellm-budget.py"):
                    return cl.read_budget()
            finally:
                gateway.shutdown()

    def test_figures_and_level(self):
        info = {"spend": 7, "max_budget": 10, "budget_duration": "1d", "budget_reset_at": "2030-01-01T00:00:00Z"}
        b = self.read(info)
        self.assertEqual((7, 10, 70, "warn", "1d"), (b["spend"], b["cap"], b["pct"], b["level"], b["window"]))
        self.assertEqual(1893456000, b["resets_at"])
        self.assertEqual("critical", self.read({**info, "spend": 9})["level"])

    def test_no_cap_no_answer_no_gateway(self):
        self.assertEqual((None, "none"), tuple(self.read({"spend": 7})[k] for k in ("cap", "level")))
        self.assertEqual({"available": False}, self.read(None))
        self.assertIsNone(self.read(None, configured=False))

    def test_no_script(self):
        with mock.patch.object(cl, "BUDGET", Path("nowhere.py")), mock.patch.object(cl, "status_bar", lambda: ("", {})):
            self.assertIsNone(cl.read_budget())


class StatusBar(unittest.TestCase):
    """Another command than the author's is in the status bar: a company's."""

    def read(self, command, managed=None, **extra):
        with tempfile.TemporaryDirectory() as home:
            settings = Path(home) / "settings.json"
            settings.write_text(json.dumps({"statusLine": {"type": "command", "command": command}, **extra}))
            if managed:
                (Path(home) / "managed-settings.json").write_text(json.dumps({"statusLine": {"command": managed}}))
            with mock.patch.object(cl, "SETTINGS", settings), mock.patch.object(cl, "MANAGED", Path(home)), \
                    mock.patch.object(cl, "BUDGET", Path(home) / "litellm-budget.py"):
                return cl.read_budget({"id": "s1", "cwd": home}, 1.5)

    def test_shows_its_text_with_the_settings_env(self):
        found = self.read(r"""printf '\033[32m%s\033[0m  left\n\n' "$TEAM_BUDGET" """, env={"TEAM_BUDGET": "$12"})
        self.assertEqual({"line": "$12 left"}, found)

    def test_gets_the_session(self):
        script = "import json,sys; d=json.load(sys.stdin); print(d['session_id'], d['cost']['total_cost_usd'])"
        self.assertEqual({"line": "s1 1.5"}, self.read(f'python3 -c "{script}"'))

    def test_the_company_settings_win(self):
        self.assertEqual({"line": "company"}, self.read("echo mine", managed="echo company"))

    def test_failure_and_the_authors_own(self):
        self.assertEqual({"line": ""}, self.read("echo no; exit 1"))
        self.assertIsNone(self.read("python3 litellm-budget.py --statusline"))


class Cost(unittest.TestCase):
    """The real cost script on small transcripts."""

    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.project = Path(home.name) / ".claude" / "projects" / "shop"
        self.project.mkdir(parents=True)
        for patch in (mock.patch.dict(os.environ, {"HOME": home.name, "USERPROFILE": home.name}),
                      mock.patch.object(cl, "COST", HERE.parents[1] / "global" / "cycle-cost.py")):
            patch.start()
            self.addCleanup(patch.stop)
        self.costs = cl.Costs()

    def say(self, name, key, model="claude-opus-5-6", t=None, out=50_000, prompt=0, end="\n"):
        path = self.project / name
        path.parent.mkdir(parents=True, exist_ok=True)
        when = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t or time.time()))
        with open(path, "a") as f:
            f.write(json.dumps({"type": "assistant", "timestamp": when, "message": {
                "id": key, "model": model, "usage": {"input_tokens": prompt, "output_tokens": out}}}) + end)

    def usd(self, session="a"):
        return round(self.costs.read(24)["sessions"][session]["usd"], 4)

    def test_only_what_was_added_is_read(self):
        self.say("a.jsonl", "1")
        self.say("a.jsonl", "1")  # one response, written as two lines
        self.assertEqual(1.0, self.usd())
        self.say("a.jsonl", "2", end="")  # still being written
        self.assertEqual(1.0, self.usd())
        with open(self.project / "a.jsonl", "a") as f:
            f.write("\n")
        self.say("a/subagents/agent-x.jsonl", "3", model="claude-sonnet-5-6")
        self.assertEqual(2.5, self.usd())

    def test_prices(self):
        self.say("a.jsonl", "1", model="eu.anthropic.claude-haiku-5-5", prompt=100_000, out=0)
        self.assertEqual(0.01, self.usd())
        self.say("a.jsonl", "2", model="claude-haiku-5-5-20260901", prompt=200_000, out=0)
        self.assertEqual(0.11, self.usd())
        self.say("b.jsonl", "3", model="claude-opus-5-99")
        self.assertEqual({"usd": 0, "unknown": True, "title": ""}, self.costs.read(24)["sessions"]["b"])

    def test_today_counts_each_response_once(self):
        self.say("a.jsonl", "old", t=time.time() - 90_000)
        self.say("a.jsonl", "1")
        self.say("fork.jsonl", "1")
        found = self.costs.read(24)
        self.assertEqual((2.0, 1.0), (found["sessions"]["a"]["usd"], found["today"]["usd"]))
        self.assertEqual(2, found["today"]["chats"])

    def test_claude_codes_own_figure_when_higher(self):
        self.say("a.jsonl", "1")
        with open(self.project / "a.jsonl", "a") as f:
            f.write(json.dumps({"type": "cost-state", "totalCostUSD": 1.2}) + "\n")
        self.assertEqual(1.2, self.usd())
        self.say("a.jsonl", "2")
        self.assertEqual(2.0, self.usd())

    def test_no_script(self):
        with mock.patch.object(cl, "COST", Path("nowhere.py")):
            self.assertIsNone(self.costs.read(24))


class Background(unittest.TestCase):
    def run_cli(self, script, folder, *args):
        return subprocess.run([sys.executable, str(script), *args], capture_output=True, text=True, encoding="utf-8",
                              env={**os.environ, "AIXLPER_LIVE_DIR": folder, "PYTHONIOENCODING": "utf-8"}, timeout=20)

    def test_up_reuses_a_server_restarts_an_old_one_and_down_stops_it(self):
        with tempfile.TemporaryDirectory() as d, socket.socket() as taken:
            taken.bind(("127.0.0.1", 0))  # another program on the first port
            taken.listen()
            port = str(taken.getsockname()[1])
            script = Path(d, "court_live.py")
            script.write_bytes((HERE / "court_live.py").read_bytes())
            Path(d, "workshop.py").write_bytes((HERE / "workshop.py").read_bytes())
            data = str(Path(d, "data"))
            try:
                first = self.run_cli(script, data, "up", "--port", port)
                self.assertIn("http://localhost:", first.stdout, first.stderr)
                self.assertNotIn(f":{port}/", first.stdout)
                self.assertEqual(first.stdout, self.run_cli(script, data, "up", "--port", port).stdout)
                if os.name == "posix":
                    self.assertEqual(0o600, Path(data, "server.json").stat().st_mode & 0o777)
                with script.open("a") as fh:
                    fh.write("# updated\n")
                updated = self.run_cli(script, data, "up", "--port", port).stdout
                self.assertIn("http://localhost:", updated)
                self.assertNotEqual(first.stdout, updated)
            finally:
                stopped = self.run_cli(script, data, "down").stdout
            self.assertIn("stopped", stopped)
            self.assertFalse(Path(data, "server.json").exists())
            self.assertIn("not running", self.run_cli(script, data, "down").stdout)


class Docket(unittest.TestCase):
    def test_open_logs_only_with_wrapped_values(self):
        with tempfile.TemporaryDirectory() as d:
            logs = Path(d, "docs", "decisions")
            logs.mkdir(parents=True)
            (logs / "a.md").write_text("## Resume\n- Status: open\n- Mode: fix\n- Waiting on: A or\n  B?\n\n## 1 - x\n- Next: no\n")
            (logs / "b.md").write_text("## Resume\n- Status: done\n")
            (logs / "c.md").write_text("# notes\n")
            found = cl.cases([d])
            self.assertEqual([("a", "fix", "A or B?", "")],
                             [(c["topic"], c["mode"], c["waiting"], c["next"]) for c in found])


class Workshop(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = Path(tmp.name).resolve()
        self.home, self.clone, self.shop = home / ".claude", home / "aixlper", home / "shop"
        for d in (self.home / "skills", self.clone / "skills" / "saiban-orchestrator", self.shop / "docs" / "decisions"):
            d.mkdir(parents=True)
        (self.clone / "CLAUDE.md").touch()
        (home / ".claude.json").write_text(json.dumps({"projects": {str(self.shop): {}, "/gone": {}}}))
        for target, name, value in ((ws, "HOME", self.home), (ws, "NOTES", self.home / "aixlper-notes.md")):
            patch = mock.patch.object(target, name, value)
            patch.start()
            self.addCleanup(patch.stop)
        patch = mock.patch.object(ws.Path, "home", lambda: home)
        patch.start()
        self.addCleanup(patch.stop)

    def log(self, text):
        (self.shop / "docs" / "decisions" / "a.md").write_text(text, encoding="utf-8")

    def shown(self):
        return [(i["skill"], i["text"], i["state"]) for i in ws.view(cl.repository)["items"]]

    def do(self, act, *found, **kw):
        ids = [i["id"] for i in ws.view(cl.repository)["items"] if i["text"] in found]
        return ws.change({"do": act, "ids": ids, **kw}, cl.repository)

    def test_only_with_skills_linked_to_a_clone(self):
        self.assertIsNone(ws.clone())
        (self.home / "skills" / "saiban-orchestrator").mkdir()
        self.assertIsNone(ws.clone())
        (self.home / "skills" / "saiban-orchestrator").rmdir()
        (self.home / "skills" / "saiban-orchestrator").symlink_to(self.clone / "skills" / "saiban-orchestrator")
        self.assertEqual(self.clone, ws.clone())

    def test_every_layout_seen_in_real_logs(self):
        known = ws.names()
        both = [("igiari-tdd", "plan: one. Two"), ("kurae-bash", "three")]
        for text in ("Improvements:\n- igiari-tdd, plan: one. Two\n- kurae-bash: three",
                     "- Improvements:\n  1. igiari-tdd, plan: one.\n     Two\n  2. kurae-bash: three\n- Next: x",
                     "- Improvements: igiari-tdd plan: one. Two (2) kurae-bash: three\n\nmore text",
                     "- Improvements: (1) `igiari-tdd` plan: one. Two\n(2) kurae-bash: three\n## Next\nkurae-bash: no",
                     "## Improvements\n\n- igiari-tdd: plan: one. Two\n- kurae-bash: three"):
            self.assertEqual(both, [(s, t.rstrip(" (2)")) for s, t in ws.suggestions(text, known)], text)
        for text in ("Improvements: none", "- Improvements: None.", "Improvements:\n\n## Next\n- igiari-tdd: x", "No improvements"):
            self.assertEqual([], ws.suggestions(text, known), text)
        self.assertEqual([("other", "ask less often")], ws.suggestions("Improvements:\n- ask less often", known))

    def test_note_pick_hide_and_back(self):
        self.log("Improvements:\n- igiari-tdd: one\n- kurae-bash: two\n")
        self.assertEqual(200, ws.change({"do": "note", "skill": "igiari-tdd", "text": " my\n- [x] note "}, cl.repository))
        self.assertIn(("igiari-tdd", "my - [x] note", " "), self.shown())
        self.assertEqual(200, self.do("pick", "one", "my - [x] note"))
        self.assertEqual({"one": ">", "two": " ", "my - [x] note": ">"}, {t: s for _, t, s in self.shown()})
        self.assertIn("igiari-tdd (shop): one", ws.NOTES.read_text())
        self.do("pick", "two")  # replaces the last pick
        self.do("done", "one")
        self.assertEqual({"one": "x", "two": ">", "my - [x] note": " "}, {t: s for _, t, s in self.shown()})
        self.do("back", "one")
        self.assertEqual(3, len(self.shown()))
        self.assertIn(("igiari-tdd", "one", " "), self.shown())

    def test_what_you_wrote_by_hand_stays(self):
        ws.NOTES.write_text("# mine\n\nfree text\n- [ ] 2026-01-02 kurae-bash: x\n")
        self.do("done", "x")
        self.assertEqual("# mine\n\nfree text\n- [x] 2026-01-02 kurae-bash: x\n", ws.NOTES.read_text())

    def test_bad_requests_write_nothing(self):
        for asked in ({}, {"do": "note", "skill": "rm", "text": "x"}, {"do": "note", "skill": "other", "text": " "},
                      {"do": "note", "skill": "other", "text": 3}, {"do": "pick", "ids": []}, {"do": "pick", "ids": "x"}):
            self.assertEqual(400, ws.change(asked, cl.repository), asked)
        self.assertEqual(409, ws.change({"do": "pick", "ids": ["zz", 3]}, cl.repository))
        self.assertFalse(ws.NOTES.exists())


if __name__ == "__main__":
    unittest.main()
