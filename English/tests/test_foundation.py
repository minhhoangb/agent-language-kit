from datetime import date
from pathlib import Path


def test_init_preserves_files(tmp_path):
    from english_tracker.config import initialize, load_config
    initialize(tmp_path)
    marker = tmp_path / 'Grammar/A2/my-notes.md'
    marker.write_text('ghi chú', encoding='utf-8')
    config_before = (tmp_path / 'config.yaml').read_bytes()
    initialize(tmp_path)
    assert marker.read_text(encoding='utf-8') == 'ghi chú'
    assert (tmp_path / 'config.yaml').read_bytes() == config_before
    assert load_config(tmp_path / 'config.yaml')['levels']['listening'] == 'A1'


def test_ingest_valid_invalid_duplicate_and_dates(tmp_path):
    from english_tracker.config import initialize, load_config
    from english_tracker.db import connect
    from english_tracker.inbox import ingest
    initialize(tmp_path)
    cfg = load_config(tmp_path / 'config.yaml')
    inbox = tmp_path / 'inbox.txt'
    inbox.write_text('@date 2026-11-01\nTEST | reading | A2 | pass | tốt\nTEST | reading | A2 | pass | tốt\nBOGUS | x\n', encoding='utf-8-sig')
    with connect(cfg) as db:
        result = ingest(cfg, db, date(2026, 11, 28))
        assert result['added']['TEST'] == 1
        assert result['duplicates'] == 1
        assert result['errors'] == 1
        assert db.execute('select count(*) from inbox_records').fetchone()[0] == 1
    assert '@date 2026-11-01' in inbox.read_text(encoding='utf-8')
    assert 'BOGUS' in inbox.read_text(encoding='utf-8')
    assert 'TEST' not in inbox.read_text(encoding='utf-8')
    assert 'TEST' in (tmp_path / 'data/inbox_archive/2026-11-28.txt').read_text(encoding='utf-8')


def test_transaction_failure_keeps_inbox(tmp_path):
    import pytest
    from english_tracker.config import initialize, load_config
    from english_tracker.db import connect
    from english_tracker.inbox import ingest
    initialize(tmp_path)
    cfg = load_config(tmp_path / 'config.yaml')
    p = tmp_path / 'inbox.txt'
    p.write_text('TEST | reading | A2 | pass\n', encoding='utf-8')
    before = p.read_bytes()
    with connect(cfg) as db:
        db.execute("CREATE TRIGGER stop_write BEFORE INSERT ON inbox_records BEGIN SELECT RAISE(ABORT, 'test'); END")
        with pytest.raises(Exception):
            ingest(cfg, db, date(2026, 11, 28))
        assert db.execute('select count(*) from inbox_records').fetchone()[0] == 0
    assert p.read_bytes() == before
