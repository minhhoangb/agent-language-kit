from datetime import date
import pytest

def test_reading_accuracy_pace_unknown_and_levels(app, capsys):
    from lang_tracker.inbox import ingest
    from lang_tracker.modules.reading import Reading
    cfg,db=app
    p=cfg['_root']/'inbox.txt'
    p.write_text('READ | Mi día | A2 | 100 | 2 | main=2/2,detail=1/2,infer=0/1,context=1/1 | árbol,mañana,niño',encoding='utf-8')
    ingest(cfg,db,date(2026,1,1))
    row=dict(db.execute('select * from reading_log').fetchone())
    assert row['level']=='A1' and row['text_level']=='A2'
    assert row['wpm']==50 and row['unknown_ratio']==pytest.approx(.03)
    m=Reading(db,cfg,date(2026,1,1))
    stats=m.statistics()
    assert stats['accuracy']['detail']==.5 and stats['accuracy']['infer']==0
    assert m.plan_items()['question']=='infer'
    assert stats['fit']=='vừa sức'
    assert 'Thêm bằng VOCAB' in capsys.readouterr().out
    assert db.execute('select count(*) from vocab_bank').fetchone()[0]==0
