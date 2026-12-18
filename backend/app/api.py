"""Lessons, quizzes, coding exercises, code playground, profile, groups and leaderboard."""
from flask import Blueprint, abort, current_app, g, jsonify, request

from . import gamification as game
from . import lessons_repo
from .auth import login_required
from .db import get_db
from .runner import check_exercise, run_code

bp = Blueprint("api", __name__, url_prefix="/api")


def _json():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        abort(400, description="Ожидается JSON.")
    return data


def _get_code(data):
    code = data.get("code")
    if not isinstance(code, str) or not code.strip():
        abort(400, description="Напишите код перед запуском.")
    if len(code) > current_app.config["MAX_CODE_LENGTH"]:
        abort(400, description="Код слишком длинный.")
    return code


def _open_lesson(slug):
    """The lesson if the current user may open it (teachers also see drafts)."""
    lesson = lessons_repo.get_lesson(slug, published_only=g.user["role"] != "teacher")
    if lesson is None:
        abort(404, description="Урок не найден.")
    if not game.is_unlocked(g.user, slug):
        abort(403, description="Этот урок пока закрыт — сначала пройдите предыдущий.")
    return lesson


# --- course ----------------------------------------------------------------

@bp.get("/lessons")
@login_required
def lessons():
    states = game.lesson_states(g.user["id"])
    return jsonify(lessons=[
        {"number": i + 1, **s}
        for i, s in enumerate(states)
    ])


@bp.get("/lessons/<slug>")
@login_required
def lesson(slug):
    lesson = _open_lesson(slug)
    row = game.get_progress(g.user["id"]).get(slug)
    order = [l["slug"] for l in lessons_repo.list_lessons()]
    index = order.index(slug) if slug in order else -1
    exercise = lesson["exercise"]
    return jsonify(lesson={
        "slug": lesson["slug"],
        "number": index + 1 if index >= 0 else None,
        "title": lesson["title"],
        "icon": lesson["icon"],
        "summary": lesson["summary"],
        "published": lesson["published"],
        "theory": lesson["theory"],
        # Answers and the reference solution never go to the browser.
        "quiz": [{"question": q["question"], "options": q["options"], "code": q["code"]}
                 for q in lesson["quiz"]],
        "exercise": {
            "title": exercise["title"],
            "description": exercise["description"],
            "starter": exercise["starter"],
            "hint": exercise["hint"],
            "examples": exercise["tests"][:2],
            "tests_count": len(exercise["tests"]),
        },
        "progress": {
            "quiz_best": row["quiz_best"] if row else 0,
            "quiz_total": row["quiz_total"] if row else len(lesson["quiz"]),
            "exercise_passed": bool(row and row["exercise_passed"]),
            "saved_code": row["exercise_code"] if row else None,
            "stars": game.lesson_stars(row),
        },
        "next_slug": order[index + 1] if 0 <= index < len(order) - 1 else None,
    })


@bp.post("/lessons/<slug>/quiz/check")
@login_required
def quiz_check(slug):
    """Instant feedback for one answer while the quiz game is running."""
    lesson = _open_lesson(slug)
    data = _json()
    try:
        q = lesson["quiz"][int(data.get("question"))]
        choice = int(data.get("choice"))
    except (TypeError, ValueError, IndexError):
        abort(400, description="Неверный вопрос или ответ.")
    return jsonify(correct=choice == q["answer"], answer=q["answer"], explanation=q["explanation"])


@bp.post("/lessons/<slug>/quiz/submit")
@login_required
def quiz_submit(slug):
    lesson = _open_lesson(slug)
    answers = _json().get("answers")
    quiz = lesson["quiz"]
    if not isinstance(answers, list) or len(answers) != len(quiz) \
            or not all(isinstance(a, int) for a in answers):
        abort(400, description="Нужно ответить на все вопросы.")
    score = sum(1 for q, a in zip(quiz, answers) if a == q["answer"])
    total = len(quiz)

    uid = g.user["id"]
    before = game.user_summary(uid)
    row = game.get_progress(uid).get(slug)
    previous_best = row["quiz_best"] if row else 0
    # XP only for improving your best result, so replaying cannot farm points.
    xp = max(0, score - previous_best) * game.XP_PER_CORRECT_ANSWER

    db = get_db()
    # Every answer is kept for the teacher's statistics.
    db.executemany(
        "INSERT INTO quiz_answers (user_id, question_id, choice, correct) VALUES (?, ?, ?, ?)",
        [(uid, q["id"], a, 1 if a == q["answer"] else 0) for q, a in zip(quiz, answers)],
    )
    db.execute("INSERT OR IGNORE INTO progress (user_id, lesson_slug) VALUES (?, ?)", (uid, slug))
    db.execute(
        """UPDATE progress SET quiz_best = MAX(quiz_best, ?), quiz_total = ?,
           updated_at = CURRENT_TIMESTAMP WHERE user_id = ? AND lesson_slug = ?""",
        (score, total, uid, slug),
    )
    db.commit()

    result = game.reward(uid, xp, before["level"]["level"], before["completed_lessons"])
    result.update(score=score, total=total, passed=score >= game.QUIZ_PASS_RATIO * total,
                  best=max(score, previous_best))
    return jsonify(result)


