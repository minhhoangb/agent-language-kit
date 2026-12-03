from datetime import date
import sqlite3
import pytest

EVENT_TABLE = 'issue_events'


@pytest.fixture
def issue_app(tmp_path):

    from english_tracker.config import initialize
    from english_tracker.db import connect
    from english_tracker.inbox import ingest
    from english_tracker.modules.writing import TrackerModule
    from english_tracker.cli import write_states
    cfg = initialize(tmp_path)
    db = connect(cfg)
    def feed(text):
        (tmp_path / 'inbox.txt').write_text(text, encoding='utf-8')
        return ingest(cfg, db, date(2026, 11, 28))
    def refresh(day):
        TrackerModule(cfg, db, day).refresh()
        db.commit()
    def state():
        write_states(cfg, db, date(2026, 11, 28), 'writing')
        return (tmp_path / 'Writing' / cfg['levels']['writing'] / 'state.md').read_text(encoding='utf-8')
    yield cfg, db, tmp_path, feed, state, refresh
    db.close()


@pytest.fixture
def legacy_db():
    from english_tracker.db import migrate
    db = sqlite3.connect(':memory:')
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    db.executescript("""
        CREATE TABLE writing_issues(id INTEGER PRIMARY KEY, date TEXT, level TEXT,
            dimension TEXT, text TEXT,  status TEXT,
            first_seen TEXT, last_seen TEXT, times_seen INTEGER, created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(dimension,text));
        CREATE TABLE issue_events(id INTEGER PRIMARY KEY, date TEXT, level TEXT,
            dimension TEXT, text TEXT, status TEXT, line_hash TEXT UNIQUE, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE inbox_records(id INTEGER PRIMARY KEY, payload TEXT, line_hash TEXT);
        CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT);
        INSERT INTO writing_issues(id,date,level,dimension,text,status,first_seen,last_seen,times_seen)
            VALUES(17,'2026-01-01','A1','logic','Ý cũ: Straße, acción','open','2026-01-01','2026-01-01',1);
        INSERT INTO issue_events(id,date,level,dimension,text,status,line_hash)
            VALUES(41,'2026-01-01','A1','logic', 'Ý cũ: Straße, acción', 'open','old-event-hash');
        INSERT INTO inbox_records VALUES(7,'original payload','old-receipt-hash');
        INSERT INTO meta VALUES('pending_ingest','preserve this recovery receipt');
        PRAGMA user_version=1;
    """)
    yield db, migrate
    db.close()


def test_codes_survive_refresh_backdating_and_cross_level_updates(issue_app):
    cfg, db, root, feed, state, refresh = issue_app
    assert not feed('@date 2026-11-20\nISSUE | logic | Keep supporting reasons | open')['errors']
    row = dict(db.execute('SELECT * FROM writing_issues').fetchone())
    assert row['issue_code'] == 'W-001'
    assert 'W-001' in state()
    refresh(date(2026, 11, 1))
    refresh(date(2026, 11, 28))
    assert not feed('@date 2026-10-01\nISSUE | clarity | Earlier problem | open')['errors']
    assert db.execute("SELECT issue_code FROM writing_issues WHERE dimension='logic'").fetchone()[0] == 'W-001'
    import yaml
    config_path = root / 'config.yaml'
    settings = yaml.safe_load(config_path.read_text(encoding='utf-8'))
    settings['levels']['writing'] = 'B1'
    config_path.write_text(yaml.safe_dump(settings, allow_unicode=True), encoding='utf-8')
    cfg['levels']['writing'] = 'B1'
    close = '@date 2026-11-21\nISSUE | W-001 | resolved'
    assert not feed(close)['errors']
    issue = dict(db.execute("SELECT * FROM writing_issues WHERE issue_code='W-001'").fetchone())
    assert issue['status'] == 'resolved'
    assert issue['text'] == row['text']
    assert feed(close)['duplicates'] == 1
    assert not feed('@date 2026-11-22\nISSUE | W-001 | open')['errors']
    assert not feed('@date 2026-11-23\nISSUE | logic | keep supporting reasons | resolved')['errors']
    assert db.execute('SELECT COUNT(*) FROM writing_issues').fetchone()[0] == 2
    assert db.execute("SELECT status FROM writing_issues WHERE issue_code='W-001'").fetchone()[0] == 'resolved'


def test_recurring_state_shows_code_and_closes_by_code(issue_app):
    cfg, db, root, feed, state, refresh = issue_app
    lines = []
    for day in (27, 28):
        lines += [f'@date 2026-11-{day}',
                  'WRITE | 30 | 3 | 5 | logic=2 | logic | same',
                  'ISSUE | logic | Missing reasons | open']
    assert not feed('\n'.join(lines))['errors']
    text = state()
    assert 'W-001' in text and 'Missing reasons'.lower() in text.lower()
    assert len(text.split()) < 350
    assert not feed('@date 2026-11-28\nISSUE | W-001 | resolved')['errors']
    assert db.execute("SELECT status FROM writing_issues WHERE issue_code='W-001'").fetchone()[0] == 'resolved'


