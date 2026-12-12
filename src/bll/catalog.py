from src.catalog_contracts import Product, ProductRepository


def products_in_category(repository: ProductRepository, category_id: int) -> list[Product]:
    if category_id < 1:
        raise ValueError("Идентификатор категории должен быть положительным")
    return repository.find_by_category(category_id)
