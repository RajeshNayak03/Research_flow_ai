"""Back up and restore the app's data folder (workflow §14: "Backup, restore and deletion workflows require tests").

    python backup.py create backup.tar.gz        # safe while the app runs
    python backup.py restore backup.tar.gz       # stop the app first; refuses a non-empty data folder
    python backup.py restore backup.tar.gz --force

In Docker (see README "Backups"), mount a host folder at /backup:
    docker compose run --rm --no-deps -v ${PWD}:/backup backend python backup.py create /backup/backup.tar.gz
"-" reads/writes stdin/stdout (not from Windows PowerShell 5, whose ">" corrupts binary output).

The data folder (DATA_DIR) holds the SQLite database, uploads, datasets, the embedded Qdrant index and research
checkpoints. Every SQLite file is copied with SQLite's online backup, so a backup taken during a write is still
consistent. With DATABASE_URL set to PostgreSQL the database is not in this folder: see README "Backups".
"""
import argparse
import os
import shutil
import sqlite3
import sys
import tarfile
import tempfile
from pathlib import Path

SQLITE_MAGIC = b"SQLite format 3\x00"
SKIP_SUFFIXES = ("-wal", "-shm", "-journal")  # folded into the main file by the online backup


def data_dir() -> Path:
    return Path(os.getenv("DATA_DIR", str(Path(__file__).resolve().parent / "data")))


def _is_sqlite(p: Path) -> bool:
    with open(p, "rb") as f:
        return f.read(16) == SQLITE_MAGIC


def create(src: Path, out) -> int:
    """Write a .tar.gz of src to the binary stream out. Returns the number of files."""
    n = 0
    with tempfile.TemporaryDirectory() as tmp, tarfile.open(fileobj=out, mode="w|gz") as tar:
        for p in sorted(src.rglob("*")):
            if not p.is_file() or p.name.endswith(SKIP_SUFFIXES) or p.name.endswith(".lock"):
                continue
            rel = p.relative_to(src).as_posix()
            if _is_sqlite(p):
                copy = Path(tmp) / "copy.db"
                s, d = sqlite3.connect(f"file:{p}?mode=ro", uri=True), sqlite3.connect(copy)
                try:
                    s.backup(d)
                finally:
                    s.close(), d.close()
                tar.add(copy, arcname=rel)
                copy.unlink()
            else:
                tar.add(p, arcname=rel)
            n += 1
    return n


def restore(dest: Path, inp, force: bool = False) -> int:
    if dest.exists() and any(dest.iterdir()) and not force:
        raise SystemExit(f"{dest} is not empty. Stop the app, then rerun with --force to replace it.")
    if dest.exists() and force:
        for child in dest.iterdir():  # keep the folder itself: in Docker it is a volume mount point
            shutil.rmtree(child) if child.is_dir() else child.unlink()
    dest.mkdir(parents=True, exist_ok=True)
    n = 0
    with tarfile.open(fileobj=inp, mode="r|gz") as tar:
        for m in tar:
            if not (m.isfile() or m.isdir()):
                raise SystemExit(f"Refusing {m.name}: backups only contain files and folders.")
            tar.extract(m, dest, filter="data")  # "data" filter rejects absolute paths and ../ escapes
            n += m.isfile()
    return n


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("action", choices=["create", "restore"])
    ap.add_argument("file", help='backup file, or "-" for stdout/stdin')
    ap.add_argument("--force", action="store_true", help="restore over a non-empty data folder")
    a = ap.parse_args(argv)
    d = data_dir()
    if a.action == "create":
        if not d.is_dir():
            raise SystemExit(f"No data folder at {d}.")
        out = sys.stdout.buffer if a.file == "-" else open(a.file, "wb")
        with out:
            n = create(d, out)
    else:
        inp = sys.stdin.buffer if a.file == "-" else open(a.file, "rb")
        with inp:
            n = restore(d, inp, a.force)
    print(f"{a.action}: {n} files ({d})", file=sys.stderr)


if __name__ == "__main__":
    main()
