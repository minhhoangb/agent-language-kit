"""Sao lưu bằng SQLite backup API, không copy DB đang ghi."""
import os
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path
from .coordination import coordinated


@coordinated
def backup(cfg, db, today, force=False):
    folder = Path(cfg['root']) / 'data/backups'
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f'english-{today.isoformat()}.db'
    if target.exists() and not force:
        return target
    if db.in_transaction:
        raise ValueError('Cần hoàn tất transaction trước khi sao lưu.')
    fd, name = tempfile.mkstemp(dir=folder, suffix='.tmp')
    os.close(fd)
    try:
        with closing(sqlite3.connect(name)) as destination:
            db.backup(destination)
        os.replace(name, target)
        with db:
            db.execute("INSERT INTO meta(key,value) VALUES('last_backup',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (today.isoformat(),))
        files = sorted(folder.glob('english-????-??-??.db'))
        for old in files[:-cfg['system']['backup_keep']]: old.unlink()
    finally:
        Path(name).unlink(missing_ok=True)
    return target
