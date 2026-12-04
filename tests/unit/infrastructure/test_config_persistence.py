from pathlib import Path
import pytest

from app.infrastructure.config.config_files_persistance import (
    ConfigFilesPersistence,
    load_client_defaults,
    load_dotenv_if_present,
)


@pytest.mark.unit
def test_config_first_run_and_persist_db_url(tmp_path, monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    cfg = ConfigFilesPersistence(base_dir=tmp_path)

    assert cfg.is_first_time_running() is True
    assert cfg.obtener_tema() == "journal_1"
    assert cfg.get_ruta_bdd() == ""

    cfg.set_new_bbd_route_in_config("postgresql+psycopg://user:pass@localhost:5432/farma")
    assert cfg.is_first_time_running() is False
    assert cfg.get_ruta_bdd() == "postgresql+psycopg://user:pass@localhost:5432/farma"

    cfg.cambiar_tema_config("darkly")
    assert cfg.obtener_tema() == "darkly"
    assert cfg.get_ruta_bdd() == "postgresql+psycopg://user:pass@localhost:5432/farma"


@pytest.mark.unit
def test_config_migrates_legacy_txt_file(tmp_path, monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    legacy = tmp_path / "config.txt"
    legacy.write_text("darkly\npostgresql+psycopg://u:p@127.0.0.1:5432/db\n", encoding="utf-8")

    cfg = ConfigFilesPersistence(base_dir=tmp_path)

    assert cfg.is_first_time_running() is False
    assert cfg.obtener_tema() == "darkly"
    assert cfg.get_ruta_bdd() == "postgresql+psycopg://u:p@127.0.0.1:5432/db"
    assert (tmp_path / "config.json").exists()


@pytest.mark.unit
def test_config_env_var_overrides_database_url(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "sqlite:///env_override.db")
    cfg = ConfigFilesPersistence(base_dir=tmp_path)

    assert cfg.is_first_time_running() is False
    assert cfg.get_ruta_bdd() == "sqlite:///env_override.db"


@pytest.mark.unit
def test_icon_path_resolves_to_existing_file():
    icon = Path(ConfigFilesPersistence.encontrar_ruta_icono())
    assert icon.name == "program_icon.png"
    assert icon.exists()


@pytest.mark.unit
def test_load_dotenv_and_client_defaults(tmp_path, monkeypatch):
    monkeypatch.delenv("TEST_FARMA_VAR", raising=False)
    monkeypatch.setenv("EXISTING_FARMA_VAR", "keep_me")

    env_file = tmp_path / ".env"
    env_file.write_text(
        '# comentario\nTEST_FARMA_VAR="valor_desde_env"\nEXISTING_FARMA_VAR=override\n',
        encoding="utf-8",
    )

    loaded = load_dotenv_if_present([tmp_path])
    assert loaded == env_file
    assert (tmp_path / ".env").exists()
    import os

    assert os.getenv("TEST_FARMA_VAR") == "valor_desde_env"
    assert os.getenv("EXISTING_FARMA_VAR") == "keep_me"

    defaults_file = tmp_path / "client_defaults.json"
    defaults_file.write_text(
        '{"pg_host": "192.168.1.100", "pg_port": "5432", "pg_db": "farmacia"}',
        encoding="utf-8",
    )
    defaults = load_client_defaults([tmp_path])
    assert defaults["pg_host"] == "192.168.1.100"
    assert defaults["pg_port"] == "5432"


@pytest.mark.unit
def test_windows_localappdata_migration(tmp_path, monkeypatch):
    fake_home = tmp_path / "home"
    legacy_dir = fake_home / "Documents" / "catalogo"
    legacy_dir.mkdir(parents=True)
    (legacy_dir / "config.json").write_text(
        '{"theme": "darkly", "database_url": "postgresql+psycopg://u:p@192.168.1.100:5432/farmacia"}',
        encoding="utf-8",
    )

    local_app = tmp_path / "LocalAppData"
    monkeypatch.delenv("APP_FARMACIA_CONFIG_DIR", raising=False)
    monkeypatch.setenv("LOCALAPPDATA", str(local_app))
    monkeypatch.setattr("sys.platform", "win32")
    monkeypatch.setattr("os.path.expanduser", lambda _p: str(fake_home))

    resolved = Path(ConfigFilesPersistence.get_ruta_documents())
    assert resolved == local_app / "APP_FARMACIA"
    assert (resolved / "config.json").exists()
