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


LEXICAL_ERROR = ('@date 2026-12-04\n'
                 'ERR | vocab | V-WRONGWORD | den Fluß | der FLUß | Der Fluß ist schön. | 1\n')


@pytest.mark.parametrize('error_first', [False, True])
def test_backdated_vocab_reconciles_lexical_reset_once(app, error_first):
    cfg, con, send = app
    for text in ([LEXICAL_ERROR, EARLY] if error_first else [EARLY, LEXICAL_ERROR]):
        assert not send(text)['errors']
    word = con.execute('SELECT * FROM vocab_bank').fetchone()
    assert (word['added_date'], word['box_use'], word['due_use']) == ('2026-12-01', 1, '2026-12-04')
    assert (word['box_recognize'], word['due_recognize']) == (1, '2026-12-02')
    assert word['fails_total'] == 1
    reviews = con.execute('SELECT * FROM vocab_reviews').fetchall()
    assert len(reviews) == 1
    assert reviews[0]['line_hash'].endswith(':writing-reset')
    before = [tuple(r) for r in reviews]
    module = Vocabulary(con, cfg, TODAY)
    with con:
        module.refresh()
        module.refresh()
    result = send(EARLY + LEXICAL_ERROR)
    assert not result['errors'] and result['duplicates'] == 2
    assert [tuple(r) for r in con.execute('SELECT * FROM vocab_reviews')] == before
    word = module.words_at(TODAY)[0]
    assert module.snapshot(word, date(2026, 12, 3))['fails_total'] == 0
    assert module.snapshot(word, date(2026, 12, 4))['due_use'] == '2026-12-04'


@pytest.mark.parametrize('error_first', [False, True])
def test_reconciled_multiple_errors_replay_before_later_successes(app, error_first):
    cfg, con, send = app
    errors = (LEXICAL_ERROR + '@date 2026-12-07\n'
              'ERR | collocation | V-COLLOC | ein Fluß | der Fluß | Der Fluß ist groß. | 2 | exercise\n')
    for text in ([errors, EARLY] if error_first else [EARLY, errors]):
        assert not send(text)['errors']
    assert not send('@date 2026-12-03\nVTEST | der Fluß | use | pass\n'
                    'VTEST | der Fluß | recognize | pass\n'
                    '@date 2026-12-08\nVTEST | der Fluß | use | pass\n'
                    '@date 2026-12-12\nVTEST | der Fluß | use | pass\n')['errors']
    module = Vocabulary(con, cfg, TODAY)
    word = module.words_at(TODAY)[0]
    for day, box, due, failures in [
        (3, 2, '2026-12-06', 0), (4, 1, '2026-12-04', 1),
        (7, 1, '2026-12-07', 2), (8, 2, '2026-12-11', 2),
        (12, 3, '2026-12-19', 2),
    ]:
        snap = module.snapshot(word, date(2026, 12, day))
        assert (snap['box_use'], snap['due_use'], snap['fails_total']) == (box, due, failures)
        assert (snap['box_recognize'], snap['due_recognize']) == (2, '2026-12-06')
    assert con.execute('SELECT COUNT(*) FROM vocab_reviews').fetchone()[0] == 6


@pytest.mark.parametrize('order,box,due', [
    ('word-error-review', 2, '2026-12-07'),
    ('error-word-review', 2, '2026-12-07'),
    ('word-review-error', 1, '2026-12-04'),
])
def test_same_day_reset_keeps_original_receipt_order(app, order, box, due):
    cfg, con, send = app
    records = dict(word=EARLY, error=LEXICAL_ERROR,
                   review='@date 2026-12-04\nVTEST | der Fluß | use | pass\n')
    steps = order.split('-')
    # In the delayed case, reconciliation runs after the same-batch VTEST exists.
    assert not send(records[steps[0]])['errors']
    assert not send(''.join(records[step] for step in steps[1:]))['errors']
    module = Vocabulary(con, cfg, TODAY)
    with con:
        module.refresh()
        module.refresh()
    word = con.execute('SELECT * FROM vocab_bank').fetchone()
    assert (word['box_use'], word['due_use'], word['passes_total'], word['fails_total']) == (box, due, 1, 1)
    assert con.execute('SELECT COUNT(*) FROM vocab_reviews').fetchone()[0] == 2


def test_reconciliation_uses_recovered_earliest_addition_and_cutoff(app):
    cfg, con, send = app
    assert not send(LATE + LEXICAL_ERROR)['errors']
    module = Vocabulary(con, cfg, TODAY)
    word = module.words_at(TODAY)[0]
    assert module.snapshot(word, TODAY)['fails_total'] == 0
    assert con.execute('SELECT COUNT(*) FROM vocab_reviews').fetchone()[0] == 0
    assert not send(EARLY)['errors']
    # The original bank date remains January; the recovered addition is December.
    word = module.words_at(TODAY)[0]
    assert (word['date'], word['added_date']) == ('2027-01-20', '2026-12-01')
    assert module.snapshot(word, date(2026, 12, 3))['fails_total'] == 0
    assert module.snapshot(word, date(2026, 12, 4))['fails_total'] == 1
    assert con.execute('SELECT COUNT(*) FROM vocab_reviews').fetchone()[0] == 1


@pytest.mark.parametrize('area,code,correct,qualifies', [
    ('vocab', 'V-WRONGWORD', ' DER FLUß ', True),
    ('collocation', 'V-COLLOC', 'der Fluß', True),
    ('vocab', 'V-WRONGWORD', 'der Fluss', False),
    ('vocab', 'V-WRONGWORD', 'Fluß', False),
    ('spelling', 'S-SPELLING', 'der Fluß', False),
    ('preposition', 'P-PREP-FIXED', 'der Fluß', False),
])
def test_reset_reconciliation_keeps_exact_documented_matching(app, area, code, correct, qualifies):
    cfg, con, send = app
    error = f'@date 2026-12-04\nERR | {area} | {code} | wrong | {correct} | Satz. | 1\n'
    assert not send(error + EARLY)['errors']
    word = con.execute('SELECT * FROM vocab_bank').fetchone()
    assert word['due_use'] == ('2026-12-04' if qualifies else '2026-12-02')
    assert word['fails_total'] == int(qualifies)


def test_implicit_reset_is_not_a_real_vtest_attempt(app):
    cfg, con, send = app
    assert not send(LEXICAL_ERROR.replace('2026-12-04', '2026-12-12') + EARLY)['errors']
    metrics = month_metrics(con, cfg, date(2026, 12, 1), TODAY)['vocabulary']
    assert metrics['retention'] == {7: None, 30: None}
    assert not send('@date 2026-12-13\nVTEST | der Fluß | use | fail\n')['errors']
    word = con.execute('SELECT * FROM vocab_bank').fetchone()
    assert (word['box_use'], word['due_use'], word['fails_total']) == (1, '2026-12-14', 2)


def test_same_day_reconciled_reset_precedes_retention_attempt(app):
    cfg, con, send = app
    assert not send(LEXICAL_ERROR.replace('2026-12-04', '2026-12-12'))['errors']
    assert not send(EARLY + '@date 2026-12-12\nVTEST | der Fluß | use | pass\n')['errors']
    metrics = month_metrics(con, cfg, date(2026, 12, 1), TODAY)['vocabulary']
    # The implicit failure breaks the 11-day gap before this real, same-day test.
    assert metrics['retention'] == {7: None, 30: None}
