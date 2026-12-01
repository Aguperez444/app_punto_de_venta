# Catálogo de Productos – Gestión de inventario y ventas (Hexagonal + Tkinter + FastAPI + SQLAlchemy 2.0)

Aplicación integral de gestión de catálogo, stock, precios y ventas para farmacia/mostrador. Construida en Python con **Arquitectura Hexagonal (Ports & Adapters)** estricta, ofreciendo dos adaptadores de entrada sobre los mismos casos de uso: **aplicación de escritorio (Tkinter/ttkbootstrap)** y **API REST (FastAPI + OpenAPI)**.

---

## Tecnologías y librerías

- Lenguaje: **Python 3.13**
- UI Escritorio: **Tkinter** + **ttkbootstrap** + **tkrouter** (SPA con navegación completa por teclado y temas claro/oscuro)
- API REST: **FastAPI** + **Uvicorn** + **Pydantic v2** (OpenAPI/Swagger automático + autenticación por `X-API-Key`)
- ORM/DB: **SQLAlchemy 2.0** + **PostgreSQL (`psycopg`)** / **SQLite** + **Alembic** (migraciones automáticas al iniciar)
- Patrones: **Arquitectura Hexagonal**, Unit of Work con commit explícito, Repositorios, Composition Root (`AppContainer`), DTOs, Value Objects inmutables
- Calidad y CI/CD: **pytest**, pytest-cov, **Ruff**, **Mypy**, **GitHub Actions**, **Docker / Docker Compose**, **PyInstaller**

---

## Funcionalidades principales

- **Gestión de productos**
  - Alta, edición y baja lógica (archivo y reactivación preservando integridad referencial de ventas históricas)
  - Búsqueda con debounce (250 ms), orden alfabético, búsqueda por código de barras y paginación
  - Edición individual y masiva de precios con porcentajes predefinidos o **porcentaje personalizado** con vista previa
  - Ajuste de stock en 3 modos (**Sumar**, **Restar**, **Fijar exacto**) y listado de productos sin stock / con stock negativo
  - **Regla de negocio de stock negativo:** se permite vender productos incluso sin stock cargado (quedando negativo con aviso informativo en pantalla) para no frenar la atención en mostrador
- **Gestión de ventas y carrito inteligente**
  - **Venta rápida (1 producto):** con el carrito vacío, presionar `Enter` registra la venta directa sin pasos extra
  - **Carrito multi-producto:** al añadir un producto al carrito, `Enter` cambia automáticamente a *"Añadir al carrito"* hasta finalizar o vaciar (`F2` abre el checkout)
  - Registro atómico multi-ítem con precisión decimal (`ROUND_HALF_UP`), detalle completo por venta, navegación día/mes con flechas `←`/`→` y **exportación a CSV** compatible con Excel
- **API REST (`/api/v1`)**
  - `GET /api/v1/health` — Estado del servicio y conectividad de base de datos
  - `GET/POST /api/v1/products`, `GET/PUT/DELETE /api/v1/products/{id}`, `POST /api/v1/products/{id}/restore`, `GET /api/v1/products/barcode/{barcode}`
  - `PATCH /api/v1/products/{id}/stock` (`add` / `subtract` / `set`) y `POST /api/v1/products/prices/bulk`
  - `GET/POST /api/v1/sales` (consultas por `day`, `year`/`month` o rango; registro multi-ítem) y `GET /api/v1/sales/{id}`
  - Documentación interactiva en `/docs` (Swagger UI) y `/redoc`
- **Seguridad, configuración y observabilidad**
  - Contraseña administrativa protegida con `hashlib.scrypt` + salt aleatorio; protección opcional de API con header `X-API-Key` (`API_KEY`)
  - Configuración en `config.json` (con migración automática desde `config.txt`), soporte para `DATABASE_URL` por variable de entorno y logging rotativo en `catalogo/logs/app.log`

---

## Arquitectura (Hexagonal / Ports & Adapters)

- **Domain (`app/domain/`)**: 100% puro, sin dependencias externas. Entidades (`Producto`, `Venta`, `DetalleVenta`), Value Objects inmutables (`Precio`, `Stock`) y jerarquía `DomainValidationError`.
- **Application (`app/application/`)**: Casos de uso (`AddProduct`, `EditProductInfo`, `DeleteProduct`, `RestoreProduct`, `EditStock`, `UpdatePrice`, `RegisterSale`, `QueryProducts`, `QuerySales`), servicio `SaleCart`, DTOs (`ProductDTO`, `SaleSummaryDTO`, `SaleDetailDTO`) y puertos (`IProductoRepository`, `ISaleRepository`, `IUnitOfWork`, `IClock`).
- **Infrastructure (`app/infrastructure/`)**:
  - `database/sqlalchemy/`: modelos ORM (`Numeric(12, 2)`, índices, `activo`), mappers, repositorios SQLAlchemy 2.0, `SqlAlchemyUnitOfWork`, `engine_factory` multidialecto y `migrations_runner`.
  - `config/`: `ConfigFilesPersistence`, `AuthService` (`scrypt`) y `logging_config`.
  - `di/`: `AppContainer` (Composition Root con inicialización perezosa).
  - `export/`: `CsvExporter` (`utf-8-sig`).
  - `ui/tkinter/`: aplicación de escritorio SPA.
  - `ui/fastapi/`: adaptador REST con FastAPI y Pydantic v2.
- **Runners (`app/runners/`)**: `Programa_catalogo.py` (escritorio) y `run_api.py` (servidor REST).

---

## Instalación y ejecución

### 1. Entorno local

```bash
pip install -r requirements.txt
# Para desarrollo (tests, Ruff, Mypy):
pip install -r requirements-dev.txt
```

**Aplicación de escritorio:**
```bash
python -m app.runners.Programa_catalogo
```

**API REST (FastAPI):**
```bash
DATABASE_URL="sqlite:///demo_farmacia.db" python -m app.runners.run_api
# Documentación Swagger en http://localhost:8000/docs
```

**Cargar datos de demostración (idempotente):**
```bash
python scripts/seed_db.py --db-url "sqlite:///demo_farmacia.db"
```

### 2. Docker Compose (PostgreSQL 16 + FastAPI)

```bash
cp .env.example .env
docker compose up --build
```

### 3. Instalación en Red Local Windows 10/11 (4 PCs) y Empaquetado (PyInstaller + Inno Setup)

Para instalar en un comercio con **PC Principal (PostgreSQL 16 + FastAPI)** y **PCs Cliente (Tkinter)** en Windows 10/11, seguí la guía paso a paso en [`docs/INSTALACION_WINDOWS_LAN.md`](docs/INSTALACION_WINDOWS_LAN.md).

Compilación local de ejecutables (en Windows):
```bash
pip install pyinstaller
python scripts/build_desktop.py --target all
# Genera dist/APP_FARMACIA/ (cliente) y dist/APP_FARMACIA_API/ (servidor REST)
```
También podés generar los `.exe` y el instalador `Setup_APP_FARMACIA_*.exe` automáticamente desde GitHub Actions con el workflow **Build Windows Binaries & Installer** (`.github/workflows/build-windows.yml`).

---

## Calidad, Migraciones y Testing

```bash
# Linting y chequeo de tipos
ruff check app tests scripts
mypy app/domain app/application app/infrastructure/ui/fastapi

# Migraciones Alembic
DATABASE_URL="sqlite:///productos.db" alembic upgrade head

# Suite completa de tests con cobertura
pytest
```
