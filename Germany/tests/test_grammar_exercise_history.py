from datetime import date
from pathlib import Path

import pytest

from lang_tracker.cli import doctor, initialize
from lang_tracker.config import load_config
from lang_tracker.db import connect
from lang_tracker.inbox import ingest
from lang_tracker.modules.grammar import Grammar


TODAY = date(2027, 1, 31)
ERROR = '@date 2026-12-01\nERR | grammar | G-CASE-DAT | der | dem | Mit dem Mann. | 1\n'
EXERCISES = ('@date 2026-12-10\nEXERCISE | grammar | G-CASE-DAT | 9 | 10\n'
             '@date 2026-12-17\nEXERCISE | grammar | G-CASE-DAT | 10 | 10\n')


@pytest.fixture
def app(tmp_path):
    initialize(tmp_path)
    cfg = load_config(tmp_path)
    con = connect(tmp_path)

    def send(text):
        (tmp_path / 'inbox.txt').write_text(text, encoding='utf-8')
        result = ingest(tmp_path, TODAY)
        assert not result['errors']
        return result

    yield cfg, con, send
    con.close()


@pytest.mark.parametrize('order', ['chronological', 'exercises_first', 'one_batch'])
def test_exercise_evidence_replays_backdated_errors_and_is_idempotent(app, order):
    cfg, con, send = app
    batches = {'chronological': [ERROR, EXERCISES], 'exercises_first': [EXERCISES, ERROR],
               'one_batch': [EXERCISES + ERROR]}[order]
    for batch in batches:
        send(batch)
    item = dict(con.execute('SELECT * FROM error_items').fetchone())
    assert (item['status'], item['last_fail'], item['last_pass'], item['fail_count_total']) == (
        'FIXED', '2026-12-01', '2026-12-17', 1)
    assert not Grammar(con, cfg, TODAY).rankings()['grammar']
    assert [r[0] for r in con.execute("SELECT date FROM errors WHERE result='pass' ORDER BY date")] == [
        '2026-12-10', '2026-12-17']
    before = [tuple(r) for r in con.execute('SELECT * FROM errors ORDER BY id')]
    history = [tuple(r) for r in con.execute('SELECT * FROM error_state_history ORDER BY id')]
    module = Grammar(con, cfg, TODAY)
    with con:
        module.refresh()
        module.refresh()
    result = send(ERROR + EXERCISES)
    assert result['duplicates'] == 3 and not result['added']
    assert [tuple(r) for r in con.execute('SELECT * FROM errors ORDER BY id')] == before
    assert [tuple(r) for r in con.execute('SELECT * FROM error_state_history ORDER BY id')] == history
    assert con.execute('SELECT COUNT(*) FROM level_history').fetchone()[0] == 0
    assert load_config(cfg['root'])['levels'] == cfg['levels']
    assert doctor(cfg['root']) == 0


@pytest.mark.parametrize('exercises,want,last_pass', [
    (EXERCISES.replace('| 9 | 10', '| 8 | 10'), 'NEW', '2026-12-17'),
    (EXERCISES.replace('2026-12-17', '2026-12-16'), 'NEW', '2026-12-16'),
    (EXERCISES.replace('2026-12-10', '2026-11-30'), 'NEW', '2026-12-17'),
    (EXERCISES.replace('EXERCISE | grammar', 'EXERCISE | writing'), 'NEW', None),
])
def test_only_qualifying_spaced_exercises_after_failure_count(app, exercises, want, last_pass):
    cfg, con, send = app
    send(exercises)
    send(ERROR)
    item = con.execute('SELECT * FROM error_items').fetchone()
    assert (item['status'], item['last_pass']) == (want, last_pass)


