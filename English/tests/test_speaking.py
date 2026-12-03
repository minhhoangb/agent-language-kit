from conftest import feed


def test_normalized_topic_comparison(tracker):
    from english_tracker.modules.speaking import TrackerModule
    feed(tracker, '@date 2026-11-01\nSPEAK | My Family | 5 | 1 | 2 | 1\n@date 2026-11-28\nSPEAK | my family | 10 | 3 | 3 | 3 | better\nSPEAK | Work | 5 | 2 | 2 | 2\n')
    cfg, db, today = tracker
    m = TrackerModule(cfg, db, today)
    assert m.plan_items()['repeat'] == 'work'
    assert 'my family' in m.state()
    assert len(m.state().split()) < 350
