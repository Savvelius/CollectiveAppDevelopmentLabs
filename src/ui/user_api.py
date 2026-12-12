import re
import sqlite3
from argparse import ArgumentParser
from pathlib import Path

from flask import Flask, abort, jsonify, request, url_for
from werkzeug.exceptions import HTTPException

from src.dal.users import UserRepository


HASH_METHOD = "pbkdf2:sha256:600000"
HASH_FORMAT = re.compile(re.escape(HASH_METHOD) + r"\$[A-Za-z0-9]{16}\$[a-f0-9]{64}")


def read_user() -> tuple[str, str]:
    if not request.is_json:
        abort(415, description="Требуется Content-Type: application/json")
    data = request.get_json()
    if not isinstance(data, dict):
        abort(400, description="Требуется объект JSON")

    login, pass_hash = data.get("Login"), data.get("PassHash")
    if not isinstance(login, str) or not 1 <= len(login.strip()) <= 64:
        abort(400, description="Login должен содержать от 1 до 64 символов")
    if not isinstance(pass_hash, str) or not HASH_FORMAT.fullmatch(pass_hash):
        abort(400, description="PassHash должен иметь формат PBKDF2-SHA256")
    return login.strip(), pass_hash


def create_app(db_path: Path) -> Flask:
    app = Flask(__name__)
    app.json.ensure_ascii = False
    users = UserRepository(db_path)
    users.initialize()

    @app.errorhandler(HTTPException)
    def http_error(error: HTTPException):
        response = error.get_response()
        response.set_data(app.json.dumps({"error": error.description}))
        response.mimetype = "application/json"
        return response

    @app.errorhandler(sqlite3.IntegrityError)
    def duplicate_login(error: sqlite3.IntegrityError):
        if error.sqlite_errorcode != sqlite3.SQLITE_CONSTRAINT_UNIQUE:
            app.logger.exception("Ошибка ограничения SQLite")
            return jsonify(error="Ошибка сохранения записи"), 500
        return jsonify(error="Логин уже занят"), 409

    @app.post("/user")
    def create_user():
        login, pass_hash = read_user()
        user_id = users.add(login, pass_hash)
        return (
            jsonify(Id=user_id, Login=login),
            201,
            {"Location": url_for("get_user", user_id=user_id)},
        )

    @app.get("/user/<int:user_id>")
    def get_user(user_id: int):
        user = users.get(user_id)
        if user is None:
            abort(404, description="Пользователь не найден")
        return jsonify(user)

    @app.put("/user/<int:user_id>")
    def update_user(user_id: int):
        login, pass_hash = read_user()
        if not users.update(user_id, login, pass_hash):
            abort(404, description="Пользователь не найден")
        return jsonify(Id=user_id, Login=login)

    @app.delete("/user/<int:user_id>")
    def delete_user(user_id: int):
        if not users.delete(user_id):
            abort(404, description="Пользователь не найден")
        return jsonify(message="Пользователь удалён")

    return app


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("--db", type=Path, default=Path("users.sqlite3"))
    parser.add_argument("--port", type=int, default=5000)
    args = parser.parse_args()
    create_app(args.db).run(host="127.0.0.1", port=args.port)
