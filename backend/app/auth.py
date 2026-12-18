"""Registration, login, logout and the current user (JSON API)."""
import functools
import re
import sqlite3

from flask import Blueprint, abort, g, jsonify, request, session
from werkzeug.security import check_password_hash, generate_password_hash

from . import gamification
from .db import get_db

bp = Blueprint("auth", __name__, url_prefix="/api/auth")

USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,20}$")
AVATARS = ["🐍", "🦊", "🐼", "🐱", "🦉", "🐸", "🚀", "🤖", "👾", "🦄"]


@bp.before_app_request
def load_logged_in_user():
    user_id = session.get("user_id")
    g.user = None
    if user_id is not None:
        g.user = get_db().execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()


def teacher_required(view):
    @functools.wraps(view)
    def wrapped(**kwargs):
        if g.user is None:
            abort(401, description="Войдите в аккаунт, чтобы продолжить.")
        if g.user["role"] != "teacher":
            abort(403, description="Этот раздел доступен только преподавателю.")
        return view(**kwargs)
    return wrapped


def login_required(view):
    @functools.wraps(view)
    def wrapped(**kwargs):
        if g.user is None:
            abort(401, description="Войдите в аккаунт, чтобы продолжить.")
        return view(**kwargs)
    return wrapped


def _payload():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        abort(400, description="Ожидается JSON.")
    return data


@bp.post("/register")
def register():
    data = _payload()
    username = str(data.get("username", "")).strip()
    password = str(data.get("password", ""))
    avatar = data.get("avatar") if data.get("avatar") in AVATARS else AVATARS[0]
    if not USERNAME_RE.match(username):
        abort(400, description="Имя: 3–20 символов, латинские буквы, цифры или _.")
    if len(password) < 6:
        abort(400, description="Пароль должен быть не короче 6 символов.")
    db = get_db()
    group_id = None
    group_code = str(data.get("group_code") or "").strip().upper()
    if group_code:
        group = db.execute("SELECT id FROM study_groups WHERE code = ?", (group_code,)).fetchone()
        if group is None:
            abort(400, description="Группа с таким кодом не найдена. Проверьте код или оставьте поле пустым.")
        group_id = group["id"]
    try:
        cur = db.execute(
            "INSERT INTO users (username, password_hash, avatar, group_id) VALUES (?, ?, ?, ?)",
            (username, generate_password_hash(password), avatar, group_id),
        )
        db.commit()
    except sqlite3.IntegrityError:
        abort(409, description="Такое имя уже занято.")
    session.clear()
    session["user_id"] = cur.lastrowid
    g.user = db.execute("SELECT * FROM users WHERE id = ?", (cur.lastrowid,)).fetchone()
    gamification.touch_streak(g.user["id"])
    return jsonify(user=gamification.user_summary(g.user["id"])), 201


@bp.post("/login")
def login():
    data = _payload()
    username = str(data.get("username", "")).strip()
    password = str(data.get("password", ""))
    user = get_db().execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    if user is None or not check_password_hash(user["password_hash"], password):
        abort(401, description="Неверное имя пользователя или пароль.")
    session.clear()
    session["user_id"] = user["id"]
    gamification.touch_streak(user["id"])
    return jsonify(user=gamification.user_summary(user["id"]))


@bp.post("/logout")
def logout():
    session.clear()
    return jsonify(ok=True)


@bp.get("/me")
def me():
    if g.user is None:
        return jsonify(user=None)
    gamification.touch_streak(g.user["id"])
    return jsonify(user=gamification.user_summary(g.user["id"]))


@bp.get("/avatars")
def avatars():
    return jsonify(avatars=AVATARS)
