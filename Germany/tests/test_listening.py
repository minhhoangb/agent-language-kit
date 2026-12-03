from datetime import date


def test_listening_requires_matching_level_and_consecutive_no_subtitles(tmp_path):
    from lang_tracker.cli import initialize
    from lang_tracker.inbox import ingest
    from lang_tracker.db import connect
    from lang_tracker.config import load_config
    from lang_tracker.modules.listening import Listening
    root = tmp_path/'Germany'
    initialize(root)
    text = '\n'.join(f'LISTEN | Nguồn {i} | 10 | A1 | 80 | 60 | 40 | none' for i in range(3))
    (root/'inbox.txt').write_text(text,encoding='utf-8')
    assert not ingest(root,date(2026,11,28))['errors']
    con = connect(root)
    module = Listening(con,load_config(root),date(2026,11,28))
    assert all(ok for _,ok,_ in module.eligibility())
    assert module.metrics()['minutes_7d']==30
    con.close()
    (root/'inbox.txt').write_text('LISTEN | Phim | 5 | A1 | 100 | 90 | 80 | vi\n',encoding='utf-8')
    ingest(root,date(2026,11,28))
    con=connect(root)
    assert not all(ok for _,ok,_ in Listening(con,load_config(root),date(2026,11,28)).eligibility())
    con.close()
