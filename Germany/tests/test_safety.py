from datetime import date
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import sys
import pytest


def test_full_flow_writes_stay_inside_root(tmp_path):
    from lang_tracker.cli import initialize
    from lang_tracker.inbox import ingest
    from lang_tracker.config import load_config
    from lang_tracker.db import connect
    from lang_tracker.modules import classes,refresh
    from lang_tracker.reports import plan,report
    from lang_tracker.export_excel import export_all
    from lang_tracker.backup import backup
    root=(tmp_path/'Germany').resolve()
    violations=[]
    active=[True]
    writes=[]
    def audit(event,args):
        if not active[0]:
            return
        paths=[]
        if event=='open':
            path,mode,flags=args
            if (mode and any(c in mode for c in 'wax+')) or flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT):
                paths=[path]
        elif event=='sqlite3.connect':
            paths=[args[0]]
        elif event in ('os.rename','os.replace'):
            paths=list(args[:2])
        elif event in ('os.mkdir','os.remove','os.rmdir'):
            paths=[args[0]]
        for path in paths:
            if isinstance(path,(str,bytes,os.PathLike)) and str(path)!=':memory:':
                p=Path(os.fsdecode(path)).resolve()
                writes.append(p)
                if not p.is_relative_to(root):
                    violations.append(str(p))
    # Nạp thư viện trước audit để không tính cache của Python/thư viện bên ngoài chương trình.
    import openpyxl,yaml
    sys.addaudithook(audit)
    try:
        initialize(root)
        text=(Path(__file__).parent/'fixtures/all_tags.txt').read_text(encoding='utf-8')
        (root/'inbox.txt').write_text(text,encoding='utf-8')
        result=ingest(root,date(2026,11,28))
        assert len(result['errors'])==3
        assert set(result['added'])=={'ERR','PASS','WRITE','ISSUE','VOCAB','VTEST','READ','EXERCISE','LISTEN','SPEAK','TEST'}
        cfg=load_config(root)
        with closing(connect(root)) as con:
            with con:
                refresh(con,cfg,date(2026,11,28))
            for cls in classes().values():
                assert len(cls(con,cfg,date(2026,11,28)).save_state().split())<350
            assert len(plan(con,cfg,date(2026,11,28)).split())<600
            assert len(report(con,cfg,date(2026,11,28),'2026-11').split())<600
        export_all(root,cfg)
        backup(root,cfg,date(2026,11,28))
    finally:
        active[0]=False
    assert writes
    assert violations==[]


def test_archive_failure_retry_does_not_lose_or_duplicate_rows(tmp_path,monkeypatch):
    from lang_tracker.cli import initialize
    import lang_tracker.inbox as inbox
    root=tmp_path/'Germany'
    initialize(root)
    text='ERR | grammar | G-CASE-DAT | a | b | c | 1\n'
    (root/'inbox.txt').write_text(text,encoding='utf-8')
    real=inbox.atomic_write
    def fail_archive(path,text):
        if 'inbox_archive' in str(path):
            raise OSError('hết đĩa')
        return real(path,text)
    monkeypatch.setattr(inbox,'atomic_write',fail_archive)
    with pytest.raises(OSError):
        inbox.ingest(root,date(2026,11,28))
    assert (root/'inbox.txt').read_text(encoding='utf-8')==text
    monkeypatch.setattr(inbox,'atomic_write',real)
    assert inbox.ingest(root,date(2026,11,29))['duplicates']==1
    with sqlite3.connect(root/'data/tracker.db') as con:
        assert con.execute('select count(*) from errors').fetchone()[0]==1


def test_level_change_recovers_after_config_write_failure(tmp_path,monkeypatch):
    from lang_tracker.cli import initialize
    import lang_tracker.levels as levels
    from lang_tracker.config import load_config
    root=tmp_path/'Germany'
    initialize(root)
    real=levels.atomic_write
    def fail_config(path,text):
        if str(path).endswith('config.yaml'):
            raise PermissionError('khóa')
        return real(path,text)
    monkeypatch.setattr(levels,'atomic_write',fail_config)
    with pytest.raises(PermissionError):
        levels.change_level(root,'reading',date(2026,11,28),test_passed=True,confirmed=True)
    monkeypatch.setattr(levels,'atomic_write',real)
    levels.recover_level_change(root)
    assert load_config(root)['levels']['reading']=='A2'
    with sqlite3.connect(root/'data/tracker.db') as con:
        assert con.execute('select count(*) from level_history').fetchone()[0]==1


def test_writing_errors_use_writing_date_when_grammar_level_differs(tmp_path):
    from lang_tracker.cli import initialize
    from lang_tracker.config import load_config
    from lang_tracker.inbox import ingest
    from lang_tracker.db import connect
    from lang_tracker.utils import atomic_write
    import yaml
    root=tmp_path/'Germany'
    initialize(root)
    cfg=load_config(root)
    cfg['levels']['writing']='B1'
    atomic_write(root/'config.yaml',yaml.safe_dump(cfg,allow_unicode=True))
    (root/'inbox.txt').write_text('WRITE | 100 | 5 | 20 | grammar=3 | grammar | same\nERR | grammar | G-CASE-DAT | a | b | c | 1\n',encoding='utf-8')
    ingest(root,date(2026,11,28))
    with closing(connect(root)) as con:
        assert con.execute('select errors_count from writing_sessions').fetchone()[0]==1
