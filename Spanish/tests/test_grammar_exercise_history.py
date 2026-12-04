from datetime import date

import pytest

from lang_tracker.cli import doctor
from lang_tracker.config import load_config
from lang_tracker.inbox import ingest
from lang_tracker.modules.grammar import Grammar


TODAY = date(2027, 1, 31)
ERROR = '@date 2026-12-01\nERR | grammar | G-SER-ESTAR | soy cansado | estoy cansado | Estoy cansado. | 1\n'
EXERCISES = ('@date 2026-12-10\nEXERCISE | grammar | G-SER-ESTAR | 9 | 10\n'
             '@date 2026-12-17\nEXERCISE | grammar | G-SER-ESTAR | 10 | 10\n')


def send(app, text, today=TODAY):
    cfg, db = app
    (cfg['_root'] / 'inbox.txt').write_text(text, encoding='utf-8')
    result = ingest(cfg, db, today)
    assert not result['errors']
    return result


@pytest.mark.parametrize('order', ['chronological', 'exercises_first', 'one_batch'])
def test_exercise_evidence_replays_backdated_errors_and_is_idempotent(app, order):
    cfg, db = app
    batches = {'chronological': [ERROR, EXERCISES], 'exercises_first': [EXERCISES, ERROR],
               'one_batch': [EXERCISES + ERROR]}[order]
    for batch in batches:
        send(app, batch)
    item = dict(db.execute('SELECT * FROM error_items').fetchone())
    assert (item['status'], item['last_fail'], item['last_pass'], item['fail_count_total']) == (
        'FIXED', '2026-12-01', '2026-12-17', 1)
    assert not Grammar(db, cfg, TODAY).rankings()['grammar']
    assert [r[0] for r in db.execute("SELECT date FROM errors WHERE result='pass' ORDER BY date")] == [
        '2026-12-10', '2026-12-17']
    before = [tuple(r) for r in db.execute('SELECT * FROM errors ORDER BY id')]
    history = [tuple(r) for r in db.execute('SELECT * FROM error_status_history ORDER BY id')]
    module = Grammar(db, cfg, TODAY)
    with db:
        module.refresh()
        module.refresh()
    result = send(app, ERROR + EXERCISES)
    assert result['duplicates'] == 3 and not result['added']
    assert [tuple(r) for r in db.execute('SELECT * FROM errors ORDER BY id')] == before
    assert [tuple(r) for r in db.execute('SELECT * FROM error_status_history ORDER BY id')] == history
    assert db.execute('SELECT COUNT(*) FROM level_history').fetchone()[0] == 0
    assert load_config(cfg['_root'])['levels'] == cfg['levels']
    assert not doctor(cfg, db)


@pytest.mark.parametrize('exercises,last_pass', [
    (EXERCISES.replace('| 9 | 10', '| 8 | 10'), '2026-12-17'),
    (EXERCISES.replace('2026-12-17', '2026-12-16'), '2026-12-16'),
    (EXERCISES.replace('2026-12-10', '2026-11-30'), '2026-12-17'),
    (EXERCISES.replace('EXERCISE | grammar', 'EXERCISE | writing'), None),
])
def test_only_qualifying_spaced_exercises_after_failure_count(app, exercises, last_pass):
    cfg, db = app
    send(app, exercises)
    send(app, ERROR)
    item = db.execute('SELECT * FROM error_items').fetchone()
    assert (item['status'], item['last_pass']) == ('NEW', last_pass)


@pytest.mark.parametrize('later_first', [False, True])
def test_newer_failure_invalidates_older_passes_and_preserves_reopen(app, later_first):
    cfg, db = app
    newer = '@date 2027-01-05\nERR | grammar | G-SER-ESTAR | soy feliz | estoy feliz | Estoy feliz. | 1\n'
    for batch in ([EXERCISES, newer, ERROR] if later_first else [ERROR, EXERCISES, newer]):
        send(app, batch)
    item = db.execute('SELECT * FROM error_items').fetchone()
    assert (item['status'], item['last_fail'], item['reopened_count']) == ('REOPENED', '2027-01-05', 1)
    with db:
        Grammar(db, cfg, date(2027, 2, 10)).refresh()
    assert db.execute('SELECT status FROM error_items').fetchone()[0] == 'REOPENED'
    with db:
        Grammar(db, cfg, date(2026, 12, 28)).refresh()
    assert db.execute('SELECT status FROM error_items').fetchone()[0] == 'NEW'


