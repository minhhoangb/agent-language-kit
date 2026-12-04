from copy import deepcopy
from datetime import date
import pytest
from lang_tracker.inbox import ingest
from lang_tracker.reports import make_report

def test_report_filters_by_recorded_level(app):
    from lang_tracker.reports import make_report,month_metrics
    cfg,db=app
    p=cfg['_root']/'inbox.txt'
    p.write_text('@date 2026-11-01\nWRITE | 50 | 5 | 10 | clarity=2 | clarity | same',encoding='utf-8')
    ingest(cfg,db,date(2026,11,1))
    cfg['levels']['writing']='A2'
    p.write_text('@date 2026-11-02\nWRITE | 100 | 10 | 15 | clarity=3 | clarity | better',encoding='utf-8')
    ingest(cfg,db,date(2026,11,2))
    stats=month_metrics(db,cfg,date(2026,11,1),date(2026,11,28),level='A2')
    assert stats['writing']['words']==100
    path,text=make_report(db,cfg,'2026-11',date(2026,11,28),level='A2')
    assert path.name=='report-2026-11-A2.md' and 'A2' in text

def test_spelling_report_uses_nfc_matching(app):
    from lang_tracker.reports import month_metrics
    cfg,db=app
    p=cfg['_root']/'inbox.txt'
    p.write_text('ERR | spelling | S-ACCENT | e\u0301sta | esta | Esta casa. | 1\nERR | spelling | S-ACCENT | ÉSTA | esta | Esta otra casa. | 1',encoding='utf-8')
    ingest(cfg,db,date(2026,11,1))
    stats=month_metrics(db,cfg,date(2026,11,1),date(2026,11,28))
    assert stats['grammar']['counts']=={'ésta':2}

def test_listening_weekly_understanding_trend(app):
    from lang_tracker.modules.listening import Listening
    cfg,db=app
    p=cfg['_root']/'inbox.txt'
    p.write_text('@date 2026-11-02\nLISTEN | nguồn1 | 5 | A1 | 40 | 20 | 10 | none\n@date 2026-11-09\nLISTEN | nguồn2 | 5 | A1 | 80 | 30 | 10 | none',encoding='utf-8')
    ingest(cfg,db,date(2026,11,15))
    text=Listening(db,cfg,date(2026,11,15)).state()
    assert 'none=40' in text and 'none=80' in text


@pytest.mark.parametrize('current_level', ['B1', 'C1'])
def test_past_report_explicitly_uses_current_levels_for_eligibility(app, current_level):
    cfg,db=app
    cfg['levels']['reading']='A2'
    (cfg['_root']/'inbox.txt').write_text('@date 2026-11-25\n'+''.join(
        f'READ | Historia {i} | A2 | 100 | 2 | main=1/1\n' for i in range(3)),encoding='utf-8')
    result=ingest(cfg,db,date(2026,11,30))
    assert not result['errors'] and result['added']['READ']==3
    _,original=make_report(db,cfg,'2026-11',date(2026,11,30))
    assert 'Đủ điều kiện làm bài kiểm tra' in original and ': Reading.' in original
    with db:
        db.execute("INSERT INTO level_history(skill,from_level,to_level,date) VALUES('reading','A2','B1','2026-12-01')")
        if current_level=='C1':
            db.execute("INSERT INTO level_history(skill,from_level,to_level,date) VALUES('reading','B1','B2','2026-12-02')")
            db.execute("INSERT INTO level_history(skill,from_level,to_level,date) VALUES('reading','B2','C1','2026-12-03')")
    cfg['levels']['reading']=current_level
    before_cfg=deepcopy(cfg)
    before_file=(cfg['_root']/'config.yaml').read_bytes()
    before_db=list(db.iterdump())

    _,report=make_report(db,cfg,'2026-11',date(2026,12,4))

    assert report.split('## Tổng quan')[0]==original.split('## Tổng quan')[0]
    assert 'Mức cấu hình hiện tại (2026-12-04):' in report
    assert f'Reading {current_level}' in report
    assert 'theo mức cấu hình hiện tại, dữ liệu đến 2026-11-30): chưa có.' in report
    assert cfg==before_cfg
    assert (cfg['_root']/'config.yaml').read_bytes()==before_file
    assert list(db.iterdump())==before_db


