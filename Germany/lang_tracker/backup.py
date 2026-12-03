"""Backup nhất quán bằng SQLite backup API, giữ số bản theo config."""
from contextlib import closing
import os
import sqlite3
from .db import connect
from .utils import inside


def backup(root,config,today):
    folder=inside(root,'data','backups')
    folder.mkdir(parents=True,exist_ok=True)
    path=inside(root,'data','backups',f'tracker-{today.isoformat()}.db')
    if not path.exists():
        temp=inside(root,'data','backups',path.name+'.tmp')
        try:
            with closing(connect(root)) as source,closing(sqlite3.connect(temp)) as target:
                source.backup(target)
                if target.execute('PRAGMA integrity_check').fetchone()[0]!='ok':
                    raise sqlite3.DatabaseError('Bản sao chưa vượt kiểm tra toàn vẹn.')
            os.replace(temp,path)
        finally:
            temp.unlink(missing_ok=True)
    keep=max(1,config['system']['backup_keep'])
    for old in sorted(folder.glob('tracker-????-??-??.db'))[:-keep]:
        inside(root,old).unlink()
    with closing(connect(root)) as con,con:
        con.execute('INSERT OR REPLACE INTO meta(key,value) VALUES ("last_backup",?)',(today.isoformat(),))
    return path
