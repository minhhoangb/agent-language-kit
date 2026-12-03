"""Sao lưu SQLite bằng backup API, giữ các bản theo ngày."""
import os
import sqlite3
import tempfile
from .utils import safe_path

def backup(db,cfg,today,automatic=False):
    destination=safe_path(cfg,'data/backups',f'tracker-{today}.db')
    if automatic and destination.exists():
        return destination
    destination.parent.mkdir(parents=True,exist_ok=True)
    fd,temp=tempfile.mkstemp(prefix='.backup-',suffix='.db',dir=destination.parent)
    os.close(fd)
    try:
        target=sqlite3.connect(temp)
        try:
            db.backup(target)
            if target.execute('PRAGMA integrity_check').fetchone()[0]!='ok':
                raise sqlite3.DatabaseError('Bản sao không vượt kiểm tra toàn vẹn.')
        finally:
            target.close()
        os.replace(temp,destination)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)
    for old in sorted(destination.parent.glob('tracker-????-??-??.db'),reverse=True)[cfg['backup_keep']:]:
        safe_path(cfg,old).unlink()
    with db:
        db.execute("INSERT OR REPLACE INTO meta(key,value) VALUES('last_backup',?)",(str(today),))
    return destination
