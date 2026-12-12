import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from werkzeug.serving import WSGIRequestHandler, make_server
from werkzeug.security import generate_password_hash

from src.ui.user_api import HASH_METHOD, create_app


class QuietRequestHandler(WSGIRequestHandler):
    def log_request(self, code="-", size="-"):
        pass


def call(base: str, method: str, path: str, payload: dict | None = None) -> dict:
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json"} if body is not None else {}
    request = Request(base + path, data=body, headers=headers, method=method)
    try:
        response = urlopen(request, timeout=5)
    except HTTPError as error:
        response = error

    with response:
        result = json.load(response)
        print(f"{method} {path} → {response.status} {json.dumps(result, ensure_ascii=False)}")
        return result


def run_demo(path: Path) -> None:
    app = create_app(path)
    with make_server("127.0.0.1", 0, app, request_handler=QuietRequestHandler) as server:
        worker = Thread(target=server.serve_forever)
        worker.start()
        try:
            base = f"http://127.0.0.1:{server.server_port}"
            pass_hash = generate_password_hash("demo-password", method=HASH_METHOD, salt_length=16)
            data = {"Login": "demo_user", "PassHash": pass_hash}
            created = call(base, "POST", "/user", data)
            user_path = f"/user/{created['Id']}"
            call(base, "GET", user_path)
            call(base, "POST", "/user", data)
            call(base, "POST", "/user", {"Login": "plain", "PassHash": "plain-text"})
            call(base, "PUT", user_path, {**data, "Login": "demo_updated"})
            call(base, "GET", user_path)
            call(base, "DELETE", user_path)
            call(base, "GET", user_path)
        finally:
            server.shutdown()
            worker.join()


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        run_demo(Path(directory) / "users.sqlite3")
