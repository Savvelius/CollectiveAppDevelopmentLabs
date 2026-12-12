import argparse
import sqlite3
from contextlib import closing
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from timeit import repeat

from src.dal.catalog import Product, SQLiteProductRepository, initialize_catalog


CATEGORY_COUNT = 1_000
PRODUCT_COUNT = 100_000
TARGET_CATEGORY = 7
CALLS_PER_RUN = 60


def seed(path: Path) -> None:
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("PRAGMA foreign_keys = ON")
        db.executemany(
            "INSERT INTO item_categories VALUES (?, ?)",
            ((i, f"Category {i}") for i in range(1, CATEGORY_COUNT + 1)),
        )
        db.executemany(
            "INSERT INTO items VALUES (?, ?, ?)",
            (
                (i, f"Product {i}", 1 + (i - 1) % CATEGORY_COUNT)
                for i in range(1, PRODUCT_COUNT + 1)
            ),
        )


def measure(path: Path, label: str) -> tuple[str, list[Product]]:
    with closing(sqlite3.connect(path)) as db:
        db.row_factory = sqlite3.Row
        repository = SQLiteProductRepository(db)
        query = repository.select + " WHERE category_id = ? ORDER BY item_id"
        plan = db.execute("EXPLAIN QUERY PLAN " + query, (TARGET_CATEGORY,)).fetchone()
        result = repository.find_by_category(TARGET_CATEGORY)
        samples = repeat(
            lambda: repository.find_by_category(TARGET_CATEGORY),
            number=CALLS_PER_RUN,
            repeat=5,
        )
    milliseconds = median(samples) * 1_000 / CALLS_PER_RUN
    print(f"{label}: {milliseconds:.4f} ms/query, {len(result)} products")
    print(f"  {plan['detail']}")
    return plan["detail"], result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline", action="store_true")
    args = parser.parse_args()
    with TemporaryDirectory() as directory:
        path = Path(directory) / "benchmark.sqlite3"
        initialize_catalog(path)
        seed(path)
        print(f"Rows: {PRODUCT_COUNT}, categories: {CATEGORY_COUNT}, target: {TARGET_CATEGORY}")
        if args.baseline:
            measure(path, "Original repository")
            return

        with closing(sqlite3.connect(path)) as db, db:
            db.execute("DROP INDEX IF EXISTS idx_items_category_id")
        _, before = measure(path, "Without index")
        initialize_catalog(path)
        plan, after = measure(path, "With index")
        assert before == after
        assert "idx_items_category_id" in plan


if __name__ == "__main__":
    main()
