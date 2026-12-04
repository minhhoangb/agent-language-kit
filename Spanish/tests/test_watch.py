from datetime import date
import sys

import pytest

from lang_tracker import inbox, watch


TODAY = date(2026, 12, 4)
A = '@date 2026-12-04\nSPEAK | Familia | 5 | 3 | 3 | 3'
B = '\nSPEAK | Mañana | 4 | 2 | 3 | 3\n'


class FakeClock:
    def __init__(self, stop=15):
        self.now = 0
        self.stop = stop

    def monotonic(self):
        return self.now

    def sleep(self, seconds):
        assert seconds > 0
        self.now += seconds
        if self.now >= self.stop:
            raise KeyboardInterrupt


def install_clock(monkeypatch, stop=15):
    clock = FakeClock(stop)
    monkeypatch.setattr(watch.time, 'monotonic', clock.monotonic)
    monkeypatch.setattr(watch.time, 'sleep', clock.sleep)
    return clock


def test_append_during_ingestion_is_imported_without_another_edit(app, monkeypatch):
    cfg, db = app
    path = cfg['_root'] / 'inbox.txt'
    path.write_text(A, encoding='utf-8')
    clock = install_clock(monkeypatch)
    write = inbox.atomic_write
    appended = False

    def append_before_commit(target, text):
        nonlocal appended
        write(target, text)
        if target.parent.name == 'inbox_archive' and not appended:
            with path.open('a', encoding='utf-8') as handle:
                handle.write(B)
            appended = True

    monkeypatch.setattr(inbox, 'atomic_write', append_before_commit)
    calls, results = [], []

    def receive():
        calls.append(clock.now)
        result = inbox.ingest(cfg, db, TODAY)
        results.append(result)
        if len(results) == 1:
            assert result['added'] == {'SPEAK': 1}
            assert path.read_text(encoding='utf-8') == A + B
            assert (cfg['_root'] / 'data/inbox_pending.json').exists()
        return result.get('inbox_snapshot')

    watch.watch(cfg['_root'], receive)

    assert [row[0] for row in db.execute('SELECT topic FROM speaking_log ORDER BY id')] == [
        'Familia', 'Mañana',
    ]
    assert calls == [3, 7]
    assert results[1]['recovered'] == 1
    assert results[1]['added'] == {'SPEAK': 1}
    assert not path.read_text(encoding='utf-8').strip()
    assert not (cfg['_root'] / 'data/inbox_pending.json').exists()
    assert db.execute('SELECT count(*) FROM inbox_records').fetchone()[0] == 2


@pytest.mark.parametrize('suffix, duplicates', [('', 0), ('\n' + A, 1), ('\nINVALID', 0)])
def test_cleanup_duplicates_and_invalid_lines_do_not_self_trigger(app, monkeypatch, suffix, duplicates):
    cfg, db = app
    path = cfg['_root'] / 'inbox.txt'
    path.write_text(A + suffix, encoding='utf-8')
    clock = install_clock(monkeypatch)
    calls = []

    def receive():
        calls.append(clock.now)
        result = inbox.ingest(cfg, db, TODAY)
        assert result['duplicates'] == duplicates
        return result['inbox_snapshot']

    watch.watch(cfg['_root'], receive)

    assert calls == [3]
    assert db.execute('SELECT count(*) FROM speaking_log').fetchone()[0] == 1
    assert ('INVALID' in path.read_text(encoding='utf-8')) == (suffix == '\nINVALID')
    assert not (cfg['_root'] / 'data/inbox_pending.json').exists()


@pytest.mark.parametrize('receipt', ['', None])
def test_recovery_only_does_not_acknowledge_unimported_content(app, monkeypatch, receipt):
    cfg, db = app
    path = cfg['_root'] / 'inbox.txt'
    path.write_text(A, encoding='utf-8')
    write = inbox.atomic_write

    def fail_cleanup(target, text):
        if target == path:
            raise PermissionError('cleanup interrupted')
        write(target, text)

    monkeypatch.setattr(inbox, 'atomic_write', fail_cleanup)
    with pytest.raises(PermissionError):
        inbox.ingest(cfg, db, TODAY)
    monkeypatch.setattr(inbox, 'atomic_write', write)
    with path.open('a', encoding='utf-8') as handle:
        handle.write(B)
    clock = install_clock(monkeypatch)
    calls = []

    def receive():
        calls.append(clock.now)
        if len(calls) == 1:
            assert inbox.recover_inbox(cfg, db, TODAY) == 1
            assert db.execute('SELECT count(*) FROM speaking_log').fetchone()[0] == 1
            return receipt  # Recovery handled A only; B has not been ingested.
        return inbox.ingest(cfg, db, TODAY)['inbox_snapshot']

    watch.watch(cfg['_root'], receive)

    assert calls == [3, 7]
    assert db.execute('SELECT count(*) FROM speaking_log').fetchone()[0] == 2
    assert db.execute('SELECT count(*) FROM inbox_records').fetchone()[0] == 2
    assert not path.read_text(encoding='utf-8').strip()


