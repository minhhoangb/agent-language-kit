from datetime import date
import pytest

def event(day, result='fail', **extra):
    return {'date': day, 'result': result, 'severity': 1, **extra}

@pytest.mark.parametrize('events,today,expected', [
    ([event('2026-01-01')], '2026-01-02', 'NEW'),
    ([event('2026-01-01'), event('2026-01-02')], '2026-01-03', 'ACTIVE'),
    ([event('2026-01-01'), event('2026-01-02'), event('2026-01-10','pass'), event('2026-01-17','pass')], '2026-01-30', 'FIXED'),
    ([event('2026-01-01'), event('2026-01-02'), event('2026-01-10','pass')], '2026-02-20', 'ACTIVE'),
    ([event('2026-01-01'), event('2026-01-02'), event('2026-01-10','pass'), event('2026-01-16','pass')], '2026-02-20', 'ACTIVE'),
    ([event('2026-01-01'), event('2026-01-02'), event('2026-01-10','pass'), event('2026-01-17','pass'), event('2026-02-01')], '2026-02-01', 'REOPENED'),
])
def test_lifecycle(events, today, expected):
    from lang_tracker.modules.grammar import lifecycle
    from lang_tracker.config import DEFAULTS
    assert lifecycle(events, date.fromisoformat(today), DEFAULTS['grammar']) == expected

def test_key_grouping_accents_and_exercise_pass(app):
    from lang_tracker.inbox import ingest
    from lang_tracker.modules.grammar import Grammar
    cfg, db = app
    inbox = cfg['_root'] / 'inbox.txt'
    inbox.write_text('''@date 2026-01-01
ERR | grammar | G-SER-ESTAR | soy feliz | estoy feliz | Estoy feliz. | 1
ERR | grammar | G-SER-ESTAR | es cansado | está cansado | Está cansado. | 2
ERR | spelling | S-ACCENT | esta | está | Está aquí. | 1
ERR | spelling | S-ACCENT | ESTA | está | Ella está aquí. | 1
ERR | spelling | S-ACCENT | está | esta | Esta casa. | 1
@date 2026-01-10
EXERCISE | grammar | G-SER-ESTAR | 9 | 10
@date 2026-01-17
PASS | G-SER-ESTAR | exercise
''', encoding='utf-8')
    ingest(cfg, db, date(2026,1,30))
    items = [dict(r) for r in db.execute('select * from error_items')]
    assert len(items) == 3
    gram = next(r for r in items if r['area'] == 'grammar')
    assert gram['status'] == 'FIXED' and gram['fail_count_total'] == 2
    assert sorted(r['fail_count_total'] for r in items if r['area'] == 'spelling') == [1,2]
    assert len(Grammar(db,cfg,date(2026,1,30)).plan_items()['vocabulary']) == 2
    inbox.write_text('@date 2026-02-01\nERR | grammar | G-SER-ESTAR | soy | estoy | Estoy aquí. | 1', encoding='utf-8')
    ingest(cfg,db,date(2026,2,1))
    row = db.execute('select * from error_items where area="grammar"').fetchone()
    assert row['status'] == 'REOPENED' and row['reopened_count'] == 1

def test_priority_and_practicing_expiry(app):
    from lang_tracker.modules.grammar import priority, lifecycle
    cfg, _ = app
    events = [event('2026-01-30',severity=2), event('2026-01-31')]
    assert priority(events, 'REOPENED', date(2026,2,1), cfg['grammar']) == 17
    assert lifecycle(events,date(2026,2,1),cfg['grammar'], '2026-01-26') == 'PRACTICING'
    assert lifecycle(events,date(2026,2,2),cfg['grammar'], '2026-01-26') == 'ACTIVE'

def test_unknown_pass_retained(app):
    from lang_tracker.inbox import ingest
    cfg, db = app
    p=cfg['_root']/'inbox.txt'
    p.write_text('PASS | never_seen | exercise',encoding='utf-8')
    assert len(ingest(cfg,db,date(2026,1,1))['errors']) == 1
    assert db.execute('select count(*) from inbox_records').fetchone()[0] == 0
