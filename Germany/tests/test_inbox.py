from datetime import date
import sqlite3
import pytest


def test_init_idempotent_and_ingest_keeps_errors_and_dates(tmp_path):
    from lang_tracker.cli import initialize
    from lang_tracker.inbox import ingest
    root = tmp_path / 'Germany'
    initialize(root)
    config = (root / 'config.yaml').read_bytes()
    marker = root / 'Grammar/A1/notes.md'
    marker.write_text('giữ tôi', encoding='utf-8')
    initialize(root)
    assert (root / 'config.yaml').read_bytes() == config
    assert marker.read_text(encoding='utf-8') == 'giữ tôi'
    good = 'ERR | grammar | G-CASE-DAT | mit der Mann | mit dem Mann | Ich spreche mit dem Mann. | 1'
    bad = 'ERR | grammar | G-TENSE-PRESENT | a | b | c | 1'
    (root / 'inbox.txt').write_text('\ufeff@date 2026-10-01\r\n' + good + '\r\n' + good + '\r\n' + bad, encoding='utf-8')
    result = ingest(root, date(2026, 11, 28))
    assert result['added']['ERR'] == 1
    assert result['duplicates'] == 1
    assert len(result['errors']) == 1
    left = (root / 'inbox.txt').read_text(encoding='utf-8')
    assert bad in left and good not in left and '@date 2026-10-01' in left
    assert 'G-TENSE-PRESENT' in (root / 'data/inbox_errors.txt').read_text(encoding='utf-8')
    assert good in (root / 'data/inbox_archive/2026-11-28.txt').read_text(encoding='utf-8')
    con = sqlite3.connect(root / 'data/tracker.db')
    assert con.execute('select date from errors').fetchone() == ('2026-10-01',)
    (root / 'inbox.txt').write_text('@date 2026-10-01\n' + good, encoding='utf-8')
    assert ingest(root, date(2026, 11, 29))['duplicates'] == 1
    assert con.execute('select count(*) from errors').fetchone()[0] == 1
    con.close()


def test_transaction_rollback_preserves_inbox(tmp_path):
    from lang_tracker.cli import initialize
    from lang_tracker.inbox import ingest
    root = tmp_path / 'Germany'
    initialize(root)
    text = 'ERR | grammar | G-CASE-DAT | a | b | c | 1\nERR | grammar | G-ART-MISSING | x | y | z | 1\n'
    (root / 'inbox.txt').write_text(text, encoding='utf-8')
    con = sqlite3.connect(root / 'data/tracker.db')
    con.execute("CREATE TRIGGER reject_error BEFORE INSERT ON errors WHEN NEW.code='G-ART-MISSING' BEGIN SELECT RAISE(ABORT,'test rollback'); END")
    con.commit()
    with pytest.raises(sqlite3.DatabaseError):
        ingest(root, date(2026,11,28))
    assert (root / 'inbox.txt').read_text(encoding='utf-8') == text
    assert con.execute('select count(*) from errors').fetchone()[0] == 0
    con.close()


def test_invalid_date_blocks_following_records(tmp_path):
    from lang_tracker.cli import initialize
    from lang_tracker.inbox import ingest
    root = tmp_path / 'Germany'
    initialize(root)
    text = '@date 2026-02-31\nERR | grammar | G-CASE-DAT | a | b | c | 1\n'
    (root / 'inbox.txt').write_text(text, encoding='utf-8')
    result = ingest(root, date(2026,11,28))
    assert not result['added']
    assert len(result['errors']) == 2
    assert (root / 'inbox.txt').read_text(encoding='utf-8') == text
