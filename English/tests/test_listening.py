from conftest import feed


def test_qualification_requires_current_source_and_no_subtitles(tracker):
    from english_tracker.modules.listening import TrackerModule
    feed(tracker, 'LISTEN | Podcast | 10 | A1 | 80 | 50 | 20 | none\n@date 2026-11-27\nLISTEN | Video | 20 | A1 | 90 | 80 | 50 | en\n')
    cfg, db, today = tracker
    m = TrackerModule(cfg, db, today)
    assert not all(c[1] for c in m.eligibility())
    assert '30.0' in m.state()
