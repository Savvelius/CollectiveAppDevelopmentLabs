from unittest.mock import create_autospec

import pytest

from src.bll.catalog import products_in_category
from src.catalog_contracts import Product, ProductRepository


def test_search_delegates_to_repository():
    repository = create_autospec(ProductRepository, instance=True, spec_set=True)
    expected = [Product("Шахматы", category_id=4, id=1)]
    repository.find_by_category.return_value = expected

    assert products_in_category(repository, 4) == expected
    repository.find_by_category.assert_called_once_with(4)


@pytest.mark.parametrize("category_id", [0, -4])
def test_invalid_category_is_rejected_before_access_to_repository(category_id):
    repository = create_autospec(ProductRepository, instance=True, spec_set=True)

    with pytest.raises(ValueError, match="должен быть положительным"):
        products_in_category(repository, category_id)

    repository.find_by_category.assert_not_called()


def test_repository_error_reaches_caller():
    repository = create_autospec(ProductRepository, instance=True, spec_set=True)
    repository.find_by_category.side_effect = RuntimeError("Временная ошибка чтения")

    with pytest.raises(RuntimeError, match="Ошибка|ошибка"):
        products_in_category(repository, 4)
