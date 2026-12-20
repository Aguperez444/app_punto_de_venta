from __future__ import annotations

from datetime import datetime
import pytest
from fastapi.testclient import TestClient

from app.infrastructure.config.auth_service import AuthService
from app.infrastructure.config.config_files_persistance import ConfigFilesPersistence
from app.infrastructure.di.container import AppContainer
from app.infrastructure.ui.fastapi.dependencies import get_uow_factory
from app.infrastructure.ui.fastapi.main import create_app

pytestmark = pytest.mark.integration


@pytest.fixture()
def api_client(uow_factory_integration, tmp_path, monkeypatch):
    monkeypatch.delenv("API_KEY", raising=False)
    container = AppContainer(
        config=ConfigFilesPersistence(base_dir=tmp_path),
        auth_service=AuthService(credentials_path=tmp_path / "auth.json"),
    )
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

    # Filtro por fecha de modificación de precio en GET y POST bulk
    got_p = api_client.get(f"/api/v1/products/{pid}").json()
    assert got_p["fecha_modificacion_precio"] is not None

    past_list = api_client.get(
        "/api/v1/products", params={"price_updated_before": "2020-01-01T00:00:00"}
    )
    assert past_list.status_code == 200
    assert past_list.json()["total"] == 0

    future_bulk = api_client.post(
        "/api/v1/products/prices/bulk",
        json={
            "apply_to_all": True,
            "percent": "10",
            "price_updated_before": "2099-01-01T00:00:00",
        },
    )
    assert future_bulk.status_code == 200
    assert "1 producto(s)" in future_bulk.json()["message"]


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


def test_stale_and_movement_products_endpoints(api_client: TestClient):
    p_never = api_client.post(
        "/api/v1/products",
        json={"nombre": "Polvo Antiguo", "codigo": "PA1", "precio": "50,00", "stock": 12},
    ).json()
    p_old = api_client.post(
        "/api/v1/products",
        json={"nombre": "Loción Vieja", "codigo": "LV1", "precio": "90,00", "stock": 4},
    ).json()
    p_fresh = api_client.post(
        "/api/v1/products",
        json={"nombre": "Paracetamol Hoy", "codigo": "PH1", "precio": "120,00", "stock": 10},
    ).json()

    assert p_never["fecha_creacion"] is not None

    # Venta antigua (> 1 año atrás) y venta reciente (hoy)
    api_client.post(
        "/api/v1/sales",
        json={
            "date": "2024-01-15T10:00:00",
            "items": [{"product_id": p_old["id_producto"], "amount": 1}],
        },
    )
    api_client.post(
        "/api/v1/sales",
        json={
            "date": datetime.now().isoformat(),
            "items": [{"product_id": p_fresh["id_producto"], "amount": 5}],
        },
    )

    # Con min_age_days=90 (default) ignora productos recién creados hoy
    res_grace = api_client.get("/api/v1/products/stale", params={"inactive_days": 180})
    assert res_grace.status_code == 200
    assert res_grace.json() == []

    # Con min_age_days=0 devuelve p_never y p_old
    res = api_client.get(
        "/api/v1/products/stale", params={"inactive_days": 180, "min_age_days": 0}
    )
    assert res.status_code == 200
    body = res.json()
    assert [item["id_producto"] for item in body] == [
        p_never["id_producto"],
        p_old["id_producto"],
    ]
    assert body[0]["ultima_venta_str"] == "Nunca vendido"
    assert body[1]["dias_sin_venta"] >= 180

    # exclude_never_sold=true -> solo p_old
    no_never = api_client.get(
        "/api/v1/products/stale",
        params={"inactive_days": 180, "exclude_never_sold": True, "min_age_days": 0},
    )
    assert no_never.status_code == 200
    assert [item["id_producto"] for item in no_never.json()] == [p_old["id_producto"]]

    never_res = api_client.get(
        "/api/v1/products/stale", params={"only_never_sold": True, "min_age_days": 0}
    )
    assert never_res.status_code == 200
    assert [item["id_producto"] for item in never_res.json()] == [p_never["id_producto"]]

    # Reporte de poco movimiento (min_age_days=0 para probar los recién creados)
    slow_res = api_client.get(
        "/api/v1/products/movement/slow",
        params={"days": 90, "min_age_days": 0, "only_with_stock": True, "max_units": 2},
    )
    assert slow_res.status_code == 200
    assert [item["id_producto"] for item in slow_res.json()] == [
        p_never["id_producto"],
        p_old["id_producto"],
    ]

    # Reporte de mucho movimiento
    fast_res = api_client.get(
        "/api/v1/products/movement/fast", params={"days": 30, "min_units": 1}
    )
    assert fast_res.status_code == 200
    assert len(fast_res.json()) == 1
    assert fast_res.json()[0]["id_producto"] == p_fresh["id_producto"]
    assert fast_res.json()[0]["unidades_vendidas"] == 5


def test_admin_auth_and_bulk_operations_endpoints(api_client: TestClient):
    # Auth status -> no configurada inicialmente
    st = api_client.get("/api/v1/auth/status")
    assert st.status_code == 200
    assert st.json()["configured"] is False

    # Configurar contraseña inicial
    setup = api_client.post("/api/v1/auth/change", json={"new_password": "farma2026"})
    assert setup.status_code == 200
    assert api_client.get("/api/v1/auth/status").json()["configured"] is True

    # Verificar correcta e incorrecta
    assert api_client.post("/api/v1/auth/verify", json={"password": "mal"}).json()["valid"] is False
    assert api_client.post("/api/v1/auth/verify", json={"password": "farma2026"}).json()["valid"] is True

    # Cambiar contraseña
    ch = api_client.post(
        "/api/v1/auth/change",
        json={"current_password": "farma2026", "new_password": "nuevaClave99"},
    )
    assert ch.status_code == 200
    assert api_client.post("/api/v1/auth/verify", json={"password": "nuevaClave99"}).json()["valid"] is True

    # Operaciones bulk de stock, baja y reactivación
    p1 = api_client.post(
        "/api/v1/products",
        json={"nombre": "Crema A", "codigo": "CA1", "precio": "100,00", "stock": 5},
    ).json()
    p2 = api_client.post(
        "/api/v1/products",
        json={"nombre": "Crema B", "codigo": "CB1", "precio": "200,00", "stock": 2},
    ).json()

    bs = api_client.post(
        "/api/v1/products/stock/bulk",
        json={"product_ids": [p1["id_producto"], p2["id_producto"]], "mode": "subtract", "quantity": 4},
    )
    assert bs.status_code == 200
    assert bs.json()["affected"] == 2
    assert api_client.get(f"/api/v1/products/{p2['id_producto']}").json()["stock"] == -2

    bd = api_client.post(
        "/api/v1/products/deactivate/bulk",
        json={"product_ids": [p1["id_producto"], p2["id_producto"]]},
    )
    assert bd.status_code == 200
    assert bd.json()["affected"] == 2
    assert api_client.get("/api/v1/products").json()["total"] == 0

    br = api_client.post(
        "/api/v1/products/restore/bulk",
        json={"product_ids": [p1["id_producto"]]},
    )
    assert br.status_code == 200
    assert br.json()["affected"] == 1
    assert api_client.get("/api/v1/products").json()["total"] == 1



