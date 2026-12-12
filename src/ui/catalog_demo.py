import asyncio
import sqlite3
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

from src.bll.catalog import products_in_category
from src.dal.catalog import (
    AsyncProductRepository,
    Category,
    Product,
    catalog_unit_of_work,
    initialize_catalog,
)


async def demonstrate_async(path: Path, category_id: int) -> None:
    repository = AsyncProductRepository(path)
    product = await repository.add(Product("Стратегия", category_id))
    print("Асинхронное добавление и чтение:", await repository.get_by_id(product.id))


def run_demo(path: Path) -> None:
    initialize_catalog(path)
    with catalog_unit_of_work(path) as work:
        games = work.categories.add(Category("Игры"))
        product = work.products.add(Product("Настольная игра", games.id))
        print("Добавление:", product)
        print("Чтение по ID:", work.products.get_by_id(product.id))
        print("Все товары:", work.products.get_all())
        print("Изменение:", work.products.update(replace(product, item_name="Шахматы")))
        print("Поиск по категории:", products_in_category(work.products, games.id))
        print("Удаление:", work.products.delete(product.id))
        print("Чтение после удаления:", work.products.get_by_id(product.id))

    try:
        with catalog_unit_of_work(path) as work:
            work.categories.add(Category("Категория для проверки отката"))
            work.products.add(Product("Товар без категории", -1))
    except sqlite3.IntegrityError:
        with catalog_unit_of_work(path) as work:
            print("Откат транзакции. Категории:", work.categories.get_all())

    asyncio.run(demonstrate_async(path, games.id))


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        run_demo(Path(directory) / "catalog.sqlite3")