def test_unexpected_callback_exception_stops_without_retrying(app, monkeypatch):
    cfg, db = app
    path = cfg['_root'] / 'inbox.txt'
    path.write_text(A, encoding='utf-8')
    clock = install_clock(monkeypatch)
    calls = []

    def fail():
        calls.append(clock.now)
        raise RuntimeError('unexpected callback failure')

    with pytest.raises(RuntimeError, match='unexpected callback failure'):
        watch.watch(cfg['_root'], fail)

    assert calls == [3]
    assert path.read_text(encoding='utf-8') == A
    assert db.execute('SELECT count(*) FROM inbox_records').fetchone()[0] == 0


def test_cli_keeps_edit_after_cleanup_pending_for_another_pass(app, monkeypatch):
    from lang_tracker.cli import main
    from lang_tracker import export_excel

    cfg, db = app
    path = cfg['_root'] / 'inbox.txt'
    path.write_text(A, encoding='utf-8')
    clock = install_clock(monkeypatch)
    export = export_excel.export_all
    calls = []

    def append_after_cleanup(db, cfg):
        calls.append(clock.now)
        result = export(db, cfg)
        if len(calls) == 1:
            assert not path.read_text(encoding='utf-8').strip()
            with path.open('a', encoding='utf-8') as handle:
                handle.write('@date 2026-12-04' + B)
        return result

    monkeypatch.setattr(export_excel, 'export_all', append_after_cleanup)
    argv = ['tracker.py', 'watch']
    monkeypatch.setattr(sys, 'argv', argv)

    assert main(cfg['_root']) == 0
    assert sys.argv is argv
    assert calls == [3, 7]
    assert db.execute('SELECT count(*) FROM speaking_log').fetchone()[0] == 2
    assert db.execute('SELECT count(*) FROM inbox_records').fetchone()[0] == 2


@pytest.mark.parametrize('failure_stage', ['archive', 'cleanup'])
def test_cli_retries_operational_failure_after_debounce(app, monkeypatch, failure_stage):
    from lang_tracker.cli import main

    cfg, db = app
    path = cfg['_root'] / 'inbox.txt'
    path.write_text(A, encoding='utf-8')
    clock = install_clock(monkeypatch)
    write, ingest = inbox.atomic_write, inbox.ingest
    calls = []
    failed = False

    def fail_once(target, text):
        nonlocal failed
        matching = target == path if failure_stage == 'cleanup' else target.parent.name == 'inbox_archive'
        if matching and not failed:
            failed = True
            if failure_stage == 'cleanup':
                with path.open('a', encoding='utf-8') as handle:
                    handle.write(B)
            raise PermissionError('temporary write failure')
        write(target, text)

    def receive(cfg, db, today):
        calls.append(clock.now)
        return ingest(cfg, db, today)

    monkeypatch.setattr(inbox, 'atomic_write', fail_once)
    monkeypatch.setattr(inbox, 'ingest', receive)
    monkeypatch.setattr(sys, 'argv', ['tracker.py', 'watch'])

    assert main(cfg['_root']) == 0
    assert calls == [3, 7]
    expected = 2 if failure_stage == 'cleanup' else 1
    assert db.execute('SELECT count(*) FROM speaking_log').fetchone()[0] == expected
    assert db.execute('SELECT count(*) FROM inbox_records').fetchone()[0] == expected
    assert not path.read_text(encoding='utf-8').strip()
    assert not (cfg['_root'] / 'data/inbox_pending.json').exists()


def test_cli_invalid_record_waits_for_edit_instead_of_retrying(app, monkeypatch):
    from lang_tracker.cli import main

    cfg, db = app
    path = cfg['_root'] / 'inbox.txt'
    path.write_text(A + '\nINVALID', encoding='utf-8')
    clock = install_clock(monkeypatch)
    ingest = inbox.ingest
    calls = []

    def receive(cfg, db, today):
        calls.append(clock.now)
        return ingest(cfg, db, today)

    monkeypatch.setattr(inbox, 'ingest', receive)
    monkeypatch.setattr(sys, 'argv', ['tracker.py', 'watch'])

    assert main(cfg['_root']) == 0
    assert calls == [3]
    assert db.execute('SELECT count(*) FROM speaking_log').fetchone()[0] == 1
    assert 'INVALID' in path.read_text(encoding='utf-8')
