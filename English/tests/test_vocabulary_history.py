from datetime import date

import pytest

from conftest import feed
from english_tracker.modules.vocabulary import TrackerModule
from english_tracker.reports import monthly_report


EARLY = '@date 2026-12-01\nVOCAB | rain | noun | mưa cũ | Old example. | A2 | reading\n'
LATE = '@date 2027-01-20\nVOCAB | RAIN | verb | mưa mới | Corrected example. | B1 | writing\n'
REVIEWS = ('@date 2026-12-05\nVTEST | rain | use | pass\n'
           '@date 2026-12-08\nVTEST | rain | use | pass\n'
           '@date 2027-01-21\nVTEST | rain | recognize | pass\n')
TODAY = date(2027, 1, 31)


@pytest.mark.parametrize('later_first', [False, True])
def test_recovered_history_has_chronological_dates_metadata_and_reviews(tracker, later_first):
    cfg, db, _ = tracker
    for text in ([LATE, EARLY] if later_first else [EARLY, LATE]):
        assert feed(tracker, text, TODAY)['errors'] == 0
    result = feed(tracker, REVIEWS, TODAY)
    assert result['errors'] == 0
    assert result['added']['VTEST'] == 3
    word = db.execute('SELECT * FROM vocab_bank').fetchone()
    assert word['added_date'] == '2026-12-01'
    assert (word['pos'], word['meaning_vi'], word['example'], word['word_level'], word['origin']) == (
        'verb', 'mưa mới', 'Corrected example.', 'B1', 'writing')
    assert (word['box_use'], word['due_use'], word['box_recognize'], word['due_recognize']) == (
        3, '2026-12-15', 2, '2027-01-24')
    module = TrackerModule(cfg, db, date(2026, 12, 10))
    due = module.plan_items()['due']
    assert len(due) == 1
    assert (due[0]['meaning_vi'], due[0]['word_level'], due[0]['due_recognize']) == ('mưa cũ', 'A2', '2026-12-02')
    assert module.usable(date(2026, 12, 31)) == 1
    assert module.usable(TODAY) == 0
    assert module.usable(date(2026, 11, 30)) == 0
    report = monthly_report(cfg, db, TODAY, '2027-01')
    assert 'Từ mới: 0/1;' in report
    before = [tuple(r) for r in db.execute('SELECT * FROM vocab_bank')]
    result = feed(tracker, LATE + EARLY + REVIEWS, TODAY)
    assert result['duplicates'] == 5 and result['errors'] == 0
    assert [tuple(r) for r in db.execute('SELECT * FROM vocab_bank')] == before
    assert db.execute('SELECT COUNT(*) FROM vocab_reviews').fetchone()[0] == 3


def test_backdated_addition_moves_only_unreviewed_schedule(tracker):
    cfg, db, _ = tracker
    feed(tracker, LATE + '@date 2027-01-21\nVTEST | rain | use | pass\n', TODAY)
    feed(tracker, EARLY, TODAY)
    word = db.execute('SELECT * FROM vocab_bank').fetchone()
    assert (word['box_use'], word['due_use']) == (2, '2027-01-24')
    assert (word['box_recognize'], word['due_recognize']) == (1, '2026-12-02')
    result = feed(tracker, '@date 2026-11-30\nVTEST | rain | use | pass\n', TODAY)
    assert result['errors'] == 1
    assert db.execute('SELECT COUNT(*) FROM vocab_reviews').fetchone()[0] == 1


def test_existing_bad_aggregate_is_recovered_from_receipts_before_review(tracker):
    cfg, db, _ = tracker
    feed(tracker, LATE + EARLY, TODAY)
    # Simulate the aggregate left by the old importer; receipts are intact.
    with db:
        db.execute("UPDATE vocab_bank SET added_date='2027-01-20', meaning_vi='stale'")
    result = feed(tracker, REVIEWS, TODAY)
    assert result['errors'] == 0
    word = db.execute('SELECT * FROM vocab_bank').fetchone()
    assert (word['added_date'], word['meaning_vi']) == ('2026-12-01', 'mưa mới')


def test_legacy_word_without_vocab_receipts_retains_history(tracker):
    cfg, db, _ = tracker
    feed(tracker, EARLY + REVIEWS, TODAY)
    with db:
        db.execute("DELETE FROM inbox_records WHERE tag='VOCAB'")
    module = TrackerModule(cfg, db, TODAY)
    module.refresh()
    db.commit()
    word = db.execute('SELECT * FROM vocab_bank').fetchone()
    assert (word['added_date'], word['meaning_vi'], word['box_use'], word['due_use']) == (
        '2026-12-01', 'mưa cũ', 3, '2026-12-15')
    assert module.usable(date(2026, 12, 31)) == 1


def test_older_recovery_preserves_newer_legacy_description_without_receipt(tracker):
    cfg, db, _ = tracker
    feed(tracker, LATE, TODAY)
    with db:
        db.execute("DELETE FROM inbox_records WHERE tag='VOCAB'")
    feed(tracker, EARLY, TODAY)
    assert db.execute('SELECT meaning_vi FROM vocab_bank').fetchone()[0] == 'mưa mới'
    current = TrackerModule(cfg, db, TODAY)
    assert current.usable(TODAY) == 0
    assert current.plan_items()['due'] == []
    past = TrackerModule(cfg, db, date(2026, 12, 10))
    assert past.plan_items()['due'][0]['meaning_vi'] == 'mưa cũ'
