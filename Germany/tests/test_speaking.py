from datetime import date


def test_speaking_compares_topics_and_suggests_oldest_unrepeated(tmp_path):
    from lang_tracker.cli import initialize
    from lang_tracker.inbox import ingest
    from lang_tracker.db import connect
    from lang_tracker.config import load_config
    from lang_tracker.modules.speaking import Speaking
    root=tmp_path/'Germany'
    initialize(root)
    (root/'inbox.txt').write_text('''@date 2026-11-01
SPEAK | Familie | 5 | 1 | 2 | 2
SPEAK | Schule | 5 | 2 | 2 | 2
@date 2026-11-28
SPEAK | FAMILIE | 10 | 3 | 3 | 3
''',encoding='utf-8')
    ingest(root,date(2026,11,28))
    con=connect(root)
    module=Speaking(con,load_config(root),date(2026,11,28))
    assert module.plan_items()['repeat_topic']=='Schule'
    assert '1/2/2 → 3/3/3' in module.state()
    assert not all(ok for _,ok,_ in module.eligibility())
    con.close()
