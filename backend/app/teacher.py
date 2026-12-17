"""Teacher panel API: groups and students, statistics, and the lesson editor."""
import ast
import json
import re
import secrets

from flask import Blueprint, abort, current_app, g, jsonify, request

from . import gamification as game
from . import lessons_repo
from .auth import teacher_required
from .db import get_db
from .runner import check_exercise
from .sanitize import sanitize_html

bp = Blueprint("teacher", __name__, url_prefix="/api/teacher")

SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # no 0/O, 1/I to avoid typos


def _json():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        abort(400, description="Ожидается JSON.")
    return data


def _own_group(group_id):
    group = get_db().execute(
        "SELECT * FROM study_groups WHERE id = ? AND teacher_id = ?", (group_id, g.user["id"])
    ).fetchone()
    if group is None:
        abort(404, description="Группа не найдена.")
    return group


def _students_sql(group_id):
    """SQL (and args) selecting ids of the students this teacher may see."""
    sql = """SELECT u.id FROM users u JOIN study_groups sg ON sg.id = u.group_id
             WHERE sg.teacher_id = ? AND u.role = 'student'"""
    args = [g.user["id"]]
    if group_id is not None:
        sql += " AND sg.id = ?"
        args.append(group_id)
    return sql, args


# --- groups ----------------------------------------------------------------

@bp.get("/groups")
@teacher_required
def groups():
    rows = get_db().execute(
        """SELECT sg.id, sg.name, sg.code, sg.created_at,
                  (SELECT COUNT(*) FROM users u WHERE u.group_id = sg.id AND u.role = 'student') AS students
           FROM study_groups sg WHERE sg.teacher_id = ? ORDER BY sg.created_at DESC, sg.id DESC""",
        (g.user["id"],),
    ).fetchall()
    return jsonify(groups=[dict(r) for r in rows])


@bp.post("/groups")
@teacher_required
def create_group():
    name = str(_json().get("name", "")).strip()
    if not 1 <= len(name) <= 60:
        abort(400, description="Введите название группы (до 60 символов).")
    db = get_db()
    while True:
        code = "".join(secrets.choice(CODE_ALPHABET) for _ in range(6))
        if db.execute("SELECT 1 FROM study_groups WHERE code = ?", (code,)).fetchone() is None:
            break
    cur = db.execute("INSERT INTO study_groups (name, code, teacher_id) VALUES (?, ?, ?)",
                     (name, code, g.user["id"]))
    db.commit()
    return jsonify(group={"id": cur.lastrowid, "name": name, "code": code, "students": 0}), 201


@bp.delete("/groups/<int:group_id>")
@teacher_required
def delete_group(group_id):
    _own_group(group_id)
    db = get_db()
    db.execute("UPDATE users SET group_id = NULL WHERE group_id = ?", (group_id,))
    db.execute("DELETE FROM study_groups WHERE id = ?", (group_id,))
    db.commit()
    return jsonify(ok=True)


@bp.get("/groups/<int:group_id>")
@teacher_required
def group_detail(group_id):
    group = _own_group(group_id)
    ids = [r["id"] for r in get_db().execute(
        "SELECT id FROM users WHERE group_id = ? AND role = 'student' ORDER BY xp DESC, username",
        (group_id,),
    )]
    students = []
    for uid in ids:
        summary = game.user_summary(uid)
        summary["lessons"] = [{"slug": s["slug"], "status": s["status"], "stars": s["stars"]}
                              for s in game.lesson_states(uid)]
        students.append(summary)
    return jsonify(
        group=dict(group),
        lessons=[{"slug": l["slug"], "title": l["title"], "icon": l["icon"]}
                 for l in lessons_repo.list_lessons()],
        students=students,
    )


# --- statistics --------------------------------------------------------------

