import sqlite3

from app import create_app
from app.content import LESSONS
from app.sanitize import sanitize_html


def make_teacher(app, api, username="teacher"):
    api.register(username)
    result = app.test_cli_runner().invoke(args=["make-teacher", username])
    assert "is now a teacher" in result.output
    return username


def new_lesson(slug="try-except", **over):
    lesson = {
        "slug": slug, "title": "Исключения", "icon": "🛡️", "summary": "try / except",
        "published": False,
        "theory": [{"type": "text", "html": "<p>Текст <b>урока</b></p>"},
                   {"type": "code", "code": "print(1)"}],
        "quiz": [{"question": "2 + 2?", "options": ["3", "4"], "answer": 1, "explanation": "Просто."}],
        "exercise": {"title": "Удвоить", "description": "Верните x * 2", "starter": "def double(x):\n    pass",
                     "hint": "", "solution": "def double(x):\n    return x * 2",
                     "tests": [{"call": "double(2)", "expected": "4"}]},
    }
    lesson.update(over)
    return lesson


# --- security and roles ------------------------------------------------------

def test_sanitizer_keeps_formatting_and_removes_scripts():
    html = sanitize_html('<p onclick="x()">Hi <b>there</b><script>alert(1)</script>'
                         '<img src=x onerror=alert(1)><a href="javascript:x">link</a></p>')
    assert html == "<p>Hi <b>there</b>link</p>"
    assert sanitize_html("<ul><li>a<li>b</ul>") == "<ul><li>a<li>b</li></li></ul>"
    assert sanitize_html("1 < 2 & 3") == "1 &lt; 2 &amp; 3"


def test_students_cannot_use_teacher_api(api):
    api.register("student")
    assert api.get("/api/teacher/groups").status_code == 403
    assert api.post("/api/teacher/groups", {"name": "x"}).status_code == 403


def test_make_teacher_unknown_user(app):
    result = app.test_cli_runner().invoke(args=["make-teacher", "nobody"])
    assert result.exit_code != 0 and "not found" in result.output


def test_put_and_delete_also_need_csrf_header(app, api, client):
    make_teacher(app, api)
    assert client.delete("/api/teacher/lessons/hello-python").status_code == 400


def test_old_database_is_migrated(tmp_path):
    path = tmp_path / "old.sqlite"
    con = sqlite3.connect(path)
    con.executescript("""CREATE TABLE users (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL, avatar TEXT NOT NULL DEFAULT '🐍', xp INTEGER NOT NULL DEFAULT 0,
        streak INTEGER NOT NULL DEFAULT 0, last_active TEXT, runs INTEGER NOT NULL DEFAULT 0,
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP);
        INSERT INTO users (username, password_hash) VALUES ('old', 'x');""")
    con.commit()
    con.close()
    app = create_app({"TESTING": True, "DATABASE": str(path)})
    with app.app_context():
        from app.db import get_db
        row = get_db().execute("SELECT role, group_id FROM users WHERE username = 'old'").fetchone()
        assert row["role"] == "student" and row["group_id"] is None
        assert get_db().execute("SELECT COUNT(*) FROM lessons").fetchone()[0] == len(LESSONS)


# --- groups ------------------------------------------------------------------

