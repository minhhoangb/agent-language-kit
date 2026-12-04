"""Real spawned processes; pipes control the race, timeouts only bound failures."""
from contextlib import contextmanager, closing
from datetime import date
import multiprocessing
from pathlib import Path
import pytest

from english_tracker.config import initialize, load_config
from english_tracker.db import connect


DAY = date(2026, 11, 28)
FIRST = '@date 2026-11-28\nREAD | first | A2 | 100 | 2 | main=1/1\n'
SECOND = 'READ | second | A2 | 100 | 2 | main=1/1\n'


def _ingest_worker(root, pipe, pause_archive=False):
    import english_tracker.inbox as inbox
    from english_tracker.coordination import ProjectBusy
    cfg = load_config(Path(root) / 'config.yaml')
    original = inbox.atomic_write

    def write(path, text):
        if pause_archive and Path(path).parent.name == 'inbox_archive':
            pipe.send('before_archive')
            assert pipe.recv() == 'continue'
        return original(path, text)

    inbox.atomic_write = write
    with closing(connect(cfg)) as db:
        try:
            result = inbox.ingest(cfg, db, DAY)
            pipe.send(('ok', dict(result)))
        except ProjectBusy as exc:
            pipe.send(('busy', str(exc)))


@contextmanager
def worker(target, *args):
    ctx = multiprocessing.get_context('spawn')
    parent, child = ctx.Pipe()
    process = ctx.Process(target=target, args=(*args, child))
    process.start()
    child.close()
    try:
        yield parent, process
    finally:
        if process.is_alive(): process.terminate()
        process.join(15)
        parent.close()
        assert not process.is_alive()


def receive(pipe):
    assert pipe.poll(20), 'Child did not reach the controlled checkpoint'
    return pipe.recv()


def _paused_ingest(root, pipe):
    _ingest_worker(root, pipe, pause_archive=True)


def test_overlapping_ingest_preserves_both_archive_segments(tmp_path):
    cfg = initialize(tmp_path)
    inbox = tmp_path / 'inbox.txt'
    inbox.write_text(FIRST, encoding='utf-8')
    with worker(_paused_ingest, tmp_path) as (first, process):
        assert receive(first) == 'before_archive'
        # An editor appends a new record after the first process's SQL commit.
        with inbox.open('a', encoding='utf-8') as stream: stream.write(SECOND)
        with worker(_ingest_worker, tmp_path) as (second, _):
            outcome, details = receive(second)
        first.send('continue')
        assert receive(first)[0] == 'ok'
        process.join(15)
        assert process.exitcode == 0
    if outcome == 'busy':
        from english_tracker.inbox import ingest
        with closing(connect(cfg)) as db:
            assert db.execute("SELECT value FROM meta WHERE key='pending_inbox'").fetchone()
            assert ingest(cfg, db, DAY)['added']['READ'] == 1
    with closing(connect(cfg)) as db:
        assert db.execute('SELECT COUNT(*) FROM reading_log').fetchone()[0] == 2
        assert not db.execute("SELECT value FROM meta WHERE key='pending_inbox'").fetchone()
    archive = (tmp_path / 'data/inbox_archive/2026-11-28.txt').read_text(encoding='utf-8')
    assert 'READ | first |' in archive
    assert 'READ | second |' in archive, 'A later archive replacement lost the second committed record'
    assert inbox.read_text(encoding='utf-8') == ''


def _hold_project(root, pipe):
    from english_tracker.coordination import project_lock
    with project_lock(root):
        pipe.send('locked')
        assert pipe.recv() == 'continue'
    pipe.send('released')


@pytest.mark.parametrize('command', [
    ['init'], ['doctor'], ['ingest'], ['status'], ['state', 'reading'],
    ['context', 'writing'], ['plan'], ['report', '2026-11'],
    ['check-level', 'reading'], ['export'], ['backup'],
    ['promote', 'reading', '--test-passed'], ['demote', 'reading'],
])
def test_cli_contention_fails_without_modifying_dataset(tmp_path, capsys, monkeypatch, command):
    from english_tracker.cli import main
    initialize(tmp_path)
    def no_input(_):
        pytest.fail('A conflicting command must not prompt')
    monkeypatch.setattr('builtins.input', no_input)
    with worker(_hold_project, tmp_path) as (pipe, _):
        assert receive(pipe) == 'locked'
        before = {str(p.relative_to(tmp_path)): p.read_bytes() for p in tmp_path.rglob('*') if p.is_file() and p.name != '.tracker.lock'}
        result = main(['--config', str(tmp_path / 'config.yaml'), *command])
        after = {str(p.relative_to(tmp_path)): p.read_bytes() for p in tmp_path.rglob('*') if p.is_file() and p.name != '.tracker.lock'}
        assert result == 1
        assert 'lệnh khác' in capsys.readouterr().err
        assert after == before


