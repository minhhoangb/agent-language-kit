import sys
import os
from pathlib import Path
from datetime import date
import pytest

def test_all_writes_stay_inside_language_root(tmp_path):
    from lang_tracker.cli import initialize
    from lang_tracker.config import load_config
    from lang_tracker.db import connect
    from lang_tracker.inbox import ingest
    from lang_tracker.modules import MODULES
    from lang_tracker.reports import make_plan,make_report
    from lang_tracker.export_excel import export_all
    from lang_tracker.backup import backup
    # Audithook không thể gỡ, nên chỉ bật trong khối kiểm tra này.
    active=[True]
    violations=[]
    writes=[]
    def check_path(path):
        if isinstance(path,(str,bytes,os.PathLike)):
            path=Path(os.fsdecode(path)).resolve()
            writes.append(path)
            if not path.is_relative_to(tmp_path.resolve()):
                violations.append(str(path))
    def audit(event,args):
        if not active[0]:
            return
        if event=='open':
            path,mode,flags=args
            if (isinstance(mode,str) and any(c in mode for c in 'wax+')) or (isinstance(flags,int) and flags&(os.O_WRONLY|os.O_RDWR|os.O_CREAT)):
                check_path(path)
        elif event in {'os.mkdir','os.remove','sqlite3.connect'}:
            check_path(args[0])
        elif event=='os.rename':
            check_path(args[0]); check_path(args[1])
    sys.addaudithook(audit)
    db=None
    try:
        initialize(tmp_path)
        cfg=load_config(tmp_path)
        db=connect(cfg)
        p=tmp_path/'inbox.txt'
        p.write_text('@date 2026-11-01\nVOCAB | el niño | noun | cậu bé | El niño está aquí. | A1 | reading | el niño (m)\nREAD | Mañana | A1 | 20 | 2 | main=1/1 | árbol',encoding='utf-8')
        ingest(cfg,db,date(2026,11,28))
        for module in MODULES.values():
            module(db,cfg,date(2026,11,28)).write_state()
        db.commit()
        make_plan(db,cfg,date(2026,11,28))
        make_report(db,cfg,'2026-11',date(2026,11,28))
        export_all(db,cfg)
        backup(db,cfg,date(2026,11,28))
    finally:
        if db: db.close()
        active[0]=False
    assert writes
    assert violations==[]

def test_archive_failure_rolls_back_batch(app,monkeypatch):
    from lang_tracker import inbox
    cfg,db=app
    p=cfg['_root']/'inbox.txt'
    original='SPEAK | Familia | 5 | 3 | 3 | 3'
    p.write_text(original,encoding='utf-8')
    write=inbox.atomic_write
    def fail_archive(path,text):
        if path.parent.name=='inbox_archive':
            raise PermissionError('disk test')
        write(path,text)
    monkeypatch.setattr(inbox,'atomic_write',fail_archive)
    with pytest.raises(PermissionError): inbox.ingest(cfg,db,date(2026,11,28))
    assert db.execute('select count(*) from speaking_log').fetchone()[0]==0
    assert p.read_text(encoding='utf-8')==original

def test_prune_failure_can_be_retried_without_duplicates(app,monkeypatch):
    from lang_tracker import inbox
    cfg,db=app
    p=cfg['_root']/'inbox.txt'
    p.write_text('SPEAK | Familia | 5 | 3 | 3 | 3',encoding='utf-8')
    write=inbox.atomic_write
    def fail_prune(path,text):
        if path.name=='inbox.txt': raise PermissionError('disk test')
        write(path,text)
    monkeypatch.setattr(inbox,'atomic_write',fail_prune)
    with pytest.raises(PermissionError): inbox.ingest(cfg,db,date(2026,11,28))
    assert db.execute('select count(*) from speaking_log').fetchone()[0]==1
    monkeypatch.setattr(inbox,'atomic_write',write)
    # Thử lại vào hôm sau vẫn phải nhận ra ngày gốc, không nhập thành buổi mới.
    result=inbox.ingest(cfg,db,date(2026,11,29))
    assert result['duplicates']==1 or result.get('recovered')
    assert db.execute('select count(*) from speaking_log').fetchone()[0]==1

def test_level_recovery_after_config_write_failure(app,monkeypatch):
    from lang_tracker import levels
    from lang_tracker.config import load_config
    cfg,db=app
    write=levels.atomic_write
    def fail_config(path,text):
        if path.name=='config.yaml': raise PermissionError('disk test')
        write(path,text)
    monkeypatch.setattr(levels,'atomic_write',fail_config)
    with pytest.raises(PermissionError):
        levels.change_level(db,cfg,'reading',date(2026,11,28),test_passed=True,confirm=lambda _: 'y')
    assert load_config(cfg['_root'])['levels']['reading']=='A1'
    assert db.execute('select count(*) from level_history').fetchone()[0]==1
    monkeypatch.setattr(levels,'atomic_write',write)
    assert levels.recover_level_change(db,cfg)
    assert load_config(cfg['_root'])['levels']['reading']=='A2'
    assert db.execute('select count(*) from level_history').fetchone()[0]==1

def test_cli_roundtrip(app,monkeypatch,capsys):
    from lang_tracker.cli import main
    cfg,db=app
    for args in [('doctor',),('ingest',),('state','all'),('status',),('plan',),('report','2026-10'),('check-level','grammar'),('export',),('backup',)]:
        monkeypatch.setattr(sys,'argv',['tracker.py',*args])
        assert main(cfg['_root'])==0
    monkeypatch.setattr(sys,'argv',['tracker.py','promote','writing'])
    assert main(cfg['_root'])==1
