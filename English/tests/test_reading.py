from conftest import feed


def test_question_accuracy_and_unknown_words(tracker):
    from english_tracker.modules.reading import TrackerModule
    result = feed(tracker, 'READ | A story | A2 | 200 | 2 | main=2/2,detail=1/2,infer=0/1,context=1/1 | apple,pear\n')
    assert result['errors'] == 0 and result['messages']
    cfg, db, today = tracker
    m = TrackerModule(cfg, db, today)
    assert m.accuracies()['detail'] == .5
    assert m.plan_items()['target'] == 'infer'
    row = db.execute('select * from reading_log').fetchone()
    assert row['wpm'] == 100 and row['unknown_ratio'] == .01
    assert len(m.state().split()) < 350