@pytest.mark.parametrize('operation', ['backup', 'recover_pending', 'write_history'])
def test_direct_shared_file_operations_reject_contention(tracker, operation):
    from english_tracker.coordination import ProjectBusy
    from english_tracker import backup, levels
    cfg, db, today = tracker
    with worker(_hold_project, cfg['root']) as (pipe, _):
        assert receive(pipe) == 'locked'
        with pytest.raises(ProjectBusy):
            if operation == 'backup': backup.backup(cfg, db, today, force=True)
            else: getattr(levels, operation)(cfg, db)


def test_archive_exception_releases_lock_and_preserves_recovery(tracker, monkeypatch):
    import english_tracker.inbox as inbox
    cfg, db, today = tracker
    root = Path(cfg['root'])
    (root / 'inbox.txt').write_text(FIRST, encoding='utf-8')
    original = inbox.atomic_write
    def fail_archive(path, text):
        if Path(path).parent.name == 'inbox_archive': raise OSError('archive failure')
        return original(path, text)
    monkeypatch.setattr(inbox, 'atomic_write', fail_archive)
    with pytest.raises(OSError, match='archive failure'): inbox.ingest(cfg, db, today)
    assert db.execute("SELECT value FROM meta WHERE key='pending_inbox'").fetchone()
    with worker(_ingest_worker, root) as (pipe, _):
        outcome, result = receive(pipe)
        assert outcome == 'ok'
        assert result['duplicates'] == 1
    assert 'READ | first |' in (root / 'data/inbox_archive/2026-11-28.txt').read_text(encoding='utf-8')
    assert not db.execute("SELECT value FROM meta WHERE key='pending_inbox'").fetchone()


def test_terminated_ingest_releases_lock_and_can_recover(tmp_path):
    cfg = initialize(tmp_path)
    (tmp_path / 'inbox.txt').write_text(FIRST, encoding='utf-8')
    with worker(_paused_ingest, tmp_path) as (pipe, process):
        assert receive(pipe) == 'before_archive'
        process.terminate()
        process.join(15)
    with worker(_ingest_worker, tmp_path) as (pipe, _):
        outcome, result = receive(pipe)
        assert outcome == 'ok'
        assert result['duplicates'] == 1
    with closing(connect(cfg)) as db:
        assert db.execute('SELECT COUNT(*) FROM reading_log').fetchone()[0] == 1
        assert not db.execute("SELECT value FROM meta WHERE key='pending_inbox'").fetchone()
    assert (tmp_path / 'inbox.txt').read_text(encoding='utf-8') == ''


def test_other_project_root_remains_independent(tmp_path):
    first = tmp_path / 'first'
    second = tmp_path / 'second'
    initialize(first)
    cfg = initialize(second)
    (second / 'inbox.txt').write_text(FIRST, encoding='utf-8')
    with worker(_hold_project, first) as (pipe, _):
        assert receive(pipe) == 'locked'
        with worker(_ingest_worker, second) as (other, _):
            assert receive(other)[0] == 'ok'
    with closing(connect(cfg)) as db:
        assert db.execute('SELECT COUNT(*) FROM reading_log').fetchone()[0] == 1


def test_level_confirmation_does_not_hold_lock_or_accept_stale_level(tracker):
    from english_tracker.levels import change_level
    cfg, db, today = tracker
    def confirm(_):
        # Another process can work while the user considers the question.
        with worker(_hold_project, cfg['root']) as (pipe, _):
            assert receive(pipe) == 'locked'
        # Simulate a confirmed level change in another process during the prompt.
        with worker(_promote_worker, cfg['root']) as (pipe, _):
            assert receive(pipe) == 'changed'
        return 'y'
    with pytest.raises(ValueError, match='đã thay đổi'):
        change_level(cfg, db, today, 'reading', True, True, confirm)
    assert load_config(cfg['_path'])['levels']['reading'] == 'B1'
    assert db.execute('SELECT COUNT(*) FROM level_history').fetchone()[0] == 1


def _promote_worker(root, pipe):
    from english_tracker.levels import change_level
    cfg = load_config(Path(root) / 'config.yaml')
    with closing(connect(cfg)) as db:
        change_level(cfg, db, DAY, 'reading', True, True, lambda _: 'y')
    pipe.send('changed')


