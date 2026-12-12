import asyncio
import sqlite3
from collections.abc import Iterator
from contextlib import closing, contextmanager
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Generic, Protocol, TypeVar


@dataclass(frozen=True)
class Category:
    category_name: str
    id: int | None = None


@dataclass(frozen=True)
class Product:
    item_name: str
    category_id: int
    id: int | None = None


class Entity(Protocol):
    @property
    def id(self) -> int | None: ...


T = TypeVar("T", bound=Entity)


class Repository(Protocol[T]):
    def get_by_id(self, entity_id: int) -> T | None: ...
    def get_all(self) -> list[T]: ...
    def add(self, entity: T) -> T: ...
    def update(self, entity: T) -> bool: ...
    def delete(self, entity_id: int) -> bool: ...


class ProductRepository(Repository[Product], Protocol):
    def find_by_category(self, category_id: int) -> list[Product]: ...


class SQLiteRepository(Generic[T]):
    """Параметры таблицы задаёт реализация репозитория."""

    def __init__(
        self,
        connection: sqlite3.Connection,
        model: type[T],
        table: str,
        key: str,
        columns: tuple[str, ...],
    ):
        self.connection = connection
        self.model = model
        self.table = table
        self.key = key
        self.columns = columns
        self.select = f"SELECT {key} AS id, {', '.join(columns)} FROM {table}"

    def get_by_id(self, entity_id: int) -> T | None:
        row = self.connection.execute(
            f"{self.select} WHERE {self.key} = ?", (entity_id,)
        ).fetchone()
        return self.model(**dict(row)) if row is not None else None

    def get_all(self) -> list[T]:
        rows = self.connection.execute(f"{self.select} ORDER BY {self.key}")
        return [self.model(**dict(row)) for row in rows]

    def add(self, entity: T) -> T:
        columns = ", ".join(self.columns)
        placeholders = ", ".join("?" for _ in self.columns)
        values = tuple(getattr(entity, column) for column in self.columns)
        cursor = self.connection.execute(
            f"INSERT INTO {self.table} ({columns}) VALUES ({placeholders})", values
        )
        return replace(entity, id=cursor.lastrowid)

    def update(self, entity: T) -> bool:
        assignments = ", ".join(f"{column} = ?" for column in self.columns)
        values = tuple(getattr(entity, column) for column in self.columns)
        cursor = self.connection.execute(
            f"UPDATE {self.table} SET {assignments} WHERE {self.key} = ?",
            (*values, entity.id),
        )
        return cursor.rowcount == 1

    def delete(self, entity_id: int) -> bool:
        cursor = self.connection.execute(
            f"DELETE FROM {self.table} WHERE {self.key} = ?", (entity_id,)
        )
        return cursor.rowcount == 1


class SQLiteProductRepository(SQLiteRepository[Product]):
    def __init__(self, connection: sqlite3.Connection):
        super().__init__(connection, Product, "items", "item_id", ("item_name", "category_id"))

    def find_by_category(self, category_id: int) -> list[Product]:
        rows = self.connection.execute(
            f"{self.select} WHERE category_id = ? ORDER BY item_id", (category_id,)
        )
        return [Product(**dict(row)) for row in rows]


@dataclass
class CatalogUnitOfWork:
    categories: Repository[Category]
    products: ProductRepository


def initialize_catalog(path: Path) -> None:
    with closing(sqlite3.connect(path)) as connection, connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS item_categories (
                category_id INTEGER PRIMARY KEY,
                category_name TEXT NOT NULL UNIQUE
            );
            CREATE TABLE IF NOT EXISTS items (
                item_id INTEGER PRIMARY KEY,
                item_name TEXT NOT NULL,
                category_id INTEGER NOT NULL REFERENCES item_categories(category_id)
            );
            """
        )


@contextmanager
def catalog_unit_of_work(path: Path) -> Iterator[CatalogUnitOfWork]:
    with closing(sqlite3.connect(path)) as connection, connection:
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("BEGIN")
        yield CatalogUnitOfWork(
            SQLiteRepository(
                connection, Category, "item_categories", "category_id", ("category_name",)
            ),
            SQLiteProductRepository(connection),
        )


class AsyncProductRepository:
    def __init__(self, path: Path):
        self.path = path

    async def get_by_id(self, item_id: int) -> Product | None:
        def find() -> Product | None:
            with catalog_unit_of_work(self.path) as work:
                return work.products.get_by_id(item_id)

        return await asyncio.to_thread(find)

    async def add(self, product: Product) -> Product:
        def insert() -> Product:
            with catalog_unit_of_work(self.path) as work:
                return work.products.add(product)

        return await asyncio.to_thread(insert)
