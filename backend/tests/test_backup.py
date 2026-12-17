"""Backup and a tested restore (workflow §14): a restored data folder serves the same account, project and document."""
import io
import tarfile

import pytest

import backup
from app import db as dbm
from conftest import signup
from test_api import project, upload


def test_backup_then_restore_brings_back_the_account_project_and_document(client, fake, tmp_path):
    signup(client)
    pid = project(client)
    doc = upload(client, pid).json()
    assert client.get(f"/api/v1/documents/{doc['id']}").json()["status"] == "ready"
    src = tmp_path  # the fixture's DATA_DIR: t.db plus uploads/

    buf = io.BytesIO()
    assert backup.create(src, buf) >= 2
    buf.seek(0)
    dest = tmp_path.parent / (tmp_path.name + "-restored")
    backup.restore(dest, buf)

    dbm.init(f"sqlite:///{dest / 't.db'}")  # the app now reads only the restored copy
    r = client.post("/api/v1/auth/login", json={"email": "a@x.com", "password": "password123"})
    assert r.status_code == 200, r.text
    docs = client.get(f"/api/v1/projects/{pid}/documents").json()["items"]
    assert [d["id"] for d in docs] == [doc["id"]]
    assert sorted(p.name for p in (dest / "uploads").iterdir()) == sorted(p.name for p in (src / "uploads").iterdir())


def test_restore_refuses_a_non_empty_folder_and_path_escapes(tmp_path):
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "keep.txt").write_text("x")
    buf = io.BytesIO()
    backup.create(tmp_path / "data", buf)
    with pytest.raises(SystemExit, match="not empty"):
        backup.restore(tmp_path / "data", io.BytesIO(buf.getvalue()))

    evil = io.BytesIO()
    with tarfile.open(fileobj=evil, mode="w:gz") as tar:
        info = tarfile.TarInfo("../escaped.txt"); info.size = 1
        tar.addfile(info, io.BytesIO(b"x"))
    evil.seek(0)
    with pytest.raises(Exception):
        backup.restore(tmp_path / "empty", evil)
    assert not (tmp_path / "escaped.txt").exists()