def test_groups_join_and_progress_table(app, api):
    make_teacher(app, api)
    group = api.post("/api/teacher/groups", {"name": "ИС-41"}).get_json()["group"]
    assert len(group["code"]) == 6
    api.post("/api/auth/logout")

    assert api.post("/api/auth/register", {"username": "bad", "password": "secret123",
                                           "group_code": "NOPE00"}).status_code == 400
    r = api.post("/api/auth/register", {"username": "ann", "password": "secret123",
                                        "group_code": group["code"].lower()})
    assert r.get_json()["user"]["group"]["name"] == "ИС-41"
    api.post("/api/auth/logout")
    api.register("bob")
    assert api.post("/api/group/join", {"code": "WRONG1"}).status_code == 404
    assert api.post("/api/group/join", {"code": group["code"]}).get_json()["user"]["group"]["id"] == group["id"]

    api.post("/api/auth/logout")
    api.post("/api/auth/login", {"username": "teacher", "password": "secret123"})
    groups = api.get("/api/teacher/groups").get_json()["groups"]
    assert groups[0]["students"] == 2
    detail = api.get(f"/api/teacher/groups/{group['id']}").get_json()
    assert {s["username"] for s in detail["students"]} == {"ann", "bob"}
    assert len(detail["students"][0]["lessons"]) == len(LESSONS)
    assert len(detail["lessons"]) == len(LESSONS)


def test_teacher_sees_only_own_groups(app, api):
    make_teacher(app, api, "teacher1")
    gid = api.post("/api/teacher/groups", {"name": "A"}).get_json()["group"]["id"]
    api.post("/api/auth/logout")
    make_teacher(app, api, "teacher2")
    assert api.get(f"/api/teacher/groups/{gid}").status_code == 404
    assert api.get(f"/api/teacher/stats?group_id={gid}").status_code == 404
    assert api.get("/api/teacher/groups").get_json()["groups"] == []


# --- statistics ----------------------------------------------------------------

def test_stats_show_hard_questions_and_stuck_exercises(app, api):
    make_teacher(app, api)
    group = api.post("/api/teacher/groups", {"name": "G"}).get_json()["group"]
    api.post("/api/auth/logout")

    for name in ("stud1", "stud2"):
        api.post("/api/auth/register", {"username": name, "password": "secret123", "group_code": group["code"]})
        answers = [q["answer"] for q in LESSONS[0]["quiz"]]
        answers[1] = 0  # both students get question 2 wrong with the same choice
        api.post("/api/lessons/hello-python/quiz/submit", {"answers": answers})
        api.post("/api/lessons/hello-python/exercise", {"code": "def greet(n):\n    return n"})
        api.post("/api/auth/logout")
    # a student outside the group must not affect the statistics
    api.register("outsider")
    api.post("/api/lessons/hello-python/quiz/submit", {"answers": [-1] * 5})
    api.post("/api/auth/logout")

    api.post("/api/auth/login", {"username": "teacher", "password": "secret123"})
    stats = api.get(f"/api/teacher/stats?group_id={group['id']}").get_json()
    assert stats["summary"]["students"] == 2
    assert stats["summary"]["answers"] == 10
    hardest = stats["questions"][0]
    assert hardest["question"] == LESSONS[0]["quiz"][1]["question"]
    assert hardest["wrong_rate"] == 1.0 and hardest["common_wrong"] == LESSONS[0]["quiz"][1]["options"][0]
    first = stats["exercises"][0]
    assert (first["tried"], first["solved"], first["stuck"], first["attempts"]) == (2, 0, 2, 2)


# --- lesson editor -------------------------------------------------------------

