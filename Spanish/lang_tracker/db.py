"""SQLite và migration nhỏ; mọi nhật ký giữ ngày, mức và hash gốc."""
import sqlite3
from .utils import safe_path

COMMON = "id INTEGER PRIMARY KEY, date TEXT NOT NULL, level TEXT NOT NULL, line_hash TEXT UNIQUE, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"
SCHEMA = {
    'inbox_records': COMMON + ', tag TEXT NOT NULL, payload TEXT NOT NULL',
    'errors': COMMON + ', item_id INTEGER REFERENCES error_items(id), area TEXT, code TEXT, wrong TEXT, correct TEXT, sentence TEXT, severity INTEGER, source TEXT, result TEXT',
    'error_items': "id INTEGER PRIMARY KEY, area TEXT, key TEXT, code TEXT, display_wrong TEXT, display_correct TEXT, status TEXT, fail_count_total INTEGER, first_seen TEXT, last_fail TEXT, last_pass TEXT, reopened_count INTEGER DEFAULT 0, level_first_seen TEXT, practicing_week TEXT, UNIQUE(area,key)",
    'error_status_history': 'id INTEGER PRIMARY KEY, item_id INTEGER REFERENCES error_items(id), date TEXT, status TEXT, UNIQUE(item_id,date,status)',
    'exercises': COMMON + ', module TEXT, code_or_topic TEXT, correct INTEGER, total INTEGER',
    'writing_sessions': COMMON + ', words INTEGER, sentences INTEGER, minutes REAL, focus TEXT, verdict TEXT, level_note TEXT, score_grammar REAL, score_vocabulary REAL, score_naturalness REAL, score_clarity REAL, score_logic REAL, score_cohesion REAL, errors_count INTEGER DEFAULT 0',
    'writing_issues': 'id INTEGER PRIMARY KEY, dimension TEXT, text TEXT, text_key TEXT, status TEXT, first_seen TEXT, last_seen TEXT, times_seen INTEGER, UNIQUE(dimension,text_key)',
    'writing_issue_events': COMMON + ', issue_id INTEGER REFERENCES writing_issues(id), status TEXT',
    'vocab_bank': "id INTEGER PRIMARY KEY, word TEXT UNIQUE, pos TEXT, meaning_vi TEXT, example TEXT, word_level TEXT, origin TEXT, grammar_info TEXT, added_date TEXT, date TEXT, level TEXT, line_hash TEXT UNIQUE, created_at TEXT DEFAULT CURRENT_TIMESTAMP, box_recognize INTEGER DEFAULT 1, box_use INTEGER DEFAULT 1, due_recognize TEXT, due_use TEXT, last_review TEXT, passes_total INTEGER DEFAULT 0, fails_total INTEGER DEFAULT 0",
    'vocab_reviews': COMMON + ', word_id INTEGER REFERENCES vocab_bank(id), mode TEXT, result TEXT',
    'vocab_resets': COMMON + ', word_id INTEGER REFERENCES vocab_bank(id)',
    'vocab_updates': COMMON + ', word_id INTEGER REFERENCES vocab_bank(id), payload TEXT',
    'reading_log': COMMON + ', title TEXT, text_level TEXT, words INTEGER, minutes REAL, main_ok INTEGER, main_total INTEGER, detail_ok INTEGER, detail_total INTEGER, infer_ok INTEGER, infer_total INTEGER, context_ok INTEGER, context_total INTEGER, unknown_count INTEGER, unknown_words TEXT, wpm REAL, unknown_ratio REAL',
    'listening_log': COMMON + ', source TEXT, source_level TEXT, minutes REAL, main_pct REAL, detail_pct REAL, verbatim_pct REAL, subtitle TEXT, note TEXT',
    'speaking_log': COMMON + ', topic TEXT, topic_key TEXT, minutes REAL, fluency REAL, pronunciation REAL, vocabulary REAL, note TEXT',
    'level_tests': COMMON + ', skill TEXT, test_level TEXT, result TEXT, note TEXT',
    'level_history': 'id INTEGER PRIMARY KEY, skill TEXT, from_level TEXT, to_level TEXT, date TEXT, note TEXT',
    'meta': 'key TEXT PRIMARY KEY, value TEXT',
}

def connect(cfg):
    path = safe_path(cfg, 'data', 'tracker.db')
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=10)
    try:
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA foreign_keys=ON')
        if db.execute('PRAGMA quick_check').fetchone()[0] != 'ok':
            raise sqlite3.DatabaseError('Cơ sở dữ liệu bị hỏng')
        migrate(db)
        return db
    except BaseException:
        db.close()
        raise

def migrate(db):
    version = db.execute('PRAGMA user_version').fetchone()[0]
    if version > 2:
        raise ValueError('DB có phiên bản mới hơn chương trình. Không hạ cấp; dùng bản tracker mới nhất.')
    if version == 2:
        return
    if version == 0:
        create_schema(db)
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

def create_schema(db):
    with db:
        db.execute('BEGIN IMMEDIATE')
        for table, columns in SCHEMA.items():
            db.execute(f'CREATE TABLE IF NOT EXISTS {table} ({columns})')
        db.execute('CREATE INDEX IF NOT EXISTS idx_errors_item_date ON errors(item_id,date)')
        db.execute('PRAGMA user_version=1')

def insert(db, table, values):
    columns = ','.join(values)
    placeholders = ','.join('?' for _ in values)
    return db.execute(f'INSERT INTO {table} ({columns}) VALUES ({placeholders})', list(values.values())).lastrowid

def rows(db, table, today=None, level=None):
    clauses, values = [], []
    if today is not None:
        clauses.append('date<=?')
        values.append(str(today))
    if level is not None:
        clauses.append('level=?')
        values.append(level)
    where = ' WHERE ' + ' AND '.join(clauses) if clauses else ''
    return [dict(r) for r in db.execute(f'SELECT * FROM {table}{where} ORDER BY date,id', values)]
