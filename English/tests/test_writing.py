from conftest import feed


def test_eight_sessions_priorities_and_short_state(tracker):
    from english_tracker.modules.writing import TrackerModule
    lines = []
    for i in range(21, 29):
        lines.extend([f'@date 2026-11-{i}', 'WRITE | 100 | 5 | 20 | grammar=3,vocabulary=3,naturalness=2,clarity=3,logic=2,cohesion=3 | naturalness | same'])
        if i >= 27:
            lines.append('ISSUE | logic | thiếu lý do | open')
    lines += ['ERR | grammar | G-SVA | he go | he goes | he go home | 1', '@date 2026-11-27', 'ERR | grammar | G-SVA | she go | she goes | she go home | 1']
    assert feed(tracker, '\n'.join(lines))['errors'] == 0
    cfg, db, today = tracker
    module = TrackerModule(cfg, db, today)
    items = module.plan_items()
    assert items['focus'][0].startswith('logic: W-001 thiếu lý do')
    assert items['focus'][1].startswith('Lỗi cũ G-SVA')
    assert 'grammar' in items['reduce']
    text = module.state()
    assert len(text.split()) < 350
    assert 'Recurring error G-SVA' in text
    assert 'Lỗi cũ' not in text
    assert 'streak=8 days' in text
    assert sum(r[0] for r in db.execute('select errors_count from writing_sessions')) == 2


def test_errors_added_after_write_are_counted_once(tracker):
    from english_tracker.modules.writing import TrackerModule
    feed(tracker, 'WRITE | 100 | 5 | 10 | grammar=3\nWRITE | 200 | 10 | 20 | grammar=2\n')
    feed(tracker, 'ERR | grammar | G-SVA | he go | he goes | test | 1\n')
    cfg, db, today = tracker
    assert sum(r[0] for r in db.execute('select errors_count from writing_sessions')) == 1
    assert not all(check[1] for check in TrackerModule(cfg, db, today).eligibility())