@bp.get("/stats")
@teacher_required
def stats():
    group_id = request.args.get("group_id", type=int)
    if group_id is not None:
        _own_group(group_id)
    students_sql, args = _students_sql(group_id)
    db = get_db()

    question_rows = db.execute(
        f"""SELECT q.id, q.question, q.options_json, q.answer, l.title AS lesson, l.icon,
                   COUNT(a.id) AS attempts,
                   COALESCE(SUM(CASE WHEN a.correct = 0 THEN 1 ELSE 0 END), 0) AS wrong
            FROM quiz_questions q
            JOIN lessons l ON l.id = q.lesson_id
            JOIN quiz_answers a ON a.question_id = q.id AND a.user_id IN ({students_sql})
            GROUP BY q.id""",
        args,
    ).fetchall()
    wrong_choices = {}
    for r in db.execute(
        f"""SELECT question_id, choice, COUNT(*) AS n FROM quiz_answers
            WHERE correct = 0 AND user_id IN ({students_sql})
            GROUP BY question_id, choice""",
        args,
    ):
        best = wrong_choices.get(r["question_id"])
        if best is None or r["n"] > best[1]:
            wrong_choices[r["question_id"]] = (r["choice"], r["n"])

    questions = []
    for r in question_rows:
        options = json.loads(r["options_json"])
        common = wrong_choices.get(r["id"])
        common_text = None
        if common:
            choice = common[0]
            common_text = "нет ответа (время вышло)" if not 0 <= choice < len(options) else options[choice]
        questions.append({
            "id": r["id"], "lesson": r["lesson"], "icon": r["icon"], "question": r["question"],
            "correct_answer": options[r["answer"]] if 0 <= r["answer"] < len(options) else None,
            "attempts": r["attempts"], "wrong": r["wrong"],
            "wrong_rate": round(r["wrong"] / r["attempts"], 3) if r["attempts"] else 0,
            "common_wrong": common_text,
        })
    questions.sort(key=lambda q: (-q["wrong_rate"], -q["attempts"]))

    exercise_rows = db.execute(
        f"""SELECT l.slug, l.title, l.icon,
                   COUNT(e.id) AS attempts,
                   COUNT(DISTINCT e.user_id) AS tried,
                   COUNT(DISTINCT CASE WHEN e.passed = 1 THEN e.user_id END) AS solved
            FROM lessons l
            LEFT JOIN exercise_attempts e ON e.lesson_id = l.id AND e.user_id IN ({students_sql})
            GROUP BY l.id ORDER BY l.position""",
        args,
    ).fetchall()
    exercises = [{
        "slug": r["slug"], "title": r["title"], "icon": r["icon"],
        "attempts": r["attempts"], "tried": r["tried"], "solved": r["solved"],
        "stuck": r["tried"] - r["solved"],
        "attempts_per_student": round(r["attempts"] / r["tried"], 1) if r["tried"] else 0,
        "success_rate": round(r["solved"] / r["tried"], 3) if r["tried"] else 0,
    } for r in exercise_rows]

    total_answers = sum(q["attempts"] for q in questions)
    total_wrong = sum(q["wrong"] for q in questions)
    student_ids = [r["id"] for r in db.execute(students_sql, args)]
    completed = [game.user_summary(uid)["completed_lessons"] for uid in student_ids]
    return jsonify(
        summary={
            "students": len(student_ids),
            "avg_completed": round(sum(completed) / len(completed), 1) if completed else 0,
            "answers": total_answers,
            "correct_rate": round(1 - total_wrong / total_answers, 3) if total_answers else 0,
            "exercise_attempts": sum(e["attempts"] for e in exercises),
        },
        questions=questions,
        exercises=exercises,
    )


# --- lesson editor -----------------------------------------------------------

@bp.get("/lessons")
@teacher_required
def lessons():
    return jsonify(lessons=lessons_repo.list_lessons(published_only=False))


@bp.get("/lessons/<slug>")
@teacher_required
def lesson(slug):
    lesson = lessons_repo.get_lesson(slug, published_only=False)
    if lesson is None:
        abort(404, description="Урок не найден.")
    return jsonify(lesson=lesson)


