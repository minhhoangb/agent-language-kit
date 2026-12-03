from conftest import feed


def test_leitner_and_writing_reset(tracker):
    from english_tracker.modules.vocabulary import TrackerModule
    feed(tracker, '@date 2026-11-21\nVOCAB | Heavy Rain | noun | mưa to | Heavy rain today. | A2 | reading\nVTEST | heavy rain | use | pass\n@date 2026-11-24\nVTEST | HEAVY RAIN | use | pass\n')
    cfg, db, today = tracker
    word = db.execute('select * from vocab_bank').fetchone()
    assert word['box_use'] == 3 and word['box_recognize'] == 1
    assert word['due_use'] == '2026-12-01'
    feed(tracker, 'ERR | collocation | V-COLLOC | big rain | heavy rain | big rain | 1\n')
    word = db.execute('select * from vocab_bank').fetchone()
    assert word['box_use'] == 1 and word['due_use'] == '2026-11-28'
    feed(tracker, 'VTEST | heavy rain | recognize | fail\n')
    assert db.execute('select box_recognize from vocab_bank').fetchone()[0] == 1
    assert len(TrackerModule(cfg, db, today).state().split()) < 350


def test_above_level_not_due(tracker):
    from english_tracker.modules.vocabulary import TrackerModule
    feed(tracker, '@date 2026-10-01\nVOCAB | sophisticated | adjective | tinh vi | test | C1\n')
    cfg, db, today = tracker
    assert TrackerModule(cfg, db, today).plan_items()['due'] == []