@bp.post("/lessons/<slug>/exercise")
@login_required
def exercise(slug):
    lesson = _open_lesson(slug)
    code = _get_code(_json())
    cfg = current_app.config
    tests = lesson["exercise"]["tests"]
    run = check_exercise(code, tests, timeout=cfg["RUN_TIMEOUT"], memory_mb=cfg["RUN_MEMORY_MB"])
    passed = run.ok and all(t["passed"] for t in run.tests)

    uid = g.user["id"]
    before = game.user_summary(uid)
    row = game.get_progress(uid).get(slug)
    first_time = passed and not (row and row["exercise_passed"])

    db = get_db()
    db.execute(
        """INSERT INTO exercise_attempts (user_id, lesson_id, passed, passed_tests, total_tests)
           VALUES (?, ?, ?, ?, ?)""",
        (uid, lesson["id"], 1 if passed else 0, sum(1 for t in run.tests if t["passed"]), len(tests)),
    )
    db.execute("INSERT OR IGNORE INTO progress (user_id, lesson_slug) VALUES (?, ?)", (uid, slug))
    db.execute(
        """UPDATE progress SET exercise_passed = MAX(exercise_passed, ?), exercise_code = ?,
           updated_at = CURRENT_TIMESTAMP WHERE user_id = ? AND lesson_slug = ?""",
        (1 if passed else 0, code, uid, slug),
    )
    db.commit()

    result = game.reward(uid, game.XP_EXERCISE if first_time else 0,
                         before["level"]["level"], before["completed_lessons"])
    result.update(run.to_dict(), passed=passed)
    return jsonify(result)


# --- playground ------------------------------------------------------------

@bp.post("/run")
def run():
    data = _json()
    code = _get_code(data)
    stdin = data.get("stdin") or ""
    if not isinstance(stdin, str):
        abort(400, description="Ввод должен быть строкой.")
    cfg = current_app.config
    result = run_code(code, stdin, timeout=cfg["RUN_TIMEOUT"], memory_mb=cfg["RUN_MEMORY_MB"])
    payload = result.to_dict()
    if g.user is not None:
        db = get_db()
        db.execute("UPDATE users SET runs = runs + 1 WHERE id = ?", (g.user["id"],))
        db.commit()
        payload["new_badges"] = game.check_badges(g.user["id"])
    return jsonify(payload)


# --- groups (student side) ---------------------------------------------------

@bp.post("/group/join")
@login_required
def join_group():
    code = str(_json().get("code", "")).strip().upper()
    db = get_db()
    group = db.execute("SELECT id, name FROM study_groups WHERE code = ?", (code,)).fetchone()
    if group is None:
        abort(404, description="Группа с таким кодом не найдена. Проверьте код у преподавателя.")
    db.execute("UPDATE users SET group_id = ? WHERE id = ?", (group["id"], g.user["id"]))
    db.commit()
    return jsonify(user=game.user_summary(g.user["id"]))


# --- profile and leaderboard -------------------------------------------------

@bp.get("/profile")
@login_required
def profile():
    uid = g.user["id"]
    earned = game.earned_badges(uid)
    return jsonify(
        user=game.user_summary(uid),
        badges=[{"id": bid, **b, "earned": bid in earned, "earned_at": earned.get(bid)}
                for bid, b in game.BADGES.items()],
        lessons=game.lesson_states(uid),
    )


@bp.get("/leaderboard")
def leaderboard():
    rows = get_db().execute(
        """SELECT id, username, avatar, xp, streak FROM users
           WHERE role = 'student' ORDER BY xp DESC, id ASC LIMIT 20"""
    ).fetchall()
    return jsonify(leaders=[
        {"rank": i + 1, "username": r["username"], "avatar": r["avatar"], "xp": r["xp"],
         "streak": r["streak"], "level": game.level_info(r["xp"])["level"],
         "is_me": g.user is not None and r["id"] == g.user["id"]}
        for i, r in enumerate(rows)
    ])
