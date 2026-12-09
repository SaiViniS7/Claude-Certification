import json
import zipfile
import io

from core import db


def test_init_is_idempotent(data_dir):
    first = db.init_db()
    second = db.init_db()
    assert first == ["001_initial.sql"]
    assert second == []


def test_all_user_tables_exist(conn):
    names = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert set(db.USER_TABLES) <= names
    assert "schema_version" in names


def test_profile_created_once(data_dir):
    db.init_db()
    db.init_db()
    with db.get_conn() as c:
        assert c.execute("SELECT COUNT(*) FROM user_profile").fetchone()[0] == 1


def test_new_migration_applies_without_losing_data(data_dir, tmp_path):
    db.init_db()
    with db.get_conn() as c:
        c.execute("INSERT INTO bookmarks (question_id, created_at) VALUES ('D1-Q001', 'now')")
    mig_dir = tmp_path / "migs"
    mig_dir.mkdir()
    (mig_dir / "001_initial.sql").write_text("-- already applied", encoding="utf-8")
    (mig_dir / "002_add_col.sql").write_text("ALTER TABLE bookmarks ADD COLUMN note TEXT;", encoding="utf-8")
    with db.get_conn() as c:
        applied = db.migrate(c, mig_dir)
        assert applied == ["002_add_col.sql"]
        row = c.execute("SELECT question_id, note FROM bookmarks").fetchone()
        assert row["question_id"] == "D1-Q001" and row["note"] is None


def test_get_conn_rolls_back_on_error(conn):
    try:
        with db.get_conn() as c:
            c.execute("INSERT INTO bookmarks (question_id, created_at) VALUES ('X', 'now')")
            raise RuntimeError("boom")
    except RuntimeError:
        pass
    assert conn.execute("SELECT COUNT(*) FROM bookmarks").fetchone()[0] == 0


def test_export_and_reset(conn):
    conn.execute("INSERT INTO xp_events (source, amount, ts) VALUES ('test', 10, 'now')")
    conn.commit()
    payload = json.loads(db.export_json())
    assert payload["tables"]["xp_events"][0]["amount"] == 10
    with zipfile.ZipFile(io.BytesIO(db.export_csv_zip())) as archive:
        assert "xp_events.csv" in archive.namelist()
        assert "test" in archive.read("xp_events.csv").decode()
    db.reset_progress()
    assert conn.execute("SELECT COUNT(*) FROM xp_events").fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM user_profile").fetchone()[0] == 1
