from app import gamification
from app.content import LESSONS
from app.runner import check_exercise, run_code

# Reference solutions: prove every exercise is solvable and its tests are right.
SOLUTIONS = {
    "hello-python": 'def greet(name):\n    return f"Привет, {name}!"',
    "data-types": "def to_celsius(f):\n    return round((f - 32) * 5 / 9, 1)",
    "strings": 'def is_palindrome(text):\n    t = text.replace(" ", "").lower()\n    return t == t[::-1]',
    "conditions": 'def grade(s):\n    if s >= 90: return "A"\n    if s >= 75: return "B"\n    if s >= 50: return "C"\n    return "F"',
    "loops": "def fizzbuzz(n):\n    out = []\n    for i in range(1, n + 1):\n"
             "        out.append('FizzBuzz' if i % 15 == 0 else 'Fizz' if i % 3 == 0 else 'Buzz' if i % 5 == 0 else str(i))\n"
             "    return out",
    "lists": "def only_evens(nums):\n    return [n for n in nums if n % 2 == 0]",
    "dictionaries": "def word_count(text):\n    c = {}\n    for w in text.lower().split():\n        c[w] = c.get(w, 0) + 1\n    return c",
    "functions": "def final_price(price, discount=10):\n    discount = min(discount, 100)\n"
                 "    return round(price * (100 - discount) / 100, 2)",
}


def test_every_exercise_has_a_passing_solution():
    assert set(SOLUTIONS) == {l["slug"] for l in LESSONS}
    for lesson in LESSONS:
        result = check_exercise(SOLUTIONS[lesson["slug"]], lesson["exercise"]["tests"])
        assert result.ok, (lesson["slug"], result.stderr)
        assert all(t["passed"] for t in result.tests), (lesson["slug"], result.tests)


def test_starter_code_does_not_pass():
    for lesson in LESSONS:
        result = check_exercise(lesson["exercise"]["starter"], lesson["exercise"]["tests"])
        assert not all(t["passed"] for t in result.tests), lesson["slug"]


def test_quiz_answers_are_valid():
    for lesson in LESSONS:
        assert len(lesson["quiz"]) == 5
        for q in lesson["quiz"]:
            assert 0 <= q["answer"] < len(q["options"])


def test_run_code_output_error_and_timeout():
    assert run_code("print(2 + 3)").stdout == "5\n"
    assert run_code("print(input()[::-1])", "abc").stdout == "cba\n"
    err = run_code("1 / 0")
    assert not err.ok and "ZeroDivisionError" in err.stderr
    slow = run_code("while True: pass", timeout=1)
    assert slow.timed_out


def test_exercise_bool_is_not_int_and_prints_are_captured():
    r = check_exercise("def f():\n    print('hi')\n    return True", [{"call": "f()", "expected": "1"}])
    assert r.tests[0]["passed"] is False
    assert r.stdout == "hi\n"


def test_levels():
    assert gamification.level_info(0)["level"] == 1
    assert gamification.level_info(100)["level"] == 2
    assert gamification.level_info(299)["level"] == 2
    assert gamification.level_info(300)["level"] == 3


def test_post_requires_header(client):
    assert client.post("/api/run", json={"code": "print(1)"}).status_code == 400


def test_register_login_and_me(api):
    r = api.register()
    assert r.status_code == 201
    assert r.get_json()["user"]["level"]["xp"] == gamification.XP_DAILY_LOGIN
    assert api.register().status_code == 409
    api.post("/api/auth/logout")
    assert api.get("/api/auth/me").get_json()["user"] is None
    assert api.post("/api/auth/login", {"username": "student", "password": "wrong"}).status_code == 401
    assert api.post("/api/auth/login", {"username": "student", "password": "secret123"}).status_code == 200
    assert api.get("/api/auth/me").get_json()["user"]["username"] == "student"


def test_lessons_need_login(api):
    assert api.get("/api/lessons").status_code == 401


def test_lesson_does_not_leak_answers(api):
    api.register()
    data = api.get("/api/lessons/hello-python").get_json()["lesson"]
    assert all("answer" not in q for q in data["quiz"])