@bp.post("/lessons")
@teacher_required
def create_lesson():
    data = validate_lesson(_json(), creating=True)
    _check_solution_or_abort(data["exercise"])
    slug = lessons_repo.save_lesson(data)
    return jsonify(lesson=lessons_repo.get_lesson(slug, published_only=False)), 201


@bp.put("/lessons/<slug>")
@teacher_required
def update_lesson(slug):
    if not lessons_repo.slug_exists(slug):
        abort(404, description="Урок не найден.")
    data = validate_lesson(_json(), creating=False)
    _check_solution_or_abort(data["exercise"])
    lessons_repo.save_lesson(data, slug=slug)
    return jsonify(lesson=lessons_repo.get_lesson(slug, published_only=False))


@bp.delete("/lessons/<slug>")
@teacher_required
def delete_lesson(slug):
    if not lessons_repo.slug_exists(slug):
        abort(404, description="Урок не найден.")
    lessons_repo.delete_lesson(slug)
    return jsonify(ok=True)


@bp.post("/lessons/reorder")
@teacher_required
def reorder_lessons():
    slugs = _json().get("slugs")
    current = {l["slug"] for l in lessons_repo.list_lessons(published_only=False)}
    if not isinstance(slugs, list) or set(slugs) != current or len(slugs) != len(current):
        abort(400, description="Список уроков для сортировки неполный.")
    lessons_repo.reorder(slugs)
    return jsonify(lessons=lessons_repo.list_lessons(published_only=False))


@bp.post("/check-solution")
@teacher_required
def check_solution():
    """Run the reference solution against the tests while the teacher edits a lesson."""
    data = _json()
    tests = _validate_tests(data.get("tests"))
    solution = data.get("solution")
    if not isinstance(solution, str) or not solution.strip():
        abort(400, description="Напишите эталонное решение.")
    cfg = current_app.config
    run = check_exercise(solution, tests, timeout=cfg["RUN_TIMEOUT"], memory_mb=cfg["RUN_MEMORY_MB"])
    return jsonify({**run.to_dict(), "passed": run.ok and all(t["passed"] for t in run.tests)})


def _check_solution_or_abort(exercise):
    """A saved reference solution must pass the lesson's tests."""
    solution = exercise.get("solution", "")
    if not solution.strip():
        return
    cfg = current_app.config
    run = check_exercise(solution, exercise["tests"], timeout=cfg["RUN_TIMEOUT"], memory_mb=cfg["RUN_MEMORY_MB"])
    failed = [t["call"] for t in run.tests if not t["passed"]]
    if not run.ok or failed:
        detail = run.stderr.splitlines()[-1] if run.stderr else "не прошли тесты: " + ", ".join(failed)
        abort(400, description=f"Эталонное решение не проходит тесты ({detail}). Исправьте решение или тесты.")


# --- validation ----------------------------------------------------------------

def _text(value, field, max_len, required=True):
    if value is None:
        value = ""
    if not isinstance(value, str):
        abort(400, description=f"{field}: ожидается текст.")
    value = value.strip()
    if required and not value:
        abort(400, description=f"{field}: поле не заполнено.")
    if len(value) > max_len:
        abort(400, description=f"{field}: слишком длинно (максимум {max_len} символов).")
    return value


def _code(value, field, required=False):
    if value is None:
        value = ""
    if not isinstance(value, str):
        abort(400, description=f"{field}: ожидается код.")
    if required and not value.strip():
        abort(400, description=f"{field}: поле не заполнено.")
    if len(value) > 5000:
        abort(400, description=f"{field}: код слишком длинный.")
    return value.rstrip() + "\n" if value.strip() else ""


