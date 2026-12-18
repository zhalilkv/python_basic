"""Reading and writing lessons in the database.

Lessons used to live in content.py; now content.py only seeds an empty
database, and teachers edit lessons through the site.
"""
import json

from .db import get_db


def _lesson_row_to_dict(row):
    return {
        "id": row["id"],
        "slug": row["slug"],
        "position": row["position"],
        "title": row["title"],
        "icon": row["icon"],
        "summary": row["summary"],
        "published": bool(row["published"]),
    }


def list_lessons(published_only=True):
    """Lessons in course order, without theory/quiz/exercise (for maps and lists)."""
    sql = """SELECT l.*, (SELECT COUNT(*) FROM quiz_questions q WHERE q.lesson_id = l.id) AS quiz_count
             FROM lessons l {where} ORDER BY l.position, l.id"""
    rows = get_db().execute(sql.format(where="WHERE l.published = 1" if published_only else "")).fetchall()
    return [_lesson_row_to_dict(r) | {"quiz_count": r["quiz_count"]} for r in rows]


def get_lesson(slug, published_only=True):
    """The full lesson, including quiz answers and exercise tests (server side only)."""
    db = get_db()
    row = db.execute("SELECT * FROM lessons WHERE slug = ?", (slug,)).fetchone()
    if row is None or (published_only and not row["published"]):
        return None
    questions = db.execute(
        "SELECT * FROM quiz_questions WHERE lesson_id = ? ORDER BY position, id", (row["id"],)
    ).fetchall()
    return _lesson_row_to_dict(row) | {
        "theory": json.loads(row["theory_json"]),
        "exercise": json.loads(row["exercise_json"]),
        "quiz": [
            {
                "id": q["id"],
                "question": q["question"],
                "code": q["code"],
                "options": json.loads(q["options_json"]),
                "answer": q["answer"],
                "explanation": q["explanation"],
            }
            for q in questions
        ],
    }


def slug_exists(slug):
    return get_db().execute("SELECT 1 FROM lessons WHERE slug = ?", (slug,)).fetchone() is not None


def save_lesson(data, slug=None):
    """Create a lesson (slug=None) or update an existing one. `data` is already validated.

    Quiz questions that keep their "id" are updated in place, so the statistics
    collected for them survive editing; questions left out are deleted.
    """
    db = get_db()
    fields = (data["title"], data["icon"], data["summary"],
              json.dumps(data["theory"], ensure_ascii=False),
              json.dumps(data["exercise"], ensure_ascii=False),
              1 if data["published"] else 0)
    if slug is None:
        position = db.execute("SELECT COALESCE(MAX(position), 0) + 1 FROM lessons").fetchone()[0]
        cur = db.execute(
            """INSERT INTO lessons (title, icon, summary, theory_json, exercise_json, published, slug, position)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (*fields, data["slug"], position),
        )
        lesson_id = cur.lastrowid
        slug = data["slug"]
    else:
        lesson_id = db.execute("SELECT id FROM lessons WHERE slug = ?", (slug,)).fetchone()["id"]
        db.execute(
            """UPDATE lessons SET title = ?, icon = ?, summary = ?, theory_json = ?, exercise_json = ?,
               published = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?""",
            (*fields, lesson_id),
        )

    existing = {r["id"] for r in db.execute("SELECT id FROM quiz_questions WHERE lesson_id = ?", (lesson_id,))}
    kept = set()
    for position, q in enumerate(data["quiz"]):
        values = (position, q["question"], q.get("code") or None,
                  json.dumps(q["options"], ensure_ascii=False), q["answer"], q["explanation"])
        if q.get("id") in existing:
            db.execute(
                """UPDATE quiz_questions SET position = ?, question = ?, code = ?, options_json = ?,
                   answer = ?, explanation = ? WHERE id = ?""",
                (*values, q["id"]),
            )
            kept.add(q["id"])
        else:
            db.execute(
                """INSERT INTO quiz_questions (position, question, code, options_json, answer, explanation, lesson_id)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (*values, lesson_id),
            )
    for qid in existing - kept:
        db.execute("DELETE FROM quiz_questions WHERE id = ?", (qid,))
    db.commit()
    return slug


def delete_lesson(slug):
    db = get_db()
    db.execute("DELETE FROM lessons WHERE slug = ?", (slug,))
    db.execute("DELETE FROM progress WHERE lesson_slug = ?", (slug,))
    db.commit()


def reorder(slugs):
    db = get_db()
    for position, slug in enumerate(slugs, start=1):
        db.execute("UPDATE lessons SET position = ? WHERE slug = ?", (position, slug))
    db.commit()


def seed_if_empty():
    """Fill an empty database with the starter course from content.py."""
    if get_db().execute("SELECT COUNT(*) FROM lessons").fetchone()[0]:
        return
    from .content import LESSONS
    for lesson in LESSONS:
        save_lesson({**lesson, "published": True})