def test_full_lesson_flow_unlocks_next_and_awards_xp(api):
    api.register()
    lessons = api.get("/api/lessons").get_json()["lessons"]
    assert [l["status"] for l in lessons[:2]] == ["open", "locked"]
    assert api.get("/api/lessons/data-types").status_code == 403

    slug = "hello-python"
    answers = [q["answer"] for q in LESSONS[0]["quiz"]]
    quiz = api.post(f"/api/lessons/{slug}/quiz/submit", {"answers": answers}).get_json()
    assert quiz["score"] == 5 and quiz["xp_gained"] == 50
    assert {b["id"] for b in quiz["new_badges"]} == {"quiz_perfect"}

    # Replaying the same quiz does not give XP again.
    again = api.post(f"/api/lessons/{slug}/quiz/submit", {"answers": answers}).get_json()
    assert again["xp_gained"] == 0

    wrong = api.post(f"/api/lessons/{slug}/exercise", {"code": "def greet(n):\n    return n"}).get_json()
    assert wrong["passed"] is False and wrong["xp_gained"] == 0

    ok = api.post(f"/api/lessons/{slug}/exercise", {"code": SOLUTIONS[slug]}).get_json()
    assert ok["passed"] and ok["lesson_completed"]
    assert ok["xp_gained"] == gamification.XP_EXERCISE + gamification.XP_LESSON_COMPLETE
    assert {"first_code", "first_steps"} <= {b["id"] for b in ok["new_badges"]}
    assert ok["level_up"]  # 5 + 50 + 75 = 130 XP → level 2

    lessons = api.get("/api/lessons").get_json()["lessons"]
    assert lessons[0]["status"] == "completed" and lessons[0]["stars"] == 3
    assert lessons[1]["status"] == "open"


def test_quiz_check_gives_feedback(api):
    api.register()
    r = api.post("/api/lessons/hello-python/quiz/check", {"question": 0, "choice": 1}).get_json()
    assert r["correct"] and r["explanation"]


def test_playground_counts_runs_and_explorer_badge(api):
    api.register()
    for _ in range(9):
        api.post("/api/run", {"code": "print(1)"})
    last = api.post("/api/run", {"code": "print(1)"}).get_json()
    assert [b["id"] for b in last["new_badges"]] == ["explorer"]


def test_leaderboard_and_profile(api):
    api.register("alice")
    profile = api.get("/api/profile").get_json()
    assert len(profile["badges"]) == len(gamification.BADGES)
    leaders = api.get("/api/leaderboard").get_json()["leaders"]
    assert leaders[0]["username"] == "alice" and leaders[0]["is_me"]


def test_streak():
    from datetime import date
    from app import create_app
    from app.db import get_db
    import tempfile, os
    with tempfile.TemporaryDirectory() as d:
        app = create_app({"TESTING": True, "DATABASE": os.path.join(d, "s.sqlite")})
        with app.app_context():
            db = get_db()
            db.execute("INSERT INTO users (username, password_hash) VALUES ('u', 'x')")
            db.commit()
            for day in (1, 2, 3):
                gamification.touch_streak(1, date(2026, 1, day))
            assert db.execute("SELECT streak FROM users").fetchone()[0] == 3
            assert "streak_3" in gamification.earned_badges(1)
            gamification.touch_streak(1, date(2026, 1, 10))
            assert db.execute("SELECT streak FROM users").fetchone()[0] == 1


def test_child_uses_utf8_on_every_os():
    r = run_code('import sys\nprint(sys.flags.utf8_mode, sys.stdout.encoding)\nprint(input() + " 🐍")', "Аня")
    assert r.ok, r.stderr
    assert r.stdout == "1 utf-8\nАня 🐍\n"


def test_utf8_prelude_works_even_when_console_is_not_utf8():
    """Simulate Windows (cp1251) with an ASCII console and UTF-8 mode turned off."""
    import subprocess, sys
    from app.runner import _UTF8_PRELUDE
    learner = 'print(input() + " \\U0001f40d")'  # ASCII source, emoji only at run time
    cmd = [sys.executable, "-I", "-X", "utf8=0", "-c", _UTF8_PRELUDE + learner]
    env = {"LC_ALL": "C", "PATH": "/usr/bin:/bin"}
    without = subprocess.run([*cmd[:-1], learner], input="Аня".encode(),
                             capture_output=True, env=env)
    assert without.returncode != 0  # the bug: the console cannot encode it
    fixed = subprocess.run(cmd, input="Аня".encode(), capture_output=True, env=env)
    assert fixed.returncode == 0, fixed.stderr
    assert fixed.stdout.decode("utf-8") == "Аня 🐍\n"


def test_playground_traceback_shows_only_learner_code():
    r = run_code("x = 1\n1 / 0")
    assert 'File "<your code>", line 2' in r.stderr
    assert "exec(" not in r.stderr and "<string>" not in r.stderr


def test_runner_finds_python_when_running_under_uwsgi(monkeypatch):
    import sys
    from app import runner
    monkeypatch.delenv("PYTHON_RUNNER", raising=False)
    monkeypatch.setattr(sys, "executable", "/usr/local/bin/uwsgi")
    exe = runner.python_executable()
    assert "uwsgi" not in exe and "python" in exe.lower()
    assert run_code("print('ok')").stdout == "ok\n"
    monkeypatch.setenv("PYTHON_RUNNER", "/custom/python")
    assert runner.python_executable() == "/custom/python"
