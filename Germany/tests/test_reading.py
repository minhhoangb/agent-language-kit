from datetime import date


def test_reading_accuracy_and_unknown_words_not_auto_added(tmp_path,capsys):
    from lang_tracker.cli import initialize
    from lang_tracker.inbox import ingest
    from lang_tracker.db import connect
    from lang_tracker.config import load_config
    from lang_tracker.modules.reading import Reading
    root = tmp_path/'Germany'
    initialize(root)
    (root/'inbox.txt').write_text('READ | Mein Tag | A1 | 100 | 5 | main=2/2,detail=1/2,infer=0/1,context=1/1 | früh,spät\n',encoding='utf-8')
    result = ingest(root,date(2026,11,28))
    assert not result['errors']
    assert 'VOCAB' in capsys.readouterr().out
    con = connect(root)
    module = Reading(con,load_config(root),date(2026,11,28))
    metric = module.metrics()
    assert metric['accuracy']=={'main':1,'detail':.5,'infer':0,'context':1}
    assert metric['wpm']==20 and metric['unknown_ratio']==.02
    assert module.plan_items()['focus']=='infer'
    assert con.execute('select count(*) from vocab_bank').fetchone()[0] == 0
    con.close()