@pytest.mark.parametrize('with_history', [False, True])
def test_report_labels_six_independent_current_levels_despite_level_history(app, with_history):
    cfg,db=app
    if with_history:
        with db:
            db.executemany('INSERT INTO level_history(skill,from_level,to_level,date) VALUES(?,?,?,?)',[
                ('grammar','A1','A2','2026-11-01'),
                ('grammar','A2','B1','2026-12-01'),
                ('vocabulary','A2','B1','2026-11-10'),
                ('vocabulary','B1','A2','2026-12-01'),
                ('reading','A2','B1','2026-11-30'),
                ('reading','B1','B2','2026-12-01'),
                ('writing','B2','C1','2026-12-04'),
                ('listening','A1','A2','2026-12-04'),
                ('speaking','A2','B1','2026-11-30'),
                ('speaking','B1','A2','2026-12-01'),
                ('speaking','A2','A1','2026-12-02'),
            ])
    cfg['levels']=dict(grammar='B1',vocabulary='A2',reading='B2',writing='C1',listening='A2',speaking='A1')

    _,report=make_report(db,cfg,'2026-11',date(2026,12,4))

    assert 'Mức cấu hình hiện tại (2026-12-04): Grammar B1, Vocabulary A2, Reading B2, Writing C1, Listening A2, Speaking A1.' in report
    assert 'dữ liệu đến 2026-11-30)' in report


@pytest.mark.parametrize('level,count', [(None,4),('A2',1),('B1',3)])
def test_report_level_filter_does_not_replace_current_eligibility_level(app, level, count):
    cfg,db=app
    cfg['levels']['reading']='A2'
    inbox=cfg['_root']/'inbox.txt'
    inbox.write_text('@date 2026-11-25\nREAD | Historia A2 | A2 | 100 | 2 | main=1/1\n',encoding='utf-8')
    assert not ingest(cfg,db,date(2026,11,30))['errors']
    cfg['levels']['reading']='B1'
    inbox.write_text('@date 2026-11-26\n'+''.join(
        f'READ | Historia B1 {i} | B1 | 100 | 2 | main=1/1\n' for i in range(3)),encoding='utf-8')
    assert not ingest(cfg,db,date(2026,11,30))['errors']
    with db:
        db.execute("INSERT INTO level_history(skill,from_level,to_level,date) VALUES('reading','A2','B1','2026-11-26')")

    path,report=make_report(db,cfg,'2026-11',date(2026,12,4),level)

    assert f'Số bài {count}/0;' in report
    assert 'Reading B1' in report
    assert 'theo mức cấu hình hiện tại, dữ liệu đến 2026-11-30): Reading.' in report
    suffix='-'+level if level else ''
    assert path.name==f'report-2026-11{suffix}.md'
    assert path.read_text(encoding='utf-8')==report


@pytest.mark.parametrize('day,expected', [(4,'Reading'),(5,'chưa có')])
def test_current_month_eligibility_stops_at_today(app, day, expected):
    cfg,db=app
    cfg['levels']['reading']='B1'
    inbox=cfg['_root']/'inbox.txt'
    inbox.write_text('@date 2026-12-02\n'+''.join(
        f'READ | Historia {i} | B1 | 100 | 2 | main=1/1\n' for i in range(3))+
        '@date 2026-12-05\nREAD | Difícil | B1 | 100 | 2 | main=0/1\n',encoding='utf-8')
    assert not ingest(cfg,db,date(2026,12,5))['errors']

    _,report=make_report(db,cfg,'2026-12',date(2026,12,day))

    assert f'Mức cấu hình hiện tại (2026-12-0{day}):' in report
    assert f'theo mức cấu hình hiện tại, dữ liệu đến 2026-12-0{day}): {expected}.' in report
    assert f'Số bài {3 if day==4 else 4}/0;' in report
