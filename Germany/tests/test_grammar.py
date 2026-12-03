from datetime import date
import sqlite3
import pytest


@pytest.mark.parametrize('events,today,want',[
    ([('2026-10-01','fail')],'2026-10-02','NEW'),
    ([('2026-10-01','fail'),('2026-10-02','fail')],'2026-10-03','ACTIVE'),
    ([('2026-10-01','fail'),('2026-10-08','pass'),('2026-10-15','pass')],'2026-10-29','FIXED'),
    ([('2026-10-01','fail'),('2026-10-08','pass')],'2026-11-01','NEW'),
    ([('2026-10-01','fail'),('2026-10-08','pass'),('2026-10-10','pass')],'2026-11-01','NEW'),
    ([('2026-10-01','fail'),('2026-10-08','pass'),('2026-10-15','pass'),('2026-11-01','fail')],'2026-11-02','REOPENED'),
])
def test_pure_lifecycle(events,today,want,tmp_path):
    from lang_tracker.config import defaults
    from lang_tracker.modules.grammar import lifecycle
    history = [dict(date=d,result=r,severity=1) for d,r in events]
    assert lifecycle(history,date.fromisoformat(today),defaults(tmp_path))['status'] == want


def test_grouping_unicode_and_exercise_passes(tmp_path):
    from lang_tracker.cli import initialize
    from lang_tracker.inbox import ingest
    from lang_tracker.db import connect
    from lang_tracker.config import load_config
    from lang_tracker.modules.grammar import Grammar
    root = tmp_path/'Germany'
    initialize(root)
    (root/'inbox.txt').write_text('''@date 2026-10-01
ERR | grammar | G-CASE-DAT | dem | der | a | 1
ERR | grammar | G-CASE-DAT | den | dem | b | 2
ERR | spelling | S-UMLAUT | uber | über | c | 1
ERR | spelling | S-UMLAUT | UBER | über | d | 1
ERR | spelling | S-UMLAUT | über | über | e | 1
@date 2026-10-08
EXERCISE | grammar | G-CASE-DAT | 9 | 10
@date 2026-10-15
PASS | G-CASE-DAT
''',encoding='utf-8')
    ingest(root,date(2026,10,29))
    con = connect(root)
    rows = con.execute('select * from error_items order by id').fetchall()
    assert len(rows) == 3
    assert rows[0]['fail_count_total'] == 2 and rows[0]['status'] == 'FIXED'
    assert rows[1]['key'] == 'uber' and rows[1]['fail_count_total'] == 2
    assert rows[2]['key'] == 'über' and rows[2]['fail_count_total'] == 1
    grammar = Grammar(con,load_config(root),date(2026,10,29))
    assert not grammar.rankings()['grammar']
    assert len(grammar.rankings()['vocabulary']) == 2
    con.close()


def test_pass_requires_existing_unambiguous_item(tmp_path):
    from lang_tracker.cli import initialize
    from lang_tracker.inbox import ingest
    root = tmp_path/'Germany'
    initialize(root)
    (root/'inbox.txt').write_text('PASS | G-CASE-DAT\n',encoding='utf-8')
    result = ingest(root,date(2026,11,28))
    assert len(result['errors']) == 1
    assert 'PASS' in (root/'inbox.txt').read_text(encoding='utf-8')
