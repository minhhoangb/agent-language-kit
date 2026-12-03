from datetime import date
import pytest


@pytest.fixture
def date_app(tmp_path, capsys):

    from lang_tracker.cli import initialize
    from lang_tracker.config import load_config
    from lang_tracker.db import connect
    from lang_tracker.inbox import ingest
    initialize(tmp_path)
    cfg = load_config(tmp_path)
    db = connect(cfg)
    def send(text, today=date(2026, 11, 28)):
        (tmp_path/'inbox.txt').write_text(text, encoding='utf-8')
        return ingest(cfg, db, today)
    capsys.readouterr()
    yield db, tmp_path, send
    db.close()


def test_undated_records_warn_once_with_effective_date_and_still_deduplicate(date_app, capsys):
    db, root, send = date_app
    text = 'TEST | reading | A2 | pass | first\nTEST | writing | A2 | pass | second'
    result = send(text)
    output = capsys.readouterr().out
    assert 'Cảnh báo' in output and 'thiếu @date' in output
    assert '2026-11-28' in output and '@date YYYY-MM-DD' in output
    assert output.count('thiếu @date') == 1
    assert not result['errors']
    assert [r[0] for r in db.execute('SELECT date FROM level_tests ORDER BY note')] == ['2026-11-28', '2026-11-28']
    result = send('@date 2026-11-28\n' + text, date(2026, 11, 29))
    assert result['duplicates'] == 2
    assert 'thiếu @date' not in capsys.readouterr().out


def test_explicit_dates_are_used_without_missing_date_warning(date_app, capsys):
    db, root, send = date_app
    text = ('\ufeff# imported sessions\n\n@date 2026-11-20\nTEST | reading | A2 | pass | first\n'
            '@date 2026-11-21\nTEST | writing | A2 | pass | second')
    assert not send(text)['errors']
    assert 'thiếu @date' not in capsys.readouterr().out
    assert [r[0] for r in db.execute('SELECT date FROM level_tests ORDER BY note')] == ['2026-11-20', '2026-11-21']


def test_undated_prefix_warns_even_when_later_records_have_date(date_app, capsys):
    db, root, send = date_app
    text = ('# old inbox format\nTEST | reading | A2 | pass | first\n'
            '@date 2026-11-20\nTEST | writing | A2 | pass | second')
    assert not send(text)['errors']
    output = capsys.readouterr().out
    assert output.count('thiếu @date') == 1
    assert '2026-11-28' in output
    assert [r[0] for r in db.execute('SELECT date FROM level_tests ORDER BY note')] == ['2026-11-28', '2026-11-20']


@pytest.mark.parametrize('text', ['', '\ufeff# no records\n\n', '@date 2026-11-20\n# no records'])
def test_no_missing_date_warning_for_inputs_without_records(date_app, capsys, text):
    db, root, send = date_app
    assert not send(text)['errors']
    assert 'thiếu @date' not in capsys.readouterr().out
    assert db.execute('SELECT COUNT(*) FROM level_tests').fetchone()[0] == 0


def test_invalid_directive_blocks_records_without_fallback_warning(date_app, capsys):
    db, root, send = date_app
    text = ('@date 2026-02-30\nTEST | reading | A2 | pass | blocked\n'
            '@date 2026-11-20\nTEST | writing | A2 | pass | saved')
    result = send(text)
    count = len(result['errors']) if isinstance(result['errors'], list) else result['errors']
    assert count == 2
    assert 'thiếu @date' not in capsys.readouterr().out
    assert list(map(tuple, db.execute('SELECT date,note FROM level_tests'))) == [('2026-11-20', 'saved')]
    assert 'blocked' in (root/'inbox.txt').read_text(encoding='utf-8')


def test_retry_after_cleanup_failure_preserves_original_date(date_app, capsys, monkeypatch):
    import lang_tracker.inbox as inbox
    db, root, send = date_app
    original = inbox.atomic_write
    def fail_cleanup(path, text):
        from pathlib import Path
        if Path(path).name == 'inbox.txt':
            raise OSError('simulated cleanup failure')
        return original(path, text)
    monkeypatch.setattr(inbox, 'atomic_write', fail_cleanup)
    text = 'TEST | reading | A2 | pass | first'
    with pytest.raises(OSError, match='simulated cleanup failure'):
        send(text)
    capsys.readouterr()
    monkeypatch.setattr(inbox, 'atomic_write', original)
    result = send(text, date(2026, 11, 29))
    output = capsys.readouterr().out
    assert not result['errors']
    assert result['duplicates'] == 1 or result.get('recovered') == 1
    assert list(map(tuple, db.execute('SELECT date,note FROM level_tests'))) == [('2026-11-28', 'first')]
    if 'thiếu @date' in output:
        warning = next(line for line in output.splitlines() if 'thiếu @date' in line)
        assert '2026-11-28' in warning
        assert '2026-11-29' not in warning


def test_recovery_warns_for_new_undated_records_appended_next_day(date_app, capsys, monkeypatch):
    import lang_tracker.inbox as inbox
    db, root, send = date_app
    original_write = inbox.atomic_write
    def fail_cleanup(path, text):
        from pathlib import Path
        if Path(path).name == 'inbox.txt':
            raise OSError('simulated cleanup failure')
        return original_write(path, text)
    monkeypatch.setattr(inbox, 'atomic_write', fail_cleanup)
    old = 'TEST | reading | A2 | pass | first'
    with pytest.raises(OSError):
        send(old)
    capsys.readouterr()
    monkeypatch.setattr(inbox, 'atomic_write', original_write)
    result = send(old + '\nTEST | writing | A2 | pass | second', date(2026, 11, 29))
    assert not result['errors']
    warnings = [line for line in capsys.readouterr().out.splitlines() if 'thiếu @date' in line]
    assert any('2026-11-29' in line for line in warnings)
    assert list(map(tuple, db.execute('SELECT date,note FROM level_tests ORDER BY note'))) == [
        ('2026-11-28', 'first'), ('2026-11-29', 'second')]
