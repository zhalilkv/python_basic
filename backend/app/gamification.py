"""Game mechanics: experience points (XP), levels, daily streaks, stars and badges."""
from datetime import date, timedelta

from .db import get_db
from .lessons_repo import list_lessons

# --- XP rewards -------------------------------------------------------------
XP_PER_CORRECT_ANSWER = 10
XP_EXERCISE = 50
XP_LESSON_COMPLETE = 25
XP_DAILY_LOGIN = 5
QUIZ_PASS_RATIO = 0.6  # 60 % correct answers are needed to pass a quiz

LEVEL_TITLES = [
    "Новичок", "Ученик", "Исследователь", "Кодер", "Знаток",
    "Программист", "Эксперт", "Мастер", "Гуру", "Легенда",
]

BADGES = {
    "first_steps":   {"icon": "👣", "title": "Первые шаги",     "description": "Пройдите первый урок"},
    "first_code":    {"icon": "💻", "title": "Первый код",      "description": "Решите первую задачу"},
    "quiz_perfect":  {"icon": "🎯", "title": "Снайпер",         "description": "Ответьте правильно на все вопросы теста"},
    "explorer":      {"icon": "🧪", "title": "Экспериментатор", "description": "Запустите код в песочнице 10 раз"},
    "streak_3":      {"icon": "🔥", "title": "В ударе",         "description": "Занимайтесь 3 дня подряд"},
    "streak_7":      {"icon": "☄️", "title": "Неделя кода",     "description": "Занимайтесь 7 дней подряд"},
    "halfway":       {"icon": "🏔️", "title": "Полпути",         "description": "Пройдите половину уроков"},
    "perfectionist": {"icon": "⭐", "title": "Перфекционист",   "description": "Соберите 3 звезды в трёх уроках"},
    "level_5":       {"icon": "🎓", "title": "Знаток",          "description": "Достигните 5 уровня"},
    "master":        {"icon": "👑", "title": "Мастер Python",   "description": "Пройдите все уроки курса"},
}


# --- levels -----------------------------------------------------------------

def xp_for_level(level):
    """Total XP needed to reach `level` (level 1 starts at 0 XP)."""
    return 50 * level * (level - 1)


def level_info(xp):
    level = 1
    while xp >= xp_for_level(level + 1):
        level += 1
    start, end = xp_for_level(level), xp_for_level(level + 1)
    return {
        "level": level,
        "title": LEVEL_TITLES[min(level, len(LEVEL_TITLES)) - 1],
        "xp": xp,
        "level_start": start,
        "next_level_xp": end,
        "progress": round((xp - start) / (end - start), 3),
    }


# --- progress / stars -------------------------------------------------------

def lesson_stars(row):
    """0–3 stars: passed quiz, solved exercise, perfect quiz."""
    if row is None:
        return 0
    stars = 0
    if row["quiz_total"] and row["quiz_best"] >= QUIZ_PASS_RATIO * row["quiz_total"]:
        stars += 1
    if row["exercise_passed"]:
        stars += 1
    if row["quiz_total"] and row["quiz_best"] == row["quiz_total"] and row["exercise_passed"]:
        stars += 1
    return stars


def is_completed(row):
    return (
        row is not None
        and row["exercise_passed"]
        and row["quiz_total"] > 0
        and row["quiz_best"] >= QUIZ_PASS_RATIO * row["quiz_total"]
    )


def get_progress(user_id):
    rows = get_db().execute("SELECT * FROM progress WHERE user_id = ?", (user_id,)).fetchall()
    return {row["lesson_slug"]: row for row in rows}


def lesson_states(user_id):
    """Status of every lesson for the course map: locked / open / completed."""
    progress = get_progress(user_id)
    states = []
    previous_done = True  # the first lesson is always open
    for lesson in list_lessons():
        row = progress.get(lesson["slug"])
        done = is_completed(row)
        status = "completed" if done else ("open" if previous_done else "locked")
        states.append({"slug": lesson["slug"], "title": lesson["title"], "icon": lesson["icon"],
                       "summary": lesson["summary"], "status": status, "stars": lesson_stars(row)})
        previous_done = done
    return states