def test_invalid_codes_stay_in_inbox_without_creating_issues(issue_app):
    cfg, db, root, feed, state, refresh = issue_app
    assert not feed('@date 2026-11-27\nISSUE | clarity | Original problem | open')['errors']
    bad = ['ISSUE | W-999 | resolved', 'ISSUE | W-1 | resolved',
           'ISSUE | W-001 | typo', 'ISSUE | W-001 | text | resolved']
    result = feed('@date 2026-11-28\n' + '\n'.join(bad) + '\nISSUE | W-001 | resolved')
    count = len(result['errors']) if isinstance(result['errors'], list) else result['errors']
    assert count == 4
    assert result['added']['ISSUE'] == 1
    remaining = (root / 'inbox.txt').read_text(encoding='utf-8')
    assert all(line in remaining for line in bad)
    assert db.execute('SELECT COUNT(*) FROM writing_issues').fetchone()[0] == 1
    assert db.execute('SELECT status FROM writing_issues').fetchone()[0] == 'resolved'


def test_migration_preserves_history_and_is_idempotent(legacy_db):
    db, migrate = legacy_db
    columns = {table: [row[1] for row in db.execute('PRAGMA table_info(' + table + ')')]
               for table in ('writing_issues', EVENT_TABLE, 'inbox_records', 'meta')}
    before = {table: list(map(tuple, db.execute('SELECT * FROM ' + table))) for table in columns}
    migrate(db)
    assert db.execute('PRAGMA user_version').fetchone()[0] == 2
    assert db.execute('SELECT issue_code FROM writing_issues').fetchone()[0] == 'W-017'
    migrate(db)
    for table, names in columns.items():
        assert list(map(tuple, db.execute('SELECT ' + ','.join(names) + ' FROM ' + table))) == before[table]
    assert db.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'
    assert not db.execute('PRAGMA foreign_key_check').fetchall()
    db.execute("INSERT INTO writing_issues(id,dimension,text,status) VALUES(1000,'clarity','new issue','open')")
    assert db.execute("SELECT issue_code FROM writing_issues WHERE id=1000").fetchone()[0] == 'W-1000'
    db.commit()
    migrate(db)
    assert db.execute("SELECT issue_code FROM writing_issues WHERE id=1000").fetchone()[0] == 'W-1000'


def test_failed_migration_rolls_back_schema_and_version(legacy_db):
    db, migrate = legacy_db
    db.execute('CREATE INDEX writing_issue_code ON meta(value)')
    db.commit()
    with pytest.raises(sqlite3.OperationalError):
        migrate(db)
    assert db.execute('PRAGMA user_version').fetchone()[0] == 1
    assert 'issue_code' not in [row[1] for row in db.execute('PRAGMA table_info(writing_issues)')]
    assert db.execute('SELECT text FROM writing_issues').fetchone()[0] == 'Ý cũ: Straße, acción'


def test_code_update_retry_after_archive_failure_does_not_duplicate(issue_app, monkeypatch):
    import english_tracker.inbox as inbox_module
    cfg, db, root, feed, state, refresh = issue_app
    assert not feed('@date 2026-11-27\nISSUE | logic | Original reasons | open')['errors']
    original_write = inbox_module.atomic_write
    def fail_archive(path, text):
        from pathlib import Path
        if Path(path).parent.name == 'inbox_archive':
            raise OSError('simulated archive failure')
        return original_write(path, text)
    monkeypatch.setattr(inbox_module, 'atomic_write', fail_archive)
    text = '@date 2026-11-28\nISSUE | W-001 | resolved'
    with pytest.raises(OSError, match='simulated archive failure'):
        feed(text)
    assert 'ISSUE | W-001 | resolved' in (root / 'inbox.txt').read_text(encoding='utf-8')
    monkeypatch.setattr(inbox_module, 'atomic_write', original_write)
    assert not feed(text)['errors']
    assert db.execute("SELECT COUNT(*) FROM " + EVENT_TABLE + " WHERE status='resolved'").fetchone()[0] == 1
    assert db.execute('SELECT issue_code,status FROM writing_issues').fetchone()[:] == ('W-001', 'resolved')


def test_long_recurring_issue_keeps_code_in_suggested_priority(issue_app):
    cfg, db, root, feed, state, refresh = issue_app
    lines = []
    for day in (27, 28):
        lines += [f'@date 2026-11-{day}',
                  'WRITE | 30 | 3 | 5 | naturalness=2 | naturalness | same',
                  'ISSUE | naturalness | The explanation repeatedly omits supporting reasons and sounds translated | open']
    assert not feed('\n'.join(lines))['errors']
    priority = next(line for line in state().splitlines() if line.startswith('Suggested priorities:'))
    assert 'W-001' in priority
