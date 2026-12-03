"""SQLite là nguồn dữ liệu chính, thay schema bằng user_version."""
import sqlite3
from pathlib import Path

SCHEMA = '''
CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS inbox_records(id INTEGER PRIMARY KEY, date TEXT NOT NULL, level TEXT, tag TEXT NOT NULL, payload TEXT NOT NULL, levels_json TEXT NOT NULL, line_hash TEXT UNIQUE NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS level_tests(id INTEGER PRIMARY KEY, date TEXT, level TEXT, skill TEXT, result TEXT, note TEXT, line_hash TEXT UNIQUE, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS level_history(id INTEGER PRIMARY KEY, skill TEXT, from_level TEXT, to_level TEXT, date TEXT, note TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS errors(id INTEGER PRIMARY KEY, date TEXT, level TEXT, writing_level TEXT, area TEXT, code TEXT, wrong TEXT, correct TEXT, sentence TEXT, severity INTEGER, source TEXT, result TEXT, line_hash TEXT UNIQUE, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS error_items(id INTEGER PRIMARY KEY, date TEXT, level TEXT, area TEXT, key TEXT, code TEXT, display_wrong TEXT, display_correct TEXT, status TEXT, fail_count_total INTEGER, first_seen TEXT, last_fail TEXT, last_pass TEXT, reopened_count INTEGER, level_first_seen TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP, UNIQUE(area,key));
CREATE TABLE IF NOT EXISTS exercises(id INTEGER PRIMARY KEY, date TEXT, level TEXT, module TEXT, code_or_topic TEXT, correct INTEGER, total INTEGER, line_hash TEXT UNIQUE, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS practice_plan(id INTEGER PRIMARY KEY, date TEXT, level TEXT, area TEXT, key TEXT, week TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP, UNIQUE(area,key,week));
CREATE TABLE IF NOT EXISTS error_status_history(id INTEGER PRIMARY KEY, date TEXT, level TEXT, area TEXT, key TEXT, status TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP, UNIQUE(date,area,key));
CREATE TABLE IF NOT EXISTS writing_sessions(id INTEGER PRIMARY KEY, date TEXT, level TEXT, words INTEGER, sentences INTEGER, minutes REAL, focus TEXT, verdict TEXT, level_note TEXT, score_grammar INTEGER, score_vocabulary INTEGER, score_naturalness INTEGER, score_clarity INTEGER, score_logic INTEGER, score_cohesion INTEGER, errors_count REAL DEFAULT 0, line_hash TEXT UNIQUE, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS writing_issues(id INTEGER PRIMARY KEY, date TEXT, level TEXT, dimension TEXT, text TEXT, status TEXT, first_seen TEXT, last_seen TEXT, times_seen INTEGER, created_at TEXT DEFAULT CURRENT_TIMESTAMP, UNIQUE(dimension,text));
CREATE TABLE IF NOT EXISTS issue_events(id INTEGER PRIMARY KEY, date TEXT, level TEXT, dimension TEXT, text TEXT, status TEXT, line_hash TEXT UNIQUE, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS vocab_bank(id INTEGER PRIMARY KEY, date TEXT, level TEXT, word TEXT UNIQUE, pos TEXT, meaning_vi TEXT, example TEXT, word_level TEXT, origin TEXT, added_date TEXT, box_recognize INTEGER, box_use INTEGER, due_recognize TEXT, due_use TEXT, last_review TEXT, passes_total INTEGER DEFAULT 0, fails_total INTEGER DEFAULT 0, line_hash TEXT UNIQUE, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS vocab_reviews(id INTEGER PRIMARY KEY, date TEXT, level TEXT, word_id INTEGER REFERENCES vocab_bank(id), mode TEXT, result TEXT, box_after INTEGER, due_after TEXT, line_hash TEXT UNIQUE, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS reading_log(id INTEGER PRIMARY KEY, date TEXT, level TEXT, title TEXT, text_level TEXT, words INTEGER, minutes REAL, main_ok INTEGER, main_total INTEGER, detail_ok INTEGER, detail_total INTEGER, infer_ok INTEGER, infer_total INTEGER, context_ok INTEGER, context_total INTEGER, unknown_count INTEGER, unknown_words TEXT, wpm REAL, unknown_ratio REAL, line_hash TEXT UNIQUE, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS listening_log(id INTEGER PRIMARY KEY, date TEXT, level TEXT, source TEXT, minutes REAL, source_level TEXT, main_pct REAL, detail_pct REAL, verbatim_pct REAL, subtitle TEXT, note TEXT, line_hash TEXT UNIQUE, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS speaking_log(id INTEGER PRIMARY KEY, date TEXT, level TEXT, topic TEXT, minutes REAL, fluency INTEGER, pronunciation INTEGER, vocabulary INTEGER, note TEXT, line_hash TEXT UNIQUE, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE INDEX IF NOT EXISTS errors_date ON errors(date);
CREATE INDEX IF NOT EXISTS inbox_date ON inbox_records(date);
'''


def connect(cfg):
    path = Path(cfg['root']) / 'data/english.db'
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=10)
    db.row_factory = sqlite3.Row
    try:
        db.execute('PRAGMA foreign_keys=ON')
        db.execute('PRAGMA synchronous=FULL')
        if db.execute('PRAGMA quick_check').fetchone()[0] != 'ok':
            raise sqlite3.DatabaseError('DB không toàn vẹn')
        migrate(db)
        return db
    except Exception:
        db.close()
        raise


def migrate(db):
    version = db.execute('PRAGMA user_version').fetchone()[0]
    if version > 2:
        raise ValueError('DB được tạo bởi phiên bản mới hơn; không mở bằng bản cũ.')
    if version == 0:
        db.executescript('BEGIN IMMEDIATE;\n' + SCHEMA + '\nPRAGMA user_version=1;\nCOMMIT;')
    if version < 2:
        with db:
            db.execute('BEGIN IMMEDIATE')
            db.execute('ALTER TABLE writing_issues ADD COLUMN issue_code TEXT')
            db.execute("UPDATE writing_issues SET issue_code=printf('W-%03d',id)")
            db.execute('CREATE UNIQUE INDEX writing_issue_code ON writing_issues(issue_code)')
            db.execute("""CREATE TRIGGER allocate_writing_issue_code AFTER INSERT ON writing_issues
                WHEN NEW.issue_code IS NULL BEGIN
                UPDATE writing_issues SET issue_code=printf('W-%03d',NEW.id) WHERE id=NEW.id;
                END""")
            db.execute('PRAGMA user_version=2')


def insert(db, table, values):
    columns = ','.join(values)
    marks = ','.join('?' for _ in values)
    return db.execute(f'INSERT INTO {table} ({columns}) VALUES ({marks})', tuple(values.values())).lastrowid
