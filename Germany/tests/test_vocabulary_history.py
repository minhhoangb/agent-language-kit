from datetime import date

import pytest

from lang_tracker.cli import initialize
from lang_tracker.config import load_config
from lang_tracker.db import connect
from lang_tracker.inbox import ingest
from lang_tracker.modules.vocabulary import Vocabulary
from lang_tracker.reports import month_metrics


EARLY = '@date 2026-12-01\nVOCAB | der Fluß | noun | sông cũ | Der Fluß ist schön. | A1 | reading | der; Pl. Flüsse\n'
LATE = '@date 2027-01-20\nVOCAB | der FLUß | noun | sông mới | Der Fluß ist groß. | B1 | writing | der; plural: Flüsse\n'
REVIEWS = ('@date 2026-12-05\nVTEST | der Fluß | use | pass\n'
           '@date 2026-12-08\nVTEST | der Fluß | use | pass\n'
           '@date 2027-01-21\nVTEST | der Fluß | recognize | pass\n')
TODAY = date(2027, 1, 31)


@pytest.fixture
def app(tmp_path):
    initialize(tmp_path)
    cfg = load_config(tmp_path)
    con = connect(tmp_path)
    def send(text):
        (tmp_path/'inbox.txt').write_text(text, encoding='utf-8')
        return ingest(tmp_path, TODAY)
    yield cfg, con, send
    con.close()


@pytest.mark.parametrize('later_first', [False, True])
def test_recovered_history_has_chronological_dates_metadata_and_reviews(app, later_first):
    cfg, con, send = app
    for text in ([LATE, EARLY] if later_first else [EARLY, LATE]):
        assert not send(text)['errors']
    result = send(REVIEWS)
    assert not result['errors']
    assert result['added']['VTEST'] == 3
    word = con.execute('SELECT * FROM vocab_bank').fetchone()
    assert word['added_date'] == '2026-12-01'
    assert (word['display_word'], word['meaning_vi'], word['example'], word['word_level'], word['origin'], word['grammar_info']) == (
        'der FLUß', 'sông mới', 'Der Fluß ist groß.', 'B1', 'writing', 'der; plural: Flüsse')
    assert (word['box_use'], word['due_use'], word['box_recognize'], word['due_recognize']) == (
        3, '2026-12-15', 2, '2027-01-24')
    module = Vocabulary(con, cfg, date(2026, 12, 10))
    due = module.plan_items()['due']['recognize']
    assert len(due) == 1
    assert (due[0]['display_word'], due[0]['meaning_vi'], due[0]['grammar_info'], due[0]['due_recognize']) == (
        'der Fluß', 'sông cũ', 'der; Pl. Flüsse', '2026-12-02')
    assert module.plan_items()['usable'] == 1
    cfg['vocabulary']['promote_targets']['A1'] = 1
    assert module.eligibility()[0][1]
    assert not Vocabulary(con, cfg, TODAY).eligibility()[0][1]
    assert Vocabulary(con, cfg, date(2026, 11, 30)).plan_items()['usable'] == 0
    assert month_metrics(con, cfg, date(2026, 12, 1), date(2026, 12, 31))['vocabulary']['new'] == 1
    assert month_metrics(con, cfg, date(2027, 1, 1), TODAY)['vocabulary']['new'] == 0
    before = [tuple(r) for r in con.execute('SELECT * FROM vocab_bank')]
    result = send(LATE + EARLY + REVIEWS)
    assert result['duplicates'] == 5 and not result['errors']
    assert [tuple(r) for r in con.execute('SELECT * FROM vocab_bank')] == before
    assert con.execute('SELECT COUNT(*) FROM vocab_reviews').fetchone()[0] == 3


def test_backdated_addition_moves_only_unreviewed_schedule(app):
    cfg, con, send = app
    send(LATE + '@date 2027-01-21\nVTEST | der Fluß | use | pass\n')
    send(EARLY)
    word = con.execute('SELECT * FROM vocab_bank').fetchone()
    assert (word['box_use'], word['due_use']) == (2, '2027-01-24')
    assert (word['box_recognize'], word['due_recognize']) == (1, '2026-12-02')
    result = send('@date 2026-11-30\nVTEST | der Fluß | use | pass\n')
    assert len(result['errors']) == 1
    assert con.execute('SELECT COUNT(*) FROM vocab_reviews').fetchone()[0] == 1


def test_existing_bad_aggregate_is_recovered_from_receipts_before_review(app):
    cfg, con, send = app
    send(LATE + EARLY)
    # Simulate the aggregate left by the old importer; receipts are intact.
    with con:
        con.execute("UPDATE vocab_bank SET added_date='2027-01-20', meaning_vi='stale'")
    assert not send(REVIEWS)['errors']
    word = con.execute('SELECT * FROM vocab_bank').fetchone()
    assert (word['added_date'], word['meaning_vi']) == ('2026-12-01', 'sông mới')


def test_legacy_word_without_vocab_receipts_retains_history(app):
    cfg, con, send = app
    send(EARLY + REVIEWS)
    with con:
        con.execute("DELETE FROM inbox_records WHERE tag='VOCAB'")
    module = Vocabulary(con, cfg, TODAY)
    module.refresh()
    con.commit()
    word = con.execute('SELECT * FROM vocab_bank').fetchone()
    assert (word['added_date'], word['meaning_vi'], word['box_use'], word['due_use']) == (
        '2026-12-01', 'sông cũ', 3, '2026-12-15')
    assert Vocabulary(con, cfg, date(2026, 12, 31)).plan_items()['usable'] == 1


def test_older_recovery_preserves_newer_legacy_description_without_receipt(app):
    cfg, con, send = app
    send(LATE)
    with con:
        con.execute("DELETE FROM inbox_records WHERE tag='VOCAB'")
    send(EARLY)
    assert con.execute('SELECT meaning_vi FROM vocab_bank').fetchone()[0] == 'sông mới'
    assert Vocabulary(con, cfg, TODAY).plan_items()['due']['recognize'] == []
    past = Vocabulary(con, cfg, date(2026, 12, 10))
    assert past.plan_items()['due']['recognize'][0]['grammar_info'] == 'der; Pl. Flüsse'