def _validate_tests(tests):
    if not isinstance(tests, list) or not 1 <= len(tests) <= 20:
        abort(400, description="Задача: нужно от 1 до 20 тестов.")
    cleaned = []
    for i, t in enumerate(tests, start=1):
        if not isinstance(t, dict):
            abort(400, description=f"Тест {i}: неверный формат.")
        call = _text(t.get("call"), f"Тест {i}, вызов", 300)
        expected = _text(t.get("expected"), f"Тест {i}, ожидаемый результат", 1000)
        try:
            ast.parse(call, mode="eval")
        except SyntaxError:
            abort(400, description=f"Тест {i}: вызов «{call}» — не выражение Python.")
        try:
            ast.literal_eval(expected)
        except (ValueError, SyntaxError):
            abort(400, description=f"Тест {i}: ожидаемый результат «{expected}» должен быть значением Python, "
                                   "например 42, 'текст', [1, 2] или True. Строки пишутся в кавычках.")
        cleaned.append({"call": call, "expected": expected})
    return cleaned


def validate_lesson(data, creating):
    lesson = {
        "title": _text(data.get("title"), "Название урока", 100),
        "icon": _text(data.get("icon"), "Значок", 8, required=False) or "📘",
        "summary": _text(data.get("summary"), "Краткое описание", 300, required=False),
        "published": bool(data.get("published")),
    }
    if creating:
        slug = _text(data.get("slug"), "Адрес урока (slug)", 50)
        if not SLUG_RE.match(slug):
            abort(400, description="Адрес урока: только маленькие латинские буквы, цифры и дефис, например «try-except».")
        if lessons_repo.slug_exists(slug):
            abort(400, description="Урок с таким адресом уже есть.")
        lesson["slug"] = slug

    theory = data.get("theory")
    if not isinstance(theory, list) or not 1 <= len(theory) <= 50:
        abort(400, description="Теория: нужен хотя бы один блок.")
    lesson["theory"] = []
    for i, block in enumerate(theory, start=1):
        kind = block.get("type") if isinstance(block, dict) else None
        if kind == "code":
            lesson["theory"].append({"type": "code", "code": _code(block.get("code"), f"Теория, блок {i}", True)})
        elif kind in ("text", "tip"):
            html = sanitize_html(_text(block.get("html"), f"Теория, блок {i}", 5000))
            lesson["theory"].append({"type": kind, "html": html})
        else:
            abort(400, description=f"Теория, блок {i}: неизвестный тип блока.")

    quiz = data.get("quiz")
    if not isinstance(quiz, list) or not 1 <= len(quiz) <= 20:
        abort(400, description="Квиз: нужно от 1 до 20 вопросов.")
    lesson["quiz"] = []
    for i, q in enumerate(quiz, start=1):
        if not isinstance(q, dict):
            abort(400, description=f"Вопрос {i}: неверный формат.")
        options = q.get("options")
        if not isinstance(options, list) or not 2 <= len(options) <= 6:
            abort(400, description=f"Вопрос {i}: нужно от 2 до 6 вариантов ответа.")
        options = [_text(o, f"Вопрос {i}, вариант {j}", 200) for j, o in enumerate(options, start=1)]
        answer = q.get("answer")
        if not isinstance(answer, int) or isinstance(answer, bool) or not 0 <= answer < len(options):
            abort(400, description=f"Вопрос {i}: отметьте правильный вариант ответа.")
        lesson["quiz"].append({
            "id": q.get("id") if isinstance(q.get("id"), int) else None,
            "question": _text(q.get("question"), f"Вопрос {i}", 500),
            "code": _code(q.get("code"), f"Вопрос {i}, код").rstrip() or None,
            "options": options,
            "answer": answer,
            "explanation": _text(q.get("explanation"), f"Вопрос {i}, объяснение", 500, required=False),
        })

    ex = data.get("exercise")
    if not isinstance(ex, dict):
        abort(400, description="Задача: не заполнена.")
    lesson["exercise"] = {
        "title": _text(ex.get("title"), "Задача, название", 100),
        "description": sanitize_html(_text(ex.get("description"), "Задача, условие", 3000)),
        "starter": _code(ex.get("starter"), "Задача, заготовка кода"),
        "hint": _text(ex.get("hint"), "Задача, подсказка", 500, required=False),
        "solution": _code(ex.get("solution"), "Задача, эталонное решение"),
        "tests": _validate_tests(ex.get("tests")),
    }
    return lesson
