import asyncio
import sqlite3
from contextlib import closing
from dataclasses import replace

import pytest

from src.catalog_contracts import Category, Product
from src.dal.catalog import AsyncProductRepository, catalog_unit_of_work, initialize_catalog


@pytest.fixture
def catalog_path(tmp_path):
    path = tmp_path / "catalog.sqlite3"
    initialize_catalog(path)
    return path


def test_product_crud_and_commit(catalog_path):
    with catalog_unit_of_work(catalog_path) as work:
        category = work.categories.add(Category("Игры"))
        product = work.products.add(Product("Шахматы", category.id))
        assert isinstance(product.id, int)

    changed = replace(product, item_name="Шахматы дорожные")
    with catalog_unit_of_work(catalog_path) as work:
        assert work.products.get_by_id(product.id) == product
        assert work.products.get_all() == [product]
        assert work.products.update(changed)

    with catalog_unit_of_work(catalog_path) as work:
        assert work.products.get_by_id(product.id) == changed
        assert work.products.delete(product.id)
        assert work.products.get_by_id(product.id) is None


def test_missing_product_returns_empty_results(catalog_path):
    with catalog_unit_of_work(catalog_path) as work:
        assert work.products.get_by_id(42) is None
        assert work.products.get_all() == []
        assert work.products.find_by_category(42) == []
        assert not work.products.update(Product("Неизвестный", category_id=42, id=42))
        assert not work.products.delete(42)


def test_search_filters_by_category_and_orders_by_id(catalog_path):
    with catalog_unit_of_work(catalog_path) as work:
        games = work.categories.add(Category("Игры"))
        tools = work.categories.add(Category("Программы"))
        first = work.products.add(Product("Шахматы", games.id))
        other = work.products.add(Product("Антивирус", tools.id))
        last = work.products.add(Product("Го", games.id))
        assert work.products.find_by_category(games.id) == [first, last]
        assert work.products.find_by_category(tools.id) == [other]


def test_foreign_key_failure_rolls_back_both_repositories(catalog_path):
    with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
        with catalog_unit_of_work(catalog_path) as work:
            category = work.categories.add(Category("Игры"))
            work.products.add(Product("Шахматы", category.id))
            work.products.add(Product("Некорректная запись", -1))

    with catalog_unit_of_work(catalog_path) as work:
        assert work.products.get_all() == []
        assert work.categories.get_all() == []


def test_new_index_is_created_on_existing_database(catalog_path):
    with catalog_unit_of_work(catalog_path) as work:
        category = work.categories.add(Category("Игры"))
        product = work.products.add(Product("Шахматы", category.id))
    with closing(sqlite3.connect(catalog_path)) as db, db:
        db.execute("DROP INDEX idx_items_category_id")

    initialize_catalog(catalog_path)
    initialize_catalog(catalog_path)

    with closing(sqlite3.connect(catalog_path)) as db:
        plan = db.execute(
            "EXPLAIN QUERY PLAN SELECT item_id FROM items WHERE category_id = ?",
            (category.id,),
        ).fetchone()
        assert "idx_items_category_id" in plan[3]
    with catalog_unit_of_work(catalog_path) as work:
        assert work.products.find_by_category(category.id) == [product]


def test_async_repository_reads_committed_data_and_propagates_errors(catalog_path):
    with catalog_unit_of_work(catalog_path) as work:
        category = work.categories.add(Category("Игры"))

    async def exercise():
        repository = AsyncProductRepository(catalog_path)
        saved = await repository.add(Product("Шахматы", category.id))
        assert await repository.get_by_id(saved.id) == saved
        assert await repository.get_by_id(-1) is None
        with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
            await repository.add(Product("Некорректная запись", -1))
        return saved

    saved = asyncio.run(exercise())
    with catalog_unit_of_work(catalog_path) as work:
        assert work.products.get_all() == [saved]
