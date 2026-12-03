from datetime import date
from lang_tracker.inbox import ingest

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
