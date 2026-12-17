"""Python Basics — backend (REST API) of the educational web application."""
import os

from flask import Flask, jsonify, request, send_from_directory
from werkzeug.exceptions import HTTPException


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-change-me"),
        DATABASE=os.path.join(app.instance_path, "python_basics.sqlite"),
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_HTTPONLY=True,
        RUN_TIMEOUT=5,           # seconds a learner's program may run
        RUN_MEMORY_MB=256,       # address-space limit for a learner's program
        MAX_CODE_LENGTH=20_000,  # characters
    )
    if test_config:
        app.config.update(test_config)

    os.makedirs(app.instance_path, exist_ok=True)

    from . import db
    db.init_app(app)

    from . import api, auth, teacher
    app.register_blueprint(auth.bp)
    app.register_blueprint(api.bp)
    app.register_blueprint(teacher.bp)

    @app.before_request
    def require_json_for_writes():
        # Simple CSRF defence: a cross-site HTML form cannot send a JSON body
        # with this custom header, so every state-changing request must have it.
        if request.method in ("POST", "PUT", "PATCH", "DELETE") \
                and request.headers.get("X-Requested-With") != "PythonBasics":
            return jsonify(error="Missing X-Requested-With header"), 400

    @app.errorhandler(HTTPException)
    def http_error(exc):
        if exc.code == 404 and not request.path.startswith("/api/"):
            return _spa_index()
        return jsonify(error=exc.description), exc.code

    # In production Flask also serves the built React app (frontend/dist).
    dist = os.path.abspath(os.path.join(app.root_path, "..", "..", "frontend", "dist"))

    def _spa_index():
        index = os.path.join(dist, "index.html")
        if not os.path.exists(index):
            return jsonify(error="Frontend is not built. Run `npm run build` in frontend/ "
                                 "or use the Vite dev server on :5173."), 404
        return send_from_directory(dist, "index.html")

    @app.get("/")
    @app.get("/<path:path>")
    def frontend(path=""):
        if path and os.path.isfile(os.path.join(dist, path)):
            return send_from_directory(dist, path)
        return _spa_index()

    return app