@pytest.mark.parametrize('later_first', [False, True])
def test_newer_failure_invalidates_older_passes_and_preserves_reopen(app, later_first):
    cfg, con, send = app
    newer = '@date 2027-01-05\nERR | grammar | G-CASE-DAT | den | dem | Mit dem Kind. | 1\n'
    for batch in ([EXERCISES, newer, ERROR] if later_first else [ERROR, EXERCISES, newer]):
        send(batch)
    item = con.execute('SELECT * FROM error_items').fetchone()
    assert (item['status'], item['last_fail'], item['reopened_count']) == ('REOPENED', '2027-01-05', 1)
    with con:
        Grammar(con, cfg, date(2027, 2, 10)).refresh()
    assert con.execute('SELECT status FROM error_items').fetchone()[0] == 'REOPENED'
    with con:
        Grammar(con, cfg, date(2026, 12, 28)).refresh()
    assert con.execute('SELECT status FROM error_items').fetchone()[0] == 'NEW'


def test_backdated_lexical_ambiguity_retracts_only_derived_passes(app):
    cfg, con, send = app
    first = '@date 2026-12-01\nERR | spelling | S-UMLAUT | uber | über | Über uns. | 1\n'
    second = '@date 2026-12-02\nERR | spelling | S-UMLAUT | schon | schön | Schön hier. | 1\n'
    exercises = EXERCISES.replace('G-CASE-DAT', 'S-UMLAUT')
    send(first)
    send(exercises + '@date 2026-12-18\nPASS | uber | writing\n')
    send(second)
    passes = con.execute("SELECT key,source,date FROM errors WHERE result='pass'").fetchall()
    assert [tuple(r) for r in passes] == [('uber', 'writing', '2026-12-18')]
    assert {r[0] for r in con.execute('SELECT status FROM error_items')} == {'NEW'}
    with con:
        Grammar(con, cfg, TODAY).refresh()
    assert con.execute("SELECT COUNT(*) FROM errors WHERE result='pass'").fetchone()[0] == 1


def test_refresh_repairs_legacy_missing_evidence_without_reimport(app):
    cfg, con, send = app
    send(ERROR + EXERCISES)
    with con:
        con.execute("DELETE FROM errors WHERE result='pass'")
        con.execute("UPDATE error_items SET status='NEW',last_pass=NULL")
    with con:
        Grammar(con, cfg, TODAY).refresh()
    item = con.execute('SELECT * FROM error_items').fetchone()
    assert (item['status'], item['last_pass']) == ('FIXED', '2026-12-17')
    assert con.execute('SELECT COUNT(*) FROM inbox_records').fetchone()[0] == 3


def test_separate_pass_on_exercise_day_cannot_replace_spaced_practice(app):
    cfg, con, send = app
    send(ERROR)
    send('@date 2026-12-10\nEXERCISE | grammar | G-CASE-DAT | 9 | 10\n'
         'PASS | G-CASE-DAT | writing\n')
    with con:
        Grammar(con, cfg, TODAY).refresh()
        Grammar(con, cfg, TODAY).refresh()
    assert con.execute('SELECT status FROM error_items').fetchone()[0] == 'NEW'
    assert con.execute("SELECT COUNT(*) FROM errors WHERE result='pass'").fetchone()[0] == 2


def test_ambiguous_exercise_import_still_rejects_and_retains_inbox(app):
    cfg, con, send = app
    send('@date 2026-12-01\nERR | spelling | S-UMLAUT | uber | über | Über uns. | 1\n'
         'ERR | spelling | S-UMLAUT | schon | schön | Schön hier. | 1\n')
    text = '@date 2026-12-10\nEXERCISE | grammar | S-UMLAUT | 9 | 10\n'
    cfg_path = Path(cfg['root']) / 'inbox.txt'
    cfg_path.write_text(text, encoding='utf-8')
    result = ingest(cfg['root'], TODAY)
    assert len(result['errors']) == 1 and not result['added']
    assert 'EXERCISE' in cfg_path.read_text(encoding='utf-8')
    assert con.execute('SELECT COUNT(*) FROM exercises').fetchone()[0] == 0
