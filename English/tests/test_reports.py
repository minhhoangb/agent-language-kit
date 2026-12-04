from copy import deepcopy
from datetime import date
from pathlib import Path

import pytest

from conftest import feed
from english_tracker.reports import monthly_report


@pytest.mark.parametrize('current_level', ['B1', 'C1'])
def test_past_report_keeps_eligibility_after_later_promotion(tracker, current_level):
    cfg, db, _ = tracker
    result = feed(tracker, '@date 2026-11-25\n' + ''.join(
        f'READ | Story {i} | A2 | 100 | 2 | main=1/1\n' for i in range(3)))
    assert result['errors'] == 0 and result['added']['READ'] == 3
    original = monthly_report(cfg, db, date(2026, 11, 30), '2026-11')
    assert 'Đủ điều kiện kiểm tra tại 2026-11-30: reading.' in original
    with db:
        db.execute("INSERT INTO level_history(skill,from_level,to_level,date) VALUES('reading','A2','B1','2026-12-01')")
        if current_level == 'C1':
            db.execute("INSERT INTO level_history(skill,from_level,to_level,date) VALUES('reading','B1','B2','2026-12-02')")
            db.execute("INSERT INTO level_history(skill,from_level,to_level,date) VALUES('reading','B2','C1','2026-12-03')")
    cfg['levels']['reading'] = current_level
    before_cfg = deepcopy(cfg)
    before_file = Path(cfg['_path']).read_bytes()
    before_db = list(db.iterdump())

    regenerated = monthly_report(cfg, db, date(2026, 12, 4), '2026-11')

    assert regenerated == original
    assert cfg == before_cfg
    assert Path(cfg['_path']).read_bytes() == before_file
    assert list(db.iterdump()) == before_db


@pytest.mark.parametrize('month,today,expected', [
    ('2026-10', date(2026, 12, 4), 'grammar A1, vocabulary A2, reading A2, writing B2, listening A1, speaking A2'),
    ('2026-11', date(2026, 12, 4), 'grammar A2, vocabulary B1, reading B1, writing B2, listening A1, speaking A1'),
    ('2026-12', date(2026, 12, 4), 'grammar B1, vocabulary A2, reading B2, writing C1, listening A2, speaking A1'),
    ('2026-12', date(2026, 12, 5), 'grammar B1, vocabulary A2, reading B2, writing C1, listening A2, speaking A2'),
])
def test_report_replays_independent_levels_by_date_and_same_day_order(tracker, month, today, expected):
    cfg, db, _ = tracker
    # Deliberately insert dates out of order; same-day changes follow history ID.
    changes = [
        ('reading', 'B1', 'B2', '2026-12-01'),
        ('grammar', 'A1', 'A2', '2026-11-01'),
        ('reading', 'A2', 'B1', '2026-11-30'),
        ('grammar', 'A2', 'B1', '2026-12-01'),
        ('vocabulary', 'A2', 'B1', '2026-11-10'),
        ('vocabulary', 'B1', 'A2', '2026-12-01'),
        ('writing', 'B2', 'C1', '2026-12-04'),
        ('listening', 'A1', 'A2', '2026-12-04'),
        ('speaking', 'A2', 'B1', '2026-11-30'),
        ('speaking', 'B1', 'A2', '2026-11-30'),
        ('speaking', 'A2', 'A1', '2026-11-30'),
        ('speaking', 'A1', 'A2', '2026-12-05'),
    ]
    with db:
        db.executemany('INSERT INTO level_history(skill,from_level,to_level,date) VALUES(?,?,?,?)', changes)
    cfg['levels'] = dict(grammar='B1', vocabulary='A2', reading='B2', writing='C1', listening='A2', speaking='A2')

    report = monthly_report(cfg, db, today, month)

    cutoff = {'2026-10': date(2026, 10, 31), '2026-11': date(2026, 11, 30)}.get(month, today)
    assert f'Mức tại {cutoff}: {expected}' in report
    assert f'Đủ điều kiện kiểm tra tại {cutoff}:' in report


def test_report_without_level_history_falls_back_to_config(tracker):
    cfg, db, _ = tracker
    cfg['levels'] = dict(grammar='A1', vocabulary='B1', reading='B2', writing='C1', listening='A2', speaking='A1')

    report = monthly_report(cfg, db, date(2026, 12, 4), '2026-11')

    assert 'Mức tại 2026-11-30: grammar A1, vocabulary B1, reading B2, writing C1, listening A2, speaking A1' in report
    assert 'chưa có lịch sử đổi mức dùng mức cấu hình hiện tại' in report


@pytest.mark.parametrize('level,count', [(None, 4), ('A2', 3), ('B1', 1)])
def test_report_level_filter_does_not_replace_historical_levels(tracker, level, count):
    cfg, db, _ = tracker
    feed(tracker, '@date 2026-11-25\n' + ''.join(
        f'READ | A2 story {i} | A2 | 100 | 2 | main=1/1\n' for i in range(3)))
    cfg['levels']['reading'] = 'B1'
    assert feed(tracker, '@date 2026-11-26\nREAD | B1 story | B1 | 100 | 2 | main=1/1\n')['errors'] == 0
    with db:
        db.execute("INSERT INTO level_history(skill,from_level,to_level,date) VALUES('reading','A2','B1','2026-12-01')")

    report = monthly_report(cfg, db, date(2026, 12, 4), '2026-11', level)

    assert f'Bài: {count}/0;' in report
    assert 'reading A2' in report
    assert 'Đủ điều kiện kiểm tra tại 2026-11-30: reading.' in report
    suffix = '-' + level if level else ''
    assert (Path(cfg['root']) / 'progress' / f'report-2026-11{suffix}.md').read_text(encoding='utf-8') == report
