from datetime import date

import pytest

from conftest import feed
from english_tracker.modules.grammar import TrackerModule, lifecycle


INITIAL = '@date 2026-11-24\nERR | grammar | G-SVA | he go | he goes | He go home. | 1\n'
FAILURE = 'ERR | grammar | G-SVA | she go | she goes | She go home. | 1\n'
EXERCISE = 'EXERCISE | grammar | G-SVA | 9 | 10\n'
PASS = 'PASS | G-SVA\n'
TODAY = date(2026, 12, 29)


def same_day_batch(success, success_first):
    records = success + FAILURE if success_first else FAILURE + success
    return INITIAL + '@date 2026-12-01\n' + records + '@date 2026-12-08\n' + PASS


def item(db):
    return db.execute("SELECT * FROM error_items WHERE key='G-SVA'").fetchone()


def test_exercise_before_same_day_failure_does_not_fix(tracker):
    _, db, _ = tracker
    result = feed(tracker, same_day_batch(EXERCISE, True), TODAY)

    assert result['errors'] == 0
    assert item(db)['status'] == 'ACTIVE'
    assert item(db)['reopened_count'] == 0


def test_exercise_after_same_day_failure_still_needs_later_date(tracker):
    _, db, _ = tracker
    result = feed(tracker, same_day_batch(EXERCISE, False), TODAY)

    assert result['errors'] == 0
    assert item(db)['status'] == 'ACTIVE'


@pytest.mark.parametrize('success_first', [True, False], ids=['pass-before-fail', 'fail-before-pass'])
def test_explicit_pass_uses_same_date_policy(tracker, success_first):
    _, db, _ = tracker
    result = feed(tracker, same_day_batch(PASS, success_first), TODAY)

    assert result['errors'] == 0
    assert item(db)['status'] == 'ACTIVE'


@pytest.mark.parametrize('same_day_results', [('pass', 'fail'), ('fail', 'pass')])
def test_same_day_failure_cannot_create_spurious_reopening(tracker, same_day_results):
    cfg, _, _ = tracker
    events = [dict(date='2026-11-01', result='fail'), dict(date='2026-11-02', result='pass')]
    events += [dict(date='2026-12-01', result=result) for result in same_day_results]

    assert lifecycle(events, TODAY, cfg['grammar']) == ('ACTIVE', 0)


def test_later_failure_resets_evidence_and_preserves_clean_period(tracker):
    cfg, db, _ = tracker
    batch = (INITIAL + '@date 2026-11-25\n' + EXERCISE +
             '@date 2026-12-01\n' + FAILURE + EXERCISE +
             '@date 2026-12-08\n' + PASS)
    assert feed(tracker, batch, TODAY)['errors'] == 0
    assert item(db)['status'] == 'ACTIVE'

    # Two genuinely later passes spaced seven days apart still need 28 clean days.
    assert feed(tracker, '@date 2026-12-15\n' + EXERCISE, date(2026, 12, 28))['errors'] == 0
    assert item(db)['status'] == 'ACTIVE'
    with db:
        TrackerModule(cfg, db, TODAY).refresh()
    assert item(db)['status'] == 'FIXED'
    assert item(db)['reopened_count'] == 0


def test_refresh_and_duplicate_import_keep_same_day_result(tracker):
    cfg, db, _ = tracker
    batch = same_day_batch(EXERCISE, True)
    assert feed(tracker, batch, TODAY)['errors'] == 0
    for _ in range(3):
        with db:
            TrackerModule(cfg, db, TODAY).refresh()
    result = feed(tracker, batch, TODAY)

    assert result['errors'] == 0 and result['duplicates'] == 4
    assert not result['added']
    assert item(db)['status'] == 'ACTIVE'
    assert item(db)['fail_count_total'] == 2
    assert item(db)['reopened_count'] == 0
    assert [r['tag'] for r in db.execute('SELECT tag FROM inbox_records ORDER BY id')] == ['ERR', 'EXERCISE', 'ERR', 'PASS']
    assert db.execute('SELECT COUNT(*) FROM errors').fetchone()[0] == 3
    assert db.execute('SELECT COUNT(*) FROM exercises').fetchone()[0] == 1
    assert db.execute('SELECT COUNT(*) FROM error_status_history').fetchone()[0] == 1


def test_historical_replay_after_backdated_failure(tracker):
    from english_tracker.reports import monthly_report

    cfg, db, _ = tracker
    batch = INITIAL + '@date 2026-12-01\n' + EXERCISE + '@date 2026-12-08\n' + PASS
    assert feed(tracker, batch, TODAY)['errors'] == 0
    assert item(db)['status'] == 'FIXED'
    assert feed(tracker, '@date 2026-12-01\n' + FAILURE, TODAY)['errors'] == 0
    assert feed(tracker, '@date 2026-12-30\nERR | grammar | G-SVA | it go | it goes | It go home. | 1\n', date(2026, 12, 31))['errors'] == 0

    module = TrackerModule(cfg, db, date(2026, 12, 31))
    history = module.histories()[('grammar', 'G-SVA')]
    for cutoff in (date(2026, 12, 28), TODAY, date(2026, 12, 31)):
        assert lifecycle(history, cutoff, cfg['grammar']) == ('ACTIVE', 0)
    assert lifecycle(module.histories(TODAY)[('grammar', 'G-SVA')], TODAY, cfg['grammar']) == ('ACTIVE', 0)
    assert item(db)['status'] == 'ACTIVE'
    assert item(db)['reopened_count'] == 0
    report = monthly_report(cfg, db, date(2026, 12, 31), '2026-12')
    assert 'FIXED/mới/REOPENED: 0/0/0 / 0/1/0.' in report


def test_backdated_successes_follow_dates_instead_of_receipt_order(tracker):
    cfg, db, _ = tracker
    assert feed(tracker, INITIAL + '@date 2026-12-01\n' + FAILURE, TODAY)['errors'] == 0
    assert feed(tracker, '@date 2026-12-15\n' + EXERCISE, TODAY)['errors'] == 0
    assert feed(tracker, '@date 2026-12-08\n' + PASS, TODAY)['errors'] == 0

    assert item(db)['status'] == 'FIXED'
    history = TrackerModule(cfg, db, TODAY).histories()[('grammar', 'G-SVA')]
    assert lifecycle(history, date(2026, 12, 28), cfg['grammar']) == ('ACTIVE', 0)
    assert lifecycle(history, TODAY, cfg['grammar']) == ('FIXED', 0)