def test_level_recovery_excludes_ingest_and_releases_after_exception(tracker, monkeypatch):
    import english_tracker.levels as levels
    cfg, db, today = tracker
    root = Path(cfg['root'])
    (root / 'inbox.txt').write_text(FIRST, encoding='utf-8')
    original = levels.atomic_write
    outcomes = []
    def interrupt_config(path, text):
        if Path(path) == Path(cfg['_path']):
            with worker(_ingest_worker, root) as (pipe, _):
                outcomes.append(receive(pipe)[0])
            raise OSError('config failure')
        return original(path, text)
    monkeypatch.setattr(levels, 'atomic_write', interrupt_config)
    with pytest.raises(OSError, match='config failure'):
        levels.change_level(cfg, db, today, 'reading', True, True, lambda _: 'y')
    assert outcomes == ['busy']
    assert db.execute("SELECT value FROM meta WHERE key='pending_level'").fetchone()
    monkeypatch.setattr(levels, 'atomic_write', original)
    from english_tracker.cli import main
    assert main(['--config', cfg['_path'], 'ingest']) == 0
    assert load_config(cfg['_path'])['levels']['reading'] == 'B1'
    assert db.execute('SELECT level FROM reading_log').fetchone()[0] == 'B1'
    assert not db.execute("SELECT value FROM meta WHERE key='pending_level'").fetchone()


def _watch_worker(root, pipe):
    from english_tracker.cli import watch
    cfg = load_config(Path(root) / 'config.yaml')
    cfg['system']['watch_quiet_seconds'] = 0
    now = [0]
    def sleep(_):
        pipe.send('idle')
        action = pipe.recv()
        if action == 'stop': raise KeyboardInterrupt
        assert action == 'continue'
        now[0] += 10
        cfg['system']['watch_quiet_seconds'] = 0
    with closing(connect(cfg)) as db:
        result = watch(cfg, db, clock=lambda: now[0], sleep=sleep)
    pipe.send(('stopped', result))


def test_watch_retries_contention_and_reloads_levels_while_idle(tmp_path, monkeypatch):
    from english_tracker.cli import main
    cfg = initialize(tmp_path)
    (tmp_path / 'inbox.txt').write_text(FIRST, encoding='utf-8')
    with worker(_hold_project, tmp_path) as (holder, _):
        assert receive(holder) == 'locked'
        with worker(_watch_worker, tmp_path) as (watcher, process):
            assert receive(watcher) == 'idle'
            with closing(connect(cfg)) as db:
                assert db.execute('SELECT COUNT(*) FROM reading_log').fetchone()[0] == 0
            holder.send('continue')
            assert receive(holder) == 'released'
            monkeypatch.setattr('builtins.input', lambda _: 'y')
            assert main(['--config', cfg['_path'], 'promote', 'reading', '--test-passed']) == 0
            watcher.send('continue')
            assert receive(watcher) == 'idle'
            with closing(connect(cfg)) as db:
                assert [r[0] for r in db.execute('SELECT level FROM reading_log')] == ['B1']
                assert not db.execute("SELECT value FROM meta WHERE key='pending_inbox'").fetchone()
            # A completed ingest must not retain the lock during the poll wait.
            assert main(['--config', cfg['_path'], 'backup']) == 0
            watcher.send('stop')
            assert receive(watcher) == ('stopped', 0)
            process.join(15)
            assert process.exitcode == 0


def _paused_export(root, pipe):
    from english_tracker.cli import run_ingest
    import english_tracker.export_excel as exporter
    cfg = load_config(Path(root) / 'config.yaml')
    original = exporter.export_all
    def export(cfg, db):
        pipe.send('before_export')
        assert pipe.recv() == 'continue'
        return original(cfg, db)
    exporter.export_all = export
    with closing(connect(cfg)) as db:
        run_ingest(cfg, db, DAY)
    pipe.send('done')


def test_ingest_keeps_lock_through_post_commit_export(tmp_path):
    initialize(tmp_path)
    (tmp_path / 'inbox.txt').write_text(FIRST, encoding='utf-8')
    with worker(_paused_export, tmp_path) as (pipe, process):
        assert receive(pipe) == 'before_export'
        with worker(_ingest_worker, tmp_path) as (other, _):
            assert receive(other)[0] == 'busy'
        pipe.send('continue')
        assert receive(pipe) == 'done'
        process.join(15)
        assert process.exitcode == 0
    assert (tmp_path / 'Reading/A2/tracking.xlsx').is_file()


def test_initialize_closes_database_before_returning(tmp_path, monkeypatch):
    import sqlite3
    import english_tracker.db as database
    opened = []
    original = database.connect
    def connect(cfg):
        db = original(cfg)
        opened.append(db)
        return db
    monkeypatch.setattr(database, 'connect', connect)
    initialize(tmp_path)
    try:
        for db in opened:
            with pytest.raises(sqlite3.ProgrammingError, match='closed'):
                db.execute('SELECT 1')
    finally:
        for db in opened: db.close()
