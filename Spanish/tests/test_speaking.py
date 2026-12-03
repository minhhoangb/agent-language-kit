from datetime import date

def test_speaking_topic_comparison_and_weakness(app):
    from lang_tracker.inbox import ingest
    from lang_tracker.modules.speaking import Speaking
    cfg,db=app
    p=cfg['_root']/'inbox.txt'
    p.write_text('''@date 2026-01-01
SPEAK | Mi familia | 5 | 2 | 1 | 2 | lần đầu
SPEAK | Mi día | 5 | 2 | 1 | 2 | ngày
@date 2026-01-03
SPEAK | MI FAMILIA | 10 | 3 | 2 | 3 | lần sau
''',encoding='utf-8')
    ingest(cfg,db,date(2026,1,3))
    m=Speaking(db,cfg,date(2026,1,3))
    stats=m.statistics()
    assert stats['minutes_7d']==20
    assert stats['weakest']=='pronunciation'
    assert m.plan_items()['repeat']=='Mi día'
    assert '2026-01-01' in m.state() and '2026-01-03' in m.state()
