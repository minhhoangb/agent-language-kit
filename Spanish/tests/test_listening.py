from datetime import date

def test_listening_subtitles_separate_and_consecutive(app):
    from lang_tracker.inbox import ingest
    from lang_tracker.modules.listening import Listening
    cfg,db=app
    p=cfg['_root']/'inbox.txt'
    lines=['@date 2026-01-01']
    for i,sub in enumerate(['none','vi','none','none']):
        lines += [f'LISTEN | nguồn {i} | 10 | A1 | 80 | 50 | 20 | {sub} | ñ']
    p.write_text('\n'.join(lines),encoding='utf-8')
    ingest(cfg,db,date(2026,1,1))
    m=Listening(db,cfg,date(2026,1,1))
    assert m.statistics()['minutes_7d']==40
    assert m.statistics()['subtitle']['none']==80
    assert not all(c['passed'] for c in m.eligibility())
    assert 'es-419' in m.state()
