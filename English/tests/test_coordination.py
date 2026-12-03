from datetime import date
from pathlib import Path
import pytest
from conftest import feed


def test_plan_unequal_minutes_and_practicing(tracker):
    from english_tracker.reports import weekly_plan, allocations
    feed(tracker, 'ERR | grammar | G-SVA | he go | he goes | test | 1\n')
    cfg, db, today = tracker
    text = weekly_plan(cfg, db, today)
    minutes = allocations(cfg, db, today)
    assert sum(minutes.values()) == 60
    assert minutes['listening'] > minutes['grammar']
    assert len(text.split()) < 650
    assert db.execute('select status from error_items').fetchone()[0] == 'PRACTICING'


def test_promote_guard_confirmation_and_history(tracker):
    from english_tracker.levels import change_level
    from english_tracker.config import load_config
    cfg, db, today = tracker
    with pytest.raises(ValueError, match='test-passed'):
        change_level(cfg, db, today, 'reading', True, False, lambda _: 'y')
    assert not change_level(cfg, db, today, 'reading', True, True, lambda _: 'n')
    assert change_level(cfg, db, today, 'reading', True, True, lambda _: 'y')
    assert load_config(cfg['_path'])['levels']['reading'] == 'B1'
    assert db.execute('select count(*) from level_history').fetchone()[0] == 1
    assert (Path(cfg['root']) / 'Reading/B1/state.md').exists()


def test_export_all_levels_and_locked_file(tracker, monkeypatch):
    from english_tracker.export_excel import export_all
    from openpyxl import load_workbook
    feed(tracker, 'READ | =danger | A2 | 100 | 2 | main=1/1\n')
    cfg, db, today = tracker
    messages = export_all(cfg, db)
    p = Path(cfg['root']) / 'Reading/A2/tracking.xlsx'
    assert p.exists()
    workbook = load_workbook(p)
    sheet = workbook['reading_log']
    headers = [c.value for c in sheet[1]]
    assert sheet.cell(2, headers.index('title') + 1).data_type == 's'
    workbook.close()
    import english_tracker.export_excel as exporter
    original_replace = exporter.os.replace
    def locked_excel(source, target):
        if Path(target).suffix == '.xlsx': raise PermissionError('locked')
        return original_replace(source, target)
    monkeypatch.setattr(exporter.os, 'replace', locked_excel)
    assert any('Excel đang mở' in msg for msg in export_all(cfg, db))
    assert feed(tracker, 'READ | Next | A2 | 100 | 2 | main=1/1\n')['added']['READ'] == 1


def test_backup_readable_and_retention(tracker):
    import sqlite3
    from datetime import timedelta
    from english_tracker.backup import backup
    cfg, db, today = tracker
    for i in range(16): backup(cfg, db, today + timedelta(days=i))
    files = sorted((Path(cfg['root']) / 'data/backups').glob('english-*.db'))
    assert len(files) == 14
    with sqlite3.connect(files[-1]) as restored:
        assert restored.execute('pragma quick_check').fetchone()[0] == 'ok'


def test_report_compact_and_month_validation(tracker):
    from english_tracker.reports import monthly_report
    cfg, db, today = tracker
    assert len(monthly_report(cfg, db, today, '2026-11').split()) < 650
    with pytest.raises(ValueError): monthly_report(cfg, db, today, '2026-99')


def test_week_qualification_uses_history_not_current_boxes(tracker):
    from english_tracker.modules.vocabulary import TrackerModule
    feed(tracker, 'VOCAB | hello | interjection | xin chào | Hello! | A1\nVTEST | hello | use | pass\nVTEST | hello | use | fail\n')
    cfg, db, today = tracker
    cfg['vocabulary']['promote_targets']['A2'] = 1
    assert not any(c[1] for c in TrackerModule(cfg, db, today).eligibility())
