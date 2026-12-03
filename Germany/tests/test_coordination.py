from datetime import date
from contextlib import closing
import builtins
import sqlite3
import pytest


def test_export_unicode_locked_excel_does_not_undo_ingest(tmp_path,monkeypatch):
    from lang_tracker.cli import initialize
    from lang_tracker.inbox import ingest
    from lang_tracker.export_excel import export_all
    from lang_tracker.config import load_config
    from lang_tracker.db import connect
    from openpyxl import load_workbook
    import os
    root=tmp_path/'Germany'
    initialize(root)
    (root/'inbox.txt').write_text('VOCAB | die Straße | noun | con đường tiếng Việt | Die Straße ist schön. | A1 | reading | die Straße, pl. Straßen\n',encoding='utf-8')
    ingest(root,date(2026,11,28))
    path=root/'Vocabulary/A1/tracking.xlsx'
    book=load_workbook(path)
    cells=list(book['vocab_bank'].values)
    assert any('con đường tiếng Việt' in row and 'die Straße' in row for row in cells)
    book.close()
    previous=path.read_bytes()
    original_replace=os.replace
    def locked(src,dest):
        if str(dest).endswith('tracking.xlsx'):
            raise PermissionError('Excel lock')
        return original_replace(src,dest)
    monkeypatch.setattr(os,'replace',locked)
    (root/'inbox.txt').write_text('VOCAB | über | prep | phía trên | Über dem Tisch. | A1 | reading\n',encoding='utf-8')
    assert ingest(root,date(2026,11,28))['added']=={'VOCAB':1}
    assert path.read_bytes()==previous
    with closing(connect(root)) as con:
        assert con.execute('select count(*) from vocab_bank').fetchone()[0]==2


def test_plan_report_backup_and_historical_exports(tmp_path):
    from lang_tracker.cli import initialize
    from lang_tracker.inbox import ingest
    from lang_tracker.db import connect
    from lang_tracker.config import load_config
    from lang_tracker.reports import plan,report,status
    from lang_tracker.backup import backup
    root=tmp_path/'Germany'
    initialize(root)
    (root/'inbox.txt').write_text('''@date 2026-11-20
ERR | grammar | G-CASE-DAT | a | b | c | 1
@date 2026-11-21
ERR | grammar | G-CASE-DAT | a | b | c | 2
WRITE | 30 | 3 | 10 | grammar=2,logic=3 | grammar | same
''',encoding='utf-8')
    ingest(root,date(2026,11,28))
    cfg=load_config(root)
    with closing(connect(root)) as con:
        text=plan(con,cfg,date(2026,11,28))
        assert len(text.split()) < 600
        assert '3 câu' in text
        assert con.execute('select status from error_items').fetchone()[0]=='PRACTICING'
        text=report(con,cfg,date(2026,11,28),'2026-11')
        assert len(text.split()) < 600 and '2026-10' in text
        assert 'Writing' in text and 'Listening' in text
        assert 'A1' in status(con,cfg,date(2026,11,28))
    for i in range(1,18):
        backup(root,cfg,date(2026,12,i))
    files=sorted((root/'data/backups').glob('tracker-*.db'))
    assert len(files)==14
    with sqlite3.connect(files[-1]) as con:
        assert con.execute('pragma integrity_check').fetchone()[0]=='ok'


def test_promotion_confirmation_and_history_keeps_old_state(tmp_path):
    from lang_tracker.cli import initialize
    from lang_tracker.levels import change_level
    from lang_tracker.config import load_config
    root=tmp_path/'Germany'
    initialize(root)
    marker=root/'Writing/A1/state.md'
    marker.write_text('lịch sử',encoding='utf-8')
    with pytest.raises(ValueError,match='test-passed'):
        change_level(root,'writing',date(2026,11,28),test_passed=False,confirmed=True)
    assert not change_level(root,'writing',date(2026,11,28),test_passed=True,confirmed=False)
    assert change_level(root,'writing',date(2026,11,28),test_passed=True,confirmed=True)
    assert load_config(root)['levels']['writing']=='A2'
    assert marker.read_text(encoding='utf-8')=='lịch sử'
    assert (root/'Writing/A2/state.md').exists()
    assert change_level(root,'writing',date(2026,11,28),direction=-1,confirmed=True)
    assert load_config(root)['levels']['writing']=='A1'
    with sqlite3.connect(root/'data/tracker.db') as con:
        assert con.execute('select count(*) from level_history').fetchone()[0]==2


def test_watch_debounces_changes_and_handles_ctrl_c():
    from lang_tracker.cli import watch
    from itertools import chain,repeat
    stamps=chain([1],repeat(2))
    clock=iter([0,1,2,3,4])
    calls=[]
    def sleep(_):
        if calls:
            raise KeyboardInterrupt
    watch(lambda:next(stamps),lambda:calls.append('ingest'),quiet=3,poll=1,sleep=sleep,clock=lambda:next(clock))
    assert calls==['ingest']


def test_watch_rearms_when_inbox_is_saved_during_ingest():
    from lang_tracker.cli import watch
    current=[0]
    calls=[]
    tick=[0]
    def clock():
        tick[0]+=1
        if tick[0]==2:
            current[0]=1
        return tick[0]
    def ingest_action():
        calls.append(current[0])
        current[0]+=1
    def sleep(_):
        if len(calls)==2 or tick[0]>12:
            raise KeyboardInterrupt
    watch(lambda:current[0],ingest_action,quiet=2,poll=1,sleep=sleep,clock=clock)
    assert calls==[1,2]
