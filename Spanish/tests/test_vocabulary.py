from datetime import date

def test_leitner_independent_modes_reset_and_warning(app, capsys):
    from lang_tracker.inbox import ingest
    from lang_tracker.modules.vocabulary import Vocabulary
    cfg,db=app
    p=cfg['_root']/'inbox.txt'
    p.write_text('''@date 2026-01-01
VOCAB | la canción | noun | bài hát | Me gusta la canción. | A1 | reading
VOCAB | extraordinario | adjective | phi thường | Es extraordinario. | C1 | other
@date 2026-01-02
VTEST | LA CANCIÓN | recognize | pass
VTEST | la canción | use | pass
@date 2026-01-05
VTEST | la canción | use | pass
''',encoding='utf-8')
    assert not ingest(cfg,db,date(2026,1,5))['errors']
    assert 'thiếu grammar_info' in capsys.readouterr().out
    word=dict(db.execute('select * from vocab_bank where word=?',('la canción',)).fetchone())
    assert (word['box_recognize'],word['box_use'])==(2,3)
    assert word['due_use']=='2026-01-12'
    p.write_text('@date 2026-01-06\nERR | vocab | V-WRONGWORD | la musica | la canción | La canción. | 1',encoding='utf-8')
    ingest(cfg,db,date(2026,1,6))
    word=dict(db.execute('select * from vocab_bank where word=?',('la canción',)).fetchone())
    assert word['box_use']==1 and word['due_use']=='2026-01-06'
    assert word['box_recognize']==2
    plan=Vocabulary(db,cfg,date(2026,1,6)).plan_items()
    assert all(w['word']!='extraordinario' for w in plan['due'])
    p.write_text('@date 2026-01-07\nVTEST | la canción | recognize | fail',encoding='utf-8')
    ingest(cfg,db,date(2026,1,7))
    assert db.execute('select box_recognize from vocab_bank where word=?',('la canción',)).fetchone()[0]==1

def test_late_reviews_replay_in_date_order(app):
    from lang_tracker.inbox import ingest
    cfg,db=app
    p=cfg['_root']/'inbox.txt'
    p.write_text('@date 2026-01-01\nVOCAB | ñandú | n | chim | Un ñandú. | A1 | other\n@date 2026-01-10\nVTEST | ñandú | use | fail',encoding='utf-8')
    ingest(cfg,db,date(2026,1,10))
    p.write_text('@date 2026-01-05\nVTEST | ñandú | use | pass',encoding='utf-8')
    ingest(cfg,db,date(2026,1,10))
    assert db.execute('select box_use from vocab_bank').fetchone()[0]==1
