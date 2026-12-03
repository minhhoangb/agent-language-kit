from datetime import date
from pathlib import Path
import pytest
from conftest import feed


def test_archive_failure_preserves_inbox_and_retry_no_duplicates(tracker, monkeypatch):
    import english_tracker.inbox as inbox_module
    cfg, db, today = tracker
    p = Path(cfg['root'])/'inbox.txt'
    p.write_text('TEST | writing | A2 | pass\n', encoding='utf-8')
    original = p.read_bytes()
    write = inbox_module.atomic_write
    def fail_archive(path, text):
        if Path(path).parent.name == 'inbox_archive': raise OSError('đĩa lỗi')
        return write(path,text)
    monkeypatch.setattr(inbox_module,'atomic_write',fail_archive)
    with pytest.raises(OSError): inbox_module.ingest(cfg, db, today)
    assert p.read_bytes() == original
    assert db.execute('select count(*) from level_tests').fetchone()[0] == 1
    monkeypatch.setattr(inbox_module,'atomic_write',write)
    result = inbox_module.ingest(cfg,db,today)
    assert result['duplicates'] == 1 and p.read_text(encoding='utf-8') == ''
    assert db.execute('select count(*) from level_tests').fetchone()[0] == 1


def test_invalid_date_does_not_change_next_records(tracker):
    cfg,db,today = tracker
    r = feed(tracker,'@date 2026-02-30\nTEST | writing | A2 | pass\n@date 2026-11-01\nTEST | reading | A2 | pass\n')
    assert r['errors'] == 2 and r['added']['TEST'] == 1
    assert db.execute('select date from level_tests').fetchone()[0] == '2026-11-01'


def test_config_bad_nested_types_falls_back(tmp_path):
    import yaml
    from english_tracker.config import initialize,load_config
    initialize(tmp_path)
    path = tmp_path/'config.yaml'
    cfg = yaml.safe_load(path.read_text(encoding='utf-8'))
    cfg['grammar']['priority'] = 'sai'; cfg['writing']['recent_sessions'] = -3
    cfg['reading']['ok_unknown_word_ratio'] = ['x',5]
    cfg['vocabulary']['leitner_intervals_days'] = [0,None]
    path.write_text(yaml.safe_dump(cfg),encoding='utf-8')
    with pytest.warns(UserWarning): result = load_config(path)
    assert result['grammar']['priority']['w_fail_7d'] == 3
    assert result['writing']['recent_sessions'] == 5
    assert result['reading']['ok_unknown_word_ratio'] == [.02,.05]
    assert result['vocabulary']['leitner_intervals_days'] == [1,3,7,14,30]


def test_level_change_recovery_after_config_failure(tracker,monkeypatch):
    import english_tracker.levels as levels
    from english_tracker.config import load_config
    cfg,db,today = tracker
    original_write = levels.atomic_write
    def fail_config(path,text):
        if Path(path).name == 'config.yaml': raise PermissionError('locked')
        return original_write(path,text)
    monkeypatch.setattr(levels,'atomic_write',fail_config)
    with pytest.raises(PermissionError): levels.change_level(cfg,db,today,'reading',True,True,lambda _: 'y')
    assert db.execute('select count(*) from level_history').fetchone()[0] == 1
    assert load_config(cfg['_path'])['levels']['reading'] == 'A2'
    monkeypatch.setattr(levels,'atomic_write',original_write)
    assert levels.recover_pending(cfg,db)
    assert load_config(cfg['_path'])['levels']['reading'] == 'B1'
    assert not levels.recover_pending(cfg,db)
