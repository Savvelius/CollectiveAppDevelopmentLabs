from dataclasses import dataclass
from typing import Protocol, TypeVar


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