def test_refresh_repairs_legacy_missing_evidence_without_reimport(app):
    cfg, db = app
    send(app, ERROR + EXERCISES)
    with db:
        db.execute("DELETE FROM errors WHERE result='pass'")
        db.execute("UPDATE error_items SET status='NEW',last_pass=NULL")
    with db:
        Grammar(db, cfg, TODAY).refresh()
    item = db.execute('SELECT * FROM error_items').fetchone()
    assert (item['status'], item['last_pass']) == ('FIXED', '2026-12-17')
    assert db.execute('SELECT COUNT(*) FROM inbox_records').fetchone()[0] == 3


def test_stale_first_seen_does_not_hide_backdated_failure(app):
    cfg, db = app
    newer = '@date 2027-01-05\nERR | grammar | G-SER-ESTAR | soy feliz | estoy feliz | Estoy feliz. | 1\n'
    send(app, newer + EXERCISES + ERROR, date(2026, 12, 29))
    item = db.execute('SELECT * FROM error_items').fetchone()
    assert (item['status'], item['first_seen'], item['last_fail']) == ('FIXED', '2026-12-01', '2026-12-01')


def test_lexical_code_does_not_match_phrase_and_pass_ambiguity_is_preserved(app):
    cfg, db = app
    send(app, '@date 2026-12-01\nERR | spelling | S-ACCENT | esta | está | Está aquí. | 1\n'
         'ERR | spelling | S-ACCENT | mas | más | Más café. | 1\n')
    send(app, EXERCISES.replace('G-SER-ESTAR', 'S-ACCENT'))
    assert db.execute("SELECT COUNT(*) FROM errors WHERE result='pass'").fetchone()[0] == 0
    # An exact grammar key and a normalized lexical key can both match; EXERCISE
    # covers both, whereas a standalone PASS must still be unambiguous.
    send(app, ERROR + '@date 2026-12-02\nERR | vocab | V-WRONGWORD | g-ser-estar | estar | Estoy aquí. | 1\n'
         + EXERCISES)
    assert db.execute("SELECT COUNT(*) FROM errors WHERE result='pass'").fetchone()[0] == 4
    (cfg['_root'] / 'inbox.txt').write_text('@date 2026-12-18\nPASS | G-SER-ESTAR | exercise\n', encoding='utf-8')
    result = ingest(cfg, db, TODAY)
    assert len(result['errors']) == 1 and not result['added']
    assert 'PASS' in (cfg['_root'] / 'inbox.txt').read_text(encoding='utf-8')


def test_separate_pass_on_exercise_day_cannot_replace_spaced_practice(app):
    cfg, db = app
    send(app, ERROR)
    send(app, '@date 2026-12-10\nEXERCISE | grammar | G-SER-ESTAR | 9 | 10\n'
         'PASS | G-SER-ESTAR | writing\n')
    with db:
        Grammar(db, cfg, TODAY).refresh()
        Grammar(db, cfg, TODAY).refresh()
    assert db.execute('SELECT status FROM error_items').fetchone()[0] == 'NEW'
    assert db.execute("SELECT COUNT(*) FROM errors WHERE result='pass'").fetchone()[0] == 2


def test_obsolete_legacy_derived_pass_is_removed_without_touching_standalone_pass(app):
    cfg, db = app
    send(app, ERROR + '@date 2026-12-10\nPASS | G-SER-ESTAR | exercise\n'
         '@date 2026-11-30\nEXERCISE | grammar | G-SER-ESTAR | 9 | 10\n')
    item = dict(db.execute('SELECT * FROM error_items').fetchone())
    exercise = dict(db.execute('SELECT * FROM exercises').fetchone())
    # Simulate a legacy pass tied to an exercise before the first actual failure.
    with db:
        Grammar(db, cfg, TODAY)._pass(item, 'exercise',
            {k: exercise[k] for k in ('date', 'level', 'line_hash')}, ':' + str(item['id']))
    with db:
        Grammar(db, cfg, TODAY).refresh()
    assert [tuple(r) for r in db.execute("SELECT date,source FROM errors WHERE result='pass'")] == [
        ('2026-12-10', 'exercise')]


def test_recovered_practice_carries_across_levels(app):
    cfg, db = app
    cfg['levels']['grammar'] = 'B1'
    send(app, EXERCISES)
    cfg['levels']['grammar'] = 'A1'
    send(app, ERROR)
    item = db.execute('SELECT * FROM error_items').fetchone()
    assert (item['status'], item['level_first_seen']) == ('FIXED', 'A1')
    assert [r[0] for r in db.execute("SELECT level FROM errors WHERE result='pass'")] == ['B1', 'B1']
    assert db.execute('SELECT COUNT(*) FROM level_history').fetchone()[0] == 0
