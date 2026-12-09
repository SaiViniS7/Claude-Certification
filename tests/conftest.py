import pytest

from core import config, db


@pytest.fixture()
def data_dir(tmp_path, monkeypatch):
    """Point the app's data directory at a temp folder so tests never touch real progress."""
    monkeypatch.setenv("CLAUDE_ACADEMY_DATA_DIR", str(tmp_path))
    return tmp_path


@pytest.fixture()
def conn(data_dir):
    db.init_db()
    connection = db.connect()
    yield connection
    connection.close()


@pytest.fixture()
def settings(data_dir):
    return config.load_settings()
