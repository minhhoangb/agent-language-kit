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


@pytest.mark.parametrize('mixed', [False, True])
def test_rejected_legacy_records_keep_date_after_next_day_correction(date_app, mixed):
    db, root, send = date_app
    bad = ('TEST | reading | A2 | invalid | field\n'
           'WRITE | invalid | 3 | 5 | grammar=3 | grammar | same\n'
           'ISSUE | W-999 | resolved\n')
    good = 'TEST | speaking | A2 | pass | already saved\n' if mixed else ''
    result = send('\ufeff# Keep this comment\n\n' + good + bad, date(2026, 12, 4))
    assert len(result['errors']) == 3
    remaining = (root/'inbox.txt').read_text(encoding='utf-8-sig')
    assert '# Keep this comment\n\n' in remaining
    assert bad in remaining
    corrected = remaining.replace('| invalid | field', '| pass | field').replace(
        'WRITE | invalid |', 'WRITE | 30 |').replace(
        'ISSUE | W-999 | resolved', 'ISSUE | grammar | Old issue | open')
    assert not send(corrected, date(2026, 12, 5))['errors']
    assert [r[0] for r in db.execute('SELECT date FROM level_tests')] == ['2026-12-04'] * (2 if mixed else 1)
    assert db.execute('SELECT date FROM writing_sessions').fetchone()[0] == '2026-12-04'
    assert db.execute('SELECT date FROM inbox_records WHERE tag="ISSUE"').fetchone()[0] == '2026-12-04'
    assert db.execute('SELECT COUNT(*) FROM inbox_records').fetchone()[0] == (4 if mixed else 3)


@pytest.mark.parametrize('failure,mixed', [
    ('inbox_errors.txt', False), ('inbox_errors.txt', True),
    ('inbox.txt', False), ('inbox.txt', True), ('inbox_archive', True)])
def test_rejected_dates_survive_interruption_then_correction(date_app, monkeypatch, mixed, failure):
    import lang_tracker.inbox as inbox
    db, root, send = date_app
    original_write = inbox.atomic_write
    bad = 'TEST | reading | A2 | invalid | rejected\n'
    good = 'TEST | writing | A2 | pass | saved\n' if mixed else ''
    text = good + bad
    def interrupt(path, content):
        if path.name == failure or path.parent.name == failure:
            raise OSError('interrupted date cleanup')
        return original_write(path, content)
    monkeypatch.setattr(inbox, 'atomic_write', interrupt)
    with pytest.raises(OSError, match='interrupted date cleanup'):
        send(text, date(2026, 12, 4))
    assert (root/'data/inbox_pending.json').exists()
    monkeypatch.setattr(inbox, 'atomic_write', original_write)
    assert len(send(text, date(2026, 12, 5))['errors']) == 1
    remaining = (root/'inbox.txt').read_text(encoding='utf-8-sig')
    assert not send(remaining.replace('| invalid |', '| pass |'), date(2026, 12, 5))['errors']
    assert [r[0] for r in db.execute('SELECT date FROM level_tests')] == ['2026-12-04'] * (2 if mixed else 1)
    assert not (root/'data/inbox_pending.json').exists()
    from lang_tracker.config import load_config
    assert not inbox.ingest(load_config(root), db, date(2026, 12, 5))['added']


@pytest.mark.parametrize('mixed', [False, True])
def test_rejected_date_groups_preserve_comments_bom_and_invalid_directive(date_app, mixed):
    db, root, send = date_app
    text = ('\ufeff# Keep accents: á/ñ/ü\n\nTEST | reading | A2 | invalid | legacy\n'
            '@date 2026-12-02\n# second group\nTEST | writing | A2 | invalid | explicit\n'
            '@date nonsense\nTEST | speaking | A2 | pass | blocked\n')
    if mixed:
        text += '@date 2026-12-03\nTEST | listening | A2 | pass | saved\n'
    assert len(send(text, date(2026, 12, 4))['errors']) == 4
    assert (root/'inbox.txt').read_bytes().startswith(b'\xef\xbb\xbf')
    remaining = (root/'inbox.txt').read_text(encoding='utf-8-sig')
    assert '# Keep accents: á/ñ/ü\n\n' in remaining
    assert '# second group\n' in remaining
    assert '@date nonsense\nTEST | speaking | A2 | pass | blocked\n' in remaining
    assert len(send(remaining.replace('| invalid |', '| pass |'), date(2026, 12, 5))['errors']) == 2
    expected = [('2026-12-02', 'explicit'), ('2026-12-04', 'legacy')]
    if mixed:
        expected.append(('2026-12-03', 'saved'))
    assert list(map(tuple, db.execute('SELECT date,note FROM level_tests ORDER BY note'))) == expected


def test_edited_interrupted_inbox_keeps_receipt_and_content(date_app, monkeypatch):
    import lang_tracker.inbox as inbox
    db, root, send = date_app
    original_write = inbox.atomic_write
    def interrupt(path, content):
        if path.name == 'inbox.txt':
            raise OSError('interrupted date cleanup')
        return original_write(path, content)
    monkeypatch.setattr(inbox, 'atomic_write', interrupt)
    with pytest.raises(OSError):
        send('TEST | reading | A2 | invalid | rejected', date(2026, 12, 4))
    journal = root/'data/inbox_pending.json'
    receipt = journal.read_bytes()
    monkeypatch.setattr(inbox, 'atomic_write', original_write)
    corrected = 'TEST | reading | A2 | pass | rejected'
    with pytest.raises(ValueError, match='inbox_pending.json'):
        send(corrected, date(2026, 12, 5))
    assert (root/'inbox.txt').read_text(encoding='utf-8') == corrected
    assert journal.read_bytes() == receipt
    assert not db.execute('SELECT 1 FROM level_tests').fetchone()


@pytest.mark.parametrize('same_record', [False, True])
def test_concurrent_append_keeps_rejected_original_date_and_new_day(date_app, monkeypatch, same_record):
    import lang_tracker.inbox as inbox
    from lang_tracker.config import load_config
    db, root, send = date_app
    original_write = inbox.atomic_write
    old = '\ufeff# Preserve ñ\nTEST | reading | A2 | invalid | old\n'
    new = 'TEST | reading | A2 | invalid | old\n' if same_record else 'TEST | writing | A2 | invalid | new\n'
    def append_during_ingest(path, content):
        if path.name == 'inbox_errors.txt':
            with (root/'inbox.txt').open('a', encoding='utf-8') as stream:
                stream.write(new)
        return original_write(path, content)
    monkeypatch.setattr(inbox, 'atomic_write', append_during_ingest)
    send(old, date(2026, 12, 4))
    assert (root/'inbox.txt').read_text(encoding='utf-8') == old + new
    assert (root/'data/inbox_pending.json').exists()
    monkeypatch.setattr(inbox, 'atomic_write', original_write)
    inbox.ingest(load_config(root), db, date(2026, 12, 5))
    assert (root/'inbox.txt').read_bytes().startswith(b'\xef\xbb\xbf')
    remaining = (root/'inbox.txt').read_text(encoding='utf-8-sig')
    assert not send(remaining.replace('| invalid |', '| pass |'), date(2026, 12, 6))['errors']
    assert list(map(tuple, db.execute('SELECT date,note FROM level_tests ORDER BY date,note'))) == [
        ('2026-12-04', 'old'), ('2026-12-05', 'old' if same_record else 'new')]
