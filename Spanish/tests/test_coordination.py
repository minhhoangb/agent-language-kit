from datetime import date, timedelta
from pathlib import Path
import sqlite3
import pytest

def seed(app):
    from lang_tracker.inbox import ingest
    cfg,db=app
    source=Path(__file__).parent/'fixtures/inbox_all.txt'
    (cfg['_root']/'inbox.txt').write_text(source.read_text(encoding='utf-8'),encoding='utf-8')
    return ingest(cfg,db,date(2026,11,28))

def test_all_commands_plan_report_state_export(app):
    from lang_tracker.reports import make_plan, make_report, status
    from lang_tracker.modules import MODULES
    from lang_tracker.export_excel import export_all
    from openpyxl import load_workbook
    cfg,db=app
    assert len(seed(app)['errors'])==2
    for module in MODULES.values():
        path,text=module(db,cfg,date(2026,11,28)).write_state()
        assert path.is_file() and len(text.split())<350
    path,text=make_plan(db,cfg,date(2026,11,28))
    assert path.name=='plan-2026-W48.md'
    assert len(text.split())<=650
    assert '3 câu' in text and 'ser/estar' in text
    assert db.execute("select count(*) from error_items where status='PRACTICING'").fetchone()[0]>=1
    path,text=make_report(db,cfg,'2026-11',date(2026,11,28))
    assert len(text.split())<=650 and '2026-10' in text
    assert 'A1' in status(db,cfg,date(2026,11,28))
    paths=export_all(db,cfg)
    assert len(paths)>=6
    book=load_workbook(cfg['_root']/'Reading/A1/tracking.xlsx')
    values=list(book['reading_log'].values)
    assert any('El niño y el árbol' in row for row in values)
    book.close()

def test_export_locked_does_not_break_ingestion(app, monkeypatch, capsys):
    from lang_tracker.export_excel import export_all
    cfg,db=app
    seed(app)
    def locked(*args,**kwargs):
        raise PermissionError('Excel open')
    monkeypatch.setattr('lang_tracker.export_excel.os.replace',locked)
    assert export_all(db,cfg)==[]
    assert 'Excel đang mở' in capsys.readouterr().out
    assert db.execute('select count(*) from writing_sessions').fetchone()[0]==1

def test_level_flag_confirmation_history_and_recovery(app):
    from lang_tracker.levels import change_level, recover_level_change
    from lang_tracker.config import load_config
    cfg,db=app
    with pytest.raises(ValueError,match='test-passed'):
        change_level(db,cfg,'writing',date(2026,11,28),test_passed=False,confirm=lambda _: 'y')
    assert not change_level(db,cfg,'writing',date(2026,11,28),test_passed=True,confirm=lambda _: 'n')
    assert change_level(db,cfg,'writing',date(2026,11,28),test_passed=True,confirm=lambda _: 'y')
    assert load_config(cfg['_root'])['levels']['writing']=='A2'
    assert db.execute('select to_level from level_history').fetchone()[0]=='A2'
    assert (cfg['_root']/'Writing/A2/state.md').is_file()
    assert change_level(db,cfg,'writing',date(2026,11,28),direction=-1,confirm=lambda _: 'y')
    assert load_config(cfg['_root'])['levels']['writing']=='A1'

@pytest.mark.parametrize('yaml_text',['levels: null\n',''])
def test_promote_uses_fallback_when_levels_missing_or_null(app,yaml_text):
    from lang_tracker.config import load_config
    from lang_tracker.levels import change_level
    cfg,db=app
    (cfg['_root']/'config.yaml').write_text(yaml_text,encoding='utf-8')
    cfg=load_config(cfg['_root'],warn=lambda _:None)
    assert change_level(db,cfg,'writing',date(2026,11,28),test_passed=True,confirm=lambda _: 'y')
    loaded=load_config(cfg['_root'],warn=lambda _:None)
    assert loaded['levels']['writing']=='A2'
    assert loaded['levels']['grammar']=='A1'

def test_backup_retains_fourteen_and_is_restorable(app):
    from lang_tracker.backup import backup
    cfg,db=app
    seed(app)
    for offset in range(16):
        backup(db,cfg,date(2026,11,1)+timedelta(days=offset))
    backups=sorted((cfg['_root']/'data/backups').glob('tracker-*.db'))
    assert len(backups)==14
    with sqlite3.connect(backups[-1]) as restored:
        assert restored.execute('pragma integrity_check').fetchone()[0]=='ok'
        assert restored.execute('select count(*) from writing_sessions').fetchone()[0]==1

def test_watch_debounce():
    from lang_tracker.watch import Debounce
    tracker=Debounce(3)
    assert not tracker.ready((1,10),0)
    assert not tracker.ready((2,20),2)
    assert not tracker.ready((2,20),4.9)
    assert tracker.ready((2,20),5)
    assert not tracker.ready((2,20),10)

def test_reading_eligibility_and_excel_level_history(app):
    from lang_tracker.inbox import ingest
    from lang_tracker.modules.reading import Reading
    from lang_tracker.export_excel import export_all
    cfg,db=app
    p=cfg['_root']/'inbox.txt'
    p.write_text('\n'.join(f'@date 2026-11-0{i}\nREAD | bài {i} | A1 | 100 | 2 | main=2/2 | árbol' for i in (1,2,3)),encoding='utf-8')
    ingest(cfg,db,date(2026,11,3))
    assert all(c['passed'] for c in Reading(db,cfg,date(2026,11,3)).eligibility())
    cfg['levels']['reading']='A2'
    p.write_text('@date 2026-11-04\nREAD | bài mới | A2 | 100 | 2 | main=1/2 | árbol',encoding='utf-8')
    ingest(cfg,db,date(2026,11,4))
    export_all(db,cfg)
    assert (cfg['_root']/'Reading/A1/tracking.xlsx').exists()
    assert (cfg['_root']/'Reading/A2/tracking.xlsx').exists()

def test_excel_handles_controls_and_neutralizes_formula_text(app):
    from lang_tracker.inbox import ingest
    from lang_tracker.export_excel import export_all
    from openpyxl import load_workbook
    cfg,db=app
    p=cfg['_root']/'inbox.txt'
    p.write_text('SPEAK | =Hola\x00ñ | 5 | 3 | 3 | 3',encoding='utf-8')
    ingest(cfg,db,date(2026,11,28))
    export_all(db,cfg)
    assert db.execute('select topic from speaking_log').fetchone()[0]=='=Hola\x00ñ'
    book=load_workbook(cfg['_root']/'Speaking/A1/tracking.xlsx')
    assert book['speaking_log'].cell(2,6).value=="'=Holañ"
    book.close()
