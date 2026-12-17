"""SQLite storage.

Tables:
  users             – accounts (students and teachers), XP, streak
  study_groups      – teachers' groups; students join with a short code
  lessons           – course lessons (theory and exercise stored as JSON)
  quiz_questions    – questions of each lesson's quiz
  progress          – best quiz result and exercise status per user and lesson
  badges            – badges earned by users
  quiz_answers      – every submitted quiz answer (for teacher statistics)
  exercise_attempts – every exercise check (for teacher statistics)
"""
import sqlite3

import click
from flask import current_app, g
from flask.cli import with_appcontext

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    avatar        TEXT NOT NULL DEFAULT '🐍',
    role          TEXT NOT NULL DEFAULT 'student' CHECK (role IN ('student', 'teacher')),
    group_id      INTEGER REFERENCES study_groups(id) ON DELETE SET NULL,
    xp            INTEGER NOT NULL DEFAULT 0,
    streak        INTEGER NOT NULL DEFAULT 0,
    last_active   TEXT,
    runs          INTEGER NOT NULL DEFAULT 0,
    created_at    TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS study_groups (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT NOT NULL,
    code       TEXT UNIQUE NOT NULL,
    teacher_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS lessons (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    slug          TEXT UNIQUE NOT NULL,
    position      INTEGER NOT NULL,
    title         TEXT NOT NULL,
    icon          TEXT NOT NULL DEFAULT '📘',
    summary       TEXT NOT NULL DEFAULT '',
    theory_json   TEXT NOT NULL,
    exercise_json TEXT NOT NULL,
    published     INTEGER NOT NULL DEFAULT 1,
    updated_at    TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS quiz_questions (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    lesson_id    INTEGER NOT NULL REFERENCES lessons(id) ON DELETE CASCADE,
    position     INTEGER NOT NULL,
    question     TEXT NOT NULL,
    code         TEXT,
    options_json TEXT NOT NULL,
    answer       INTEGER NOT NULL,
    explanation  TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS progress (
    user_id         INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    lesson_slug     TEXT NOT NULL,
    quiz_best       INTEGER NOT NULL DEFAULT 0,
    quiz_total      INTEGER NOT NULL DEFAULT 0,
    exercise_passed INTEGER NOT NULL DEFAULT 0,
    exercise_code   TEXT,
    updated_at      TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id, lesson_slug)
);

CREATE TABLE IF NOT EXISTS badges (
    user_id   INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    badge_id  TEXT NOT NULL,
    earned_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id, badge_id)
);

CREATE TABLE IF NOT EXISTS quiz_answers (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    question_id INTEGER NOT NULL REFERENCES quiz_questions(id) ON DELETE CASCADE,
    choice      INTEGER NOT NULL,          -- -1 means "no answer / time ran out"
    correct     INTEGER NOT NULL,
    created_at  TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS exercise_attempts (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    lesson_id    INTEGER NOT NULL REFERENCES lessons(id) ON DELETE CASCADE,
    passed       INTEGER NOT NULL,
    passed_tests INTEGER NOT NULL,
    total_tests  INTEGER NOT NULL,
    created_at   TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_questions_lesson ON quiz_questions(lesson_id, position);
CREATE INDEX IF NOT EXISTS idx_answers_question ON quiz_answers(question_id);
CREATE INDEX IF NOT EXISTS idx_attempts_lesson  ON exercise_attempts(lesson_id);
"""

# Columns added after the first version: databases created earlier get them here.
_USER_COLUMNS = {
    "role": "TEXT NOT NULL DEFAULT 'student'",
    "group_id": "INTEGER REFERENCES study_groups(id) ON DELETE SET NULL",
}


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def _migrate(db):
    existing = {row["name"] for row in db.execute("PRAGMA table_info(users)")}
    for column, definition in _USER_COLUMNS.items():
        if column not in existing:
            db.execute(f"ALTER TABLE users ADD COLUMN {column} {definition}")
    db.commit()


def init_db():
    db = get_db()
    db.executescript(SCHEMA)
    _migrate(db)
    from .lessons_repo import seed_if_empty
    seed_if_empty()


@click.command("init-db")
@with_appcontext
def init_db_command():
    """Create the database tables."""
    init_db()
    click.echo("Database initialised.")


@click.command("make-teacher")
@click.argument("username")
@with_appcontext
def make_teacher_command(username):
    """Give the teacher role to an existing user: flask make-teacher USERNAME"""
    db = get_db()
    cur = db.execute("UPDATE users SET role = 'teacher' WHERE username = ?", (username,))
    db.commit()
    if cur.rowcount:
        click.echo(f"{username} is now a teacher.")
    else:
        raise click.ClickException(f"User {username} not found. Register on the site first.")


def init_app(app):
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
    app.cli.add_command(make_teacher_command)
    with app.app_context():
        init_db()
