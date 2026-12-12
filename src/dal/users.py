import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path


class UserRepository:
    def __init__(self, path: Path):
        self.path = path

    @contextmanager
    def _connection(self):
        with closing(sqlite3.connect(self.path)) as connection, connection:
            connection.row_factory = sqlite3.Row
            yield connection

    def initialize(self) -> None:
        with self._connection() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS "User" (
                    Id INTEGER PRIMARY KEY,
                    Login TEXT NOT NULL UNIQUE,
                    PassHash TEXT NOT NULL
                )
                """
            )

    def add(self, login: str, pass_hash: str) -> int:
        with self._connection() as connection:
            cursor = connection.execute(
                'INSERT INTO "User" (Login, PassHash) VALUES (?, ?)', (login, pass_hash)
            )
            return cursor.lastrowid

    def get(self, user_id: int) -> dict | None:
        with self._connection() as connection:
            row = connection.execute(
                'SELECT Id, Login FROM "User" WHERE Id = ?', (user_id,)
            ).fetchone()
            return dict(row) if row is not None else None

    def update(self, user_id: int, login: str, pass_hash: str) -> bool:
        with self._connection() as connection:
            cursor = connection.execute(
                'UPDATE "User" SET Login = ?, PassHash = ? WHERE Id = ?',
                (login, pass_hash, user_id),
            )
            return cursor.rowcount == 1

    def delete(self, user_id: int) -> bool:
        with self._connection() as connection:
            cursor = connection.execute('DELETE FROM "User" WHERE Id = ?', (user_id,))
            return cursor.rowcount == 1
