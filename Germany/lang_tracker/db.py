"""SQLite là nguồn chính; migration bảo toàn dữ liệu."""
from contextlib import closing
import sqlite3
from .utils import inside

COMMON = "id INTEGER PRIMARY KEY, date TEXT NOT NULL, level TEXT NOT NULL, line_hash TEXT UNIQUE, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"
TABLES = {
    'errors': 'area TEXT, key TEXT, code TEXT, wrong TEXT, correct TEXT, sentence TEXT, severity INTEGER, source TEXT, result TEXT',
    'exercises': 'module TEXT, code_or_topic TEXT, correct INTEGER, total INTEGER',
    'writing_sessions': 'words INTEGER, sentences INTEGER, minutes REAL, focus TEXT, verdict TEXT, level_note TEXT, score_grammar REAL, score_vocabulary REAL, score_naturalness REAL, score_clarity REAL, score_logic REAL, score_cohesion REAL, errors_count INTEGER DEFAULT 0',
    'issue_events': 'dimension TEXT, text TEXT, normalized_text TEXT, status TEXT',
    'vocab_bank': 'word TEXT UNIQUE, display_word TEXT, pos TEXT, meaning_vi TEXT, example TEXT, word_level TEXT, origin TEXT, grammar_info TEXT, added_date TEXT, box_recognize INTEGER DEFAULT 1, box_use INTEGER DEFAULT 1, due_recognize TEXT, due_use TEXT, last_review TEXT, passes_total INTEGER DEFAULT 0, fails_total INTEGER DEFAULT 0',
    'vocab_reviews': 'word_id INTEGER REFERENCES vocab_bank(id), mode TEXT, result TEXT',
    'reading_log': 'title TEXT, words INTEGER, minutes REAL, main_ok INTEGER, main_total INTEGER, detail_ok INTEGER, detail_total INTEGER, infer_ok INTEGER, infer_total INTEGER, context_ok INTEGER, context_total INTEGER, unknown_words TEXT, unknown_count INTEGER, wpm REAL, unknown_ratio REAL, text_level TEXT',
    'listening_log': 'source TEXT, minutes REAL, main_pct REAL, detail_pct REAL, verbatim_pct REAL, subtitle TEXT, note TEXT, source_level TEXT',
    'speaking_log': 'topic TEXT, normalized_topic TEXT, minutes REAL, fluency REAL, pronunciation REAL, vocabulary REAL, note TEXT',
    'level_tests': 'skill TEXT, test_level TEXT, result TEXT, note TEXT',
}


def connect(root):
    path = inside(root, 'data', 'tracker.db')
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path, timeout=10)
    con.row_factory = sqlite3.Row
    try:
        con.execute('PRAGMA foreign_keys=ON')
        if con.execute('PRAGMA quick_check').fetchone()[0] != 'ok':
            raise sqlite3.DatabaseError('Kiểm tra DB thất bại')
        migrate(con)
    except Exception:
        con.close()
        raise
    return con


def migrate(con):
    version = con.execute('PRAGMA user_version').fetchone()[0]
    if version > 2:
        raise ValueError('DB được tạo bởi bản mới hơn. Không hạ phiên bản chương trình.')
    if version == 2:
        return
    if version == 0:
        create_schema(con)
    with con:
        con.execute('BEGIN IMMEDIATE')
        con.execute('ALTER TABLE writing_issues ADD COLUMN issue_code TEXT')
        con.execute("UPDATE writing_issues SET issue_code=printf('W-%03d',id)")
        con.execute('CREATE UNIQUE INDEX writing_issue_code ON writing_issues(issue_code)')
        con.execute("""CREATE TRIGGER allocate_writing_issue_code AFTER INSERT ON writing_issues
            WHEN NEW.issue_code IS NULL BEGIN
            UPDATE writing_issues SET issue_code=printf('W-%03d',NEW.id) WHERE id=NEW.id;
            END""")
        con.execute('PRAGMA user_version=2')


def create_schema(con):
    with con:
        con.execute('BEGIN IMMEDIATE')
        for table, columns in TABLES.items():
            con.execute(f'CREATE TABLE IF NOT EXISTS {table} ({COMMON}, {columns})')
        con.execute('CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT)')
        con.execute('CREATE TABLE IF NOT EXISTS inbox_records (id INTEGER PRIMARY KEY, date TEXT, level TEXT, tag TEXT, line_hash TEXT UNIQUE, raw TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP)')
        con.execute('CREATE TABLE IF NOT EXISTS error_items (id INTEGER PRIMARY KEY, date TEXT, level TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP, area TEXT, key TEXT, code TEXT, display_wrong TEXT, display_correct TEXT, status TEXT, fail_count_total INTEGER, first_seen TEXT, last_fail TEXT, last_pass TEXT, reopened_count INTEGER DEFAULT 0, level_first_seen TEXT, practicing_week TEXT, UNIQUE(area,key))')
        con.execute('CREATE TABLE IF NOT EXISTS writing_issues (id INTEGER PRIMARY KEY, date TEXT, level TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP, dimension TEXT, text TEXT, normalized_text TEXT, status TEXT, first_seen TEXT, last_seen TEXT, times_seen INTEGER, UNIQUE(dimension,normalized_text))')
        con.execute('CREATE TABLE IF NOT EXISTS level_history (id INTEGER PRIMARY KEY, skill TEXT, from_level TEXT, to_level TEXT, date TEXT, note TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP)')
        con.execute('CREATE TABLE IF NOT EXISTS error_state_history (id INTEGER PRIMARY KEY, date TEXT, item_id INTEGER REFERENCES error_items(id), status TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP)')
        con.execute('PRAGMA user_version=1')


def insert(con, table, row):
    columns = ','.join(row)
    params = ','.join('?' for _ in row)
    return con.execute(f'INSERT INTO {table} ({columns}) VALUES ({params})', tuple(row.values())).lastrowid
