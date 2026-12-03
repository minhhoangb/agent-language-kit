from datetime import date
import pytest
from conftest import feed


@pytest.mark.parametrize('events,today,expected', [
    ([('2026-10-01', 'fail')], '2026-10-01', 'NEW'),
    ([('2026-10-01', 'fail'), ('2026-10-02', 'fail')], '2026-10-02', 'ACTIVE'),
    ([('2026-10-01', 'fail'), ('2026-10-02', 'pass'), ('2026-10-09', 'pass')], '2026-10-30', 'FIXED'),
    ([('2026-10-01', 'fail'), ('2026-10-02', 'pass'), ('2026-10-09', 'pass'), ('2026-11-10', 'fail')], '2026-11-10', 'REOPENED'),
    ([('2026-10-01', 'fail'), ('2026-10-02', 'fail'), ('2026-10-09', 'pass')], '2026-11-10', 'ACTIVE'),
    ([('2026-10-01', 'fail'), ('2026-10-02', 'pass'), ('2026-10-08', 'pass')], '2026-11-10', 'NEW'),
])
def test_pure_lifecycle(events, today, expected):
    from english_tracker.modules.grammar import calculate_status
    from english_tracker.config import DEFAULTS
    history = [dict(date=d, result=r) for d, r in events]
    assert calculate_status(history, date.fromisoformat(today), DEFAULTS['grammar']) == expected


def test_separate_rankings_and_exercise_pass(tracker):
    from english_tracker.modules.grammar import TrackerModule
    result = feed(tracker, '@date 2026-10-01\nERR | grammar | G-SVA | he go | he goes | he go home | 2\nERR | vocab | V-WRONGWORD | BIG Rain | heavy rain | big rain | 1\n@date 2026-10-02\nEXERCISE | grammar | G-SVA | 9 | 10\n@date 2026-10-09\nPASS | G-SVA\n')
    assert result['errors'] == 0
    cfg, db, today = tracker
    module = TrackerModule(cfg, db, today)
    assert db.execute("select status from error_items where key='G-SVA'").fetchone()[0] == 'FIXED'
    assert module.rankings()['grammar'] == []
    assert module.rankings()['vocabulary'][0]['key'] == 'big rain'


def test_unknown_pass_kept(tracker):
    assert feed(tracker, 'PASS | missing\n')['errors'] == 1
