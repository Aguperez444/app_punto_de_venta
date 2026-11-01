import pytest

from scripts.seed_db import SAMPLE_PRODUCTS, seed_database


@pytest.mark.integration
def test_seed_database_is_idempotent(tmp_path):
    db_url = f"sqlite:///{tmp_path / 'seeded.db'}"

    first = seed_database(db_url, include_sample_sales=True)
    assert first["products_created"] == len(SAMPLE_PRODUCTS)
    assert first["sales_created"] == 2

    # Segunda ejecución no duplica productos existentes
    second = seed_database(db_url, include_sample_sales=True)
    assert second["products_created"] == 0
    assert second["sales_created"] == 0