def test_lesson_crud_drafts_and_order(app, api):
    make_teacher(app, api)
    r = api.post("/api/teacher/lessons", new_lesson(theory=[{"type": "text", "html": "<p>x<script>bad()</script></p>"}]))
    assert r.status_code == 201
    saved = r.get_json()["lesson"]
    assert saved["theory"][0]["html"] == "<p>x</p>"
    assert saved["position"] == len(LESSONS) + 1

    # teacher can preview the draft, students do not see it
    assert api.get("/api/lessons/try-except").status_code == 200
    api.post("/api/auth/logout")
    api.register("student")
    assert "try-except" not in [l["slug"] for l in api.get("/api/lessons").get_json()["lessons"]]
    assert api.get("/api/lessons/try-except").status_code == 404
    api.post("/api/auth/logout")

    api.post("/api/auth/login", {"username": "teacher", "password": "secret123"})
    edit = saved | {"published": True, "title": "Ошибки и исключения"}
    assert api.client.put("/api/teacher/lessons/try-except", json=edit,
                          headers={"X-Requested-With": "PythonBasics"}).status_code == 200

    slugs = [l["slug"] for l in api.get("/api/teacher/lessons").get_json()["lessons"]]
    new_order = ["try-except"] + [s for s in slugs if s != "try-except"]
    assert api.post("/api/teacher/lessons/reorder", {"slugs": new_order}).status_code == 200
    assert api.post("/api/teacher/lessons/reorder", {"slugs": new_order[:-1]}).status_code == 400

    api.post("/api/auth/logout")
    api.post("/api/auth/login", {"username": "student", "password": "secret123"})
    lessons = api.get("/api/lessons").get_json()["lessons"]
    assert lessons[0]["slug"] == "try-except" and lessons[0]["title"] == "Ошибки и исключения"
    assert lessons[0]["status"] == "open" and lessons[1]["status"] == "locked"
    data = api.get("/api/lessons/try-except").get_json()["lesson"]
    assert "solution" not in data["exercise"] and "answer" not in data["quiz"][0]
    api.post("/api/auth/logout")

    api.post("/api/auth/login", {"username": "teacher", "password": "secret123"})
    assert api.client.delete("/api/teacher/lessons/try-except",
                             headers={"X-Requested-With": "PythonBasics"}).status_code == 200
    assert api.get("/api/teacher/lessons/try-except").status_code == 404


def test_editing_keeps_question_statistics(app, api):
    make_teacher(app, api)
    lesson = api.get("/api/teacher/lessons/hello-python").get_json()["lesson"]
    api.post("/api/auth/logout")
    api.register("stud")
    api.post("/api/lessons/hello-python/quiz/submit", {"answers": [0] * 5})
    api.post("/api/auth/logout")
    api.post("/api/auth/login", {"username": "teacher", "password": "secret123"})

    lesson["quiz"][0]["question"] = "Изменённый вопрос"
    lesson["quiz"] = lesson["quiz"][:4]  # last question removed
    r = api.client.put("/api/teacher/lessons/hello-python", json=lesson,
                       headers={"X-Requested-With": "PythonBasics"})
    assert r.status_code == 200
    after = r.get_json()["lesson"]["quiz"]
    assert len(after) == 4 and after[0]["id"] == lesson["quiz"][0]["id"]
    with app.app_context():
        from app.db import get_db
        assert get_db().execute("SELECT COUNT(*) FROM quiz_answers").fetchone()[0] == 4


def test_lesson_validation_messages(app, api):
    make_teacher(app, api)
    bad_expected = new_lesson()
    bad_expected["exercise"]["tests"] = [{"call": "double(2)", "expected": "четыре"}]
    r = api.post("/api/teacher/lessons", bad_expected)
    assert r.status_code == 400 and "значением Python" in r.get_json()["error"]

    wrong_solution = new_lesson()
    wrong_solution["exercise"]["solution"] = "def double(x):\n    return x + 1"
    r = api.post("/api/teacher/lessons", wrong_solution)
    assert r.status_code == 400 and "Эталонное решение не проходит" in r.get_json()["error"]

    assert api.post("/api/teacher/lessons", new_lesson(slug="Bad Slug")).status_code == 400
    assert api.post("/api/teacher/lessons", new_lesson(slug="hello-python")).status_code == 400
    no_answer = new_lesson()
    no_answer["quiz"][0]["answer"] = 5
    assert api.post("/api/teacher/lessons", no_answer).status_code == 400

    check = api.post("/api/teacher/check-solution", {"solution": "def double(x):\n    return x * 2",
                                                     "tests": [{"call": "double(3)", "expected": "6"}]})
    assert check.get_json()["passed"] is True


def test_teachers_are_not_in_leaderboard(app, api):
    make_teacher(app, api)
    assert api.get("/api/leaderboard").get_json()["leaders"] == []