def is_unlocked(user, slug):
    if user["role"] == "teacher":
        return True  # teachers may open any lesson to preview it
    return any(s["slug"] == slug and s["status"] != "locked" for s in lesson_states(user["id"]))


# --- XP, streaks, badges ----------------------------------------------------

def add_xp(user_id, amount):
    if amount > 0:
        db = get_db()
        db.execute("UPDATE users SET xp = xp + ? WHERE id = ?", (amount, user_id))
        db.commit()


def touch_streak(user_id, today=None):
    """Update the daily streak; the first visit of a day gives a small XP bonus."""
    today = today or date.today()
    db = get_db()
    user = db.execute("SELECT streak, last_active FROM users WHERE id = ?", (user_id,)).fetchone()
    last = date.fromisoformat(user["last_active"]) if user["last_active"] else None
    if last == today:
        return 0
    streak = user["streak"] + 1 if last == today - timedelta(days=1) else 1
    db.execute(
        "UPDATE users SET streak = ?, last_active = ?, xp = xp + ? WHERE id = ?",
        (streak, today.isoformat(), XP_DAILY_LOGIN, user_id),
    )
    db.commit()
    check_badges(user_id)
    return XP_DAILY_LOGIN


def earned_badges(user_id):
    rows = get_db().execute(
        "SELECT badge_id, earned_at FROM badges WHERE user_id = ?", (user_id,)
    ).fetchall()
    return {row["badge_id"]: row["earned_at"] for row in rows}


def check_badges(user_id):
    """Award every badge whose condition is now met; return the newly earned ones."""
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    states = lesson_states(user_id)
    progress = get_progress(user_id)
    rows = [progress[s["slug"]] for s in states if s["slug"] in progress]
    completed = sum(1 for s in states if s["status"] == "completed")
    total = len(states)

    conditions = {
        "first_steps": completed >= 1,
        "first_code": any(r["exercise_passed"] for r in rows),
        "quiz_perfect": any(r["quiz_total"] and r["quiz_best"] == r["quiz_total"] for r in rows),
        "explorer": user["runs"] >= 10,
        "streak_3": user["streak"] >= 3,
        "streak_7": user["streak"] >= 7,
        "halfway": total > 0 and completed >= total / 2,
        "perfectionist": sum(1 for r in rows if lesson_stars(r) == 3) >= 3,
        "level_5": level_info(user["xp"])["level"] >= 5,
        "master": total > 0 and completed == total,
    }
    already = earned_badges(user_id)
    new = [bid for bid, ok in conditions.items() if ok and bid not in already]
    for bid in new:
        db.execute("INSERT OR IGNORE INTO badges (user_id, badge_id) VALUES (?, ?)", (user_id, bid))
    db.commit()
    return [{"id": bid, **BADGES[bid]} for bid in new]


def user_summary(user_id):
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    states = lesson_states(user_id)
    group = None
    if user["group_id"] is not None:
        row = db.execute("SELECT id, name FROM study_groups WHERE id = ?", (user["group_id"],)).fetchone()
        group = dict(row) if row else None
    return {
        "id": user["id"],
        "username": user["username"],
        "avatar": user["avatar"],
        "role": user["role"],
        "group": group,
        "last_active": user["last_active"],
        "streak": user["streak"],
        "runs": user["runs"],
        "level": level_info(user["xp"]),
        "completed_lessons": sum(1 for s in states if s["status"] == "completed"),
        "total_lessons": len(states),
        "stars": sum(s["stars"] for s in states),
        "max_stars": 3 * len(states),
        "badges_count": len(earned_badges(user_id)),
    }


def reward(user_id, xp, before_level, before_completed):
    """Bundle what the learner just won, so the UI can celebrate it."""
    add_xp(user_id, xp)
    summary_after = user_summary(user_id)
    lesson_done_now = summary_after["completed_lessons"] > before_completed
    if lesson_done_now:
        add_xp(user_id, XP_LESSON_COMPLETE)
        xp += XP_LESSON_COMPLETE
        summary_after = user_summary(user_id)
    new_badges = check_badges(user_id)
    summary_after = user_summary(user_id)
    return {
        "xp_gained": xp,
        "lesson_completed": lesson_done_now,
        "level_up": summary_after["level"]["level"] > before_level,
        "new_badges": new_badges,
        "user": summary_after,
    }
