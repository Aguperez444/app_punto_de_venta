from __future__ import annotations

from datetime import datetime
import pytest
from fastapi.testclient import TestClient

from app.infrastructure.config.config_files_persistance import ConfigFilesPersistence
from app.infrastructure.di.container import AppContainer
from app.infrastructure.ui.fastapi.dependencies import get_uow_factory
from app.infrastructure.ui.fastapi.main import create_app

pytestmark = pytest.mark.integration


@pytest.fixture()
def api_client(uow_factory_integration, tmp_path, monkeypatch):
    monkeypatch.delenv("API_KEY", raising=False)
    container = AppContainer(config=ConfigFilesPersistence(base_dir=tmp_path))
    app = create_app(container=container, run_migrations=False)
    app.dependency_overrides[get_uow_factory] = lambda: uow_factory_integration
    with TestClient(app) as client:
        yield client


def test_health_and_openapi(api_client: TestClient):
    res = api_client.get("/api/v1/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["database"] == "ok"

    schema = api_client.get("/openapi.json")
    assert schema.status_code == 200
    assert "/api/v1/products" in schema.json()["paths"]
    assert "/api/v1/sales" in schema.json()["paths"]


def test_api_key_authentication(api_client: TestClient, monkeypatch):
    monkeypatch.setenv("API_KEY", "secret-farma-key")

    unauth = api_client.get("/api/v1/products")
    assert unauth.status_code == 401

    wrong = api_client.get("/api/v1/products", headers={"X-API-Key": "wrong"})
    assert wrong.status_code == 401

    ok = api_client.get("/api/v1/products", headers={"X-API-Key": "secret-farma-key"})
    assert ok.status_code == 200


def test_products_crud_barcode_soft_delete_and_filters(api_client: TestClient):
    # Crear dos productos
    r1 = api_client.post(
        "/api/v1/products",
        json={
            "nombre": "Ibuprofeno 400mg",
            "codigo": "IBU400",
            "precio": "150,50",
            "detalle": "Caja x 10",
            "codigo_de_barras": "7791112223334",
            "stock": 5,
        },
    )
    assert r1.status_code == 201
    p1 = r1.json()
    assert p1["precio_str"] == "$150,50"
    assert p1["activo"] is True

    r2 = api_client.post(
        "/api/v1/products",
        json={
            "nombre": "Alcohol 70%",
            "codigo": "ALC70",
            "precio": "400.00",
            "stock": 0,
        },
    )
    assert r2.status_code == 201
    p2 = r2.json()

    # Listado alfabético y filtros
    lst = api_client.get("/api/v1/products", params={"alphabetical": True})
    assert lst.status_code == 200
    assert lst.json()["total"] == 2
    assert [p["nombre"] for p in lst.json()["items"]] == ["Alcohol 70%", "Ibuprofeno 400mg"]

    no_stock = api_client.get("/api/v1/products", params={"only_no_stock": True})
    assert no_stock.json()["total"] == 1
    assert no_stock.json()["items"][0]["id_producto"] == p2["id_producto"]

    # Búsqueda por código de barras y por ID
    by_bc = api_client.get("/api/v1/products/barcode/7791112223334")
    assert by_bc.status_code == 200
    assert by_bc.json()["id_producto"] == p1["id_producto"]

    assert api_client.get("/api/v1/products/99999").status_code == 404

    # Actualizar producto
    upd = api_client.put(
        f"/api/v1/products/{p1['id_producto']}",
        json={
            "nombre": "Ibuprofeno 600mg",
            "codigo": "IBU600",
            "precio": "200,00",
            "detalle": "Caja x 20",
            "codigo_de_barras": "7791112223334",
            "stock": 8,
        },
    )
    assert upd.status_code == 200
    assert upd.json()["nombre"] == "Ibuprofeno 600mg"
    assert upd.json()["stock"] == 8

    # Soft-delete y restore
    del_res = api_client.delete(f"/api/v1/products/{p1['id_producto']}")
    assert del_res.status_code == 200
    assert api_client.get("/api/v1/products").json()["total"] == 1
    assert api_client.get("/api/v1/products", params={"include_inactive": True}).json()["total"] == 2

    rest_res = api_client.post(f"/api/v1/products/{p1['id_producto']}/restore")
    assert rest_res.status_code == 200
    assert api_client.get("/api/v1/products").json()["total"] == 2


def test_stock_adjustments_and_bulk_price_updates(api_client: TestClient):
    p = api_client.post(
        "/api/v1/products",
        json={"nombre": "Jarabe", "codigo": "JAR", "precio": "100,00", "stock": 2},
    ).json()
    pid = p["id_producto"]

    # Restar más del stock actual -> permite negativo por regla de negocio
    sub = api_client.patch(f"/api/v1/products/{pid}/stock", json={"mode": "subtract", "quantity": 5})
    assert sub.status_code == 200
    assert sub.json()["stock"] == -3

    add = api_client.patch(f"/api/v1/products/{pid}/stock", json={"mode": "add", "quantity": 10})
    assert add.status_code == 200
    assert add.json()["stock"] == 7

    exact = api_client.patch(f"/api/v1/products/{pid}/stock", json={"mode": "set", "quantity": -1})
    assert exact.status_code == 200
    assert exact.json()["stock"] == -1

    # Porcentaje masivo (+15%)
    bulk = api_client.post(
        "/api/v1/products/prices/bulk",
        json={"apply_to_all": True, "percent": "15"},
    )
    assert bulk.status_code == 200
    assert api_client.get(f"/api/v1/products/{pid}").json()["precio_str"] == "$115,00"

    # Precio fijo
    fixed = api_client.post(
        "/api/v1/products/prices/bulk",
        json={"product_ids": [pid], "new_price": "$250,75"},
    )
    assert fixed.status_code == 200
    assert api_client.get(f"/api/v1/products/{pid}").json()["precio_str"] == "$250,75"

    # Porcentaje inválido (-100%) -> 422
    bad = api_client.post(
        "/api/v1/products/prices/bulk",
        json={"apply_to_all": True, "percent": "-100"},
    )
    assert bad.status_code == 422


def test_sales_multi_item_negative_stock_and_queries(api_client: TestClient):
    p1 = api_client.post(
        "/api/v1/products",
        json={"nombre": "Amoxicilina", "codigo": "AMO", "precio": "120,00", "stock": 1},
    ).json()
    p2 = api_client.post(
        "/api/v1/products",
        json={"nombre": "Vitamina C", "codigo": "VIT", "precio": "80,50", "stock": 0},
    ).json()

    sale_dt = datetime(2026, 10, 31, 14, 30, 0).isoformat()
    created = api_client.post(
        "/api/v1/sales",
        json={
            "date": sale_dt,
            "items": [
                {"product_id": p1["id_producto"], "amount": 3},
                {"product_id": p2["id_producto"], "amount": 2},
            ],
        },
    )
    assert created.status_code == 201
    venta_id = created.json()["venta_id"]

    # Stock quedó negativo (permitido)
    assert api_client.get(f"/api/v1/products/{p1['id_producto']}").json()["stock"] == -2
    assert api_client.get(f"/api/v1/products/{p2['id_producto']}").json()["stock"] == -2

    # Detalle de venta
    detail = api_client.get(f"/api/v1/sales/{venta_id}")
    assert detail.status_code == 200
    d_body = detail.json()
    assert d_body["total_str"] == "$521,00"
    assert len(d_body["items"]) == 2

    # Consultas por día y por mes
    by_day = api_client.get("/api/v1/sales", params={"day": "2026-10-31"})
    assert by_day.status_code == 200
    assert len(by_day.json()) == 1
    assert by_day.json()[0]["venta_id"] == venta_id

    by_month = api_client.get("/api/v1/sales", params={"year": 2026, "month": 10})
    assert by_month.status_code == 200
    assert len(by_month.json()) == 1

    # Venta inexistente -> 404
    assert api_client.get("/api/v1/sales/99999").status_code == 404

    # Producto inexistente en venta -> 404
    missing_prod = api_client.post(
        "/api/v1/sales",
        json={"items": [{"product_id": 99999, "amount": 1}]},
    )
    assert missing_prod.status_code == 404
