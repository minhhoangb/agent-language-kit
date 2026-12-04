from datetime import date
from pathlib import Path
import sqlite3
import pytest

def test_init_twice_and_defaults(app):
    from lang_tracker.cli import initialize, doctor
    cfg, db = app
    root = cfg['_root']
    custom = root / 'Writing/A1/my_notes.txt'
    custom.write_text('giữ nguyên ñ', encoding='utf-8')
    initialize(root)
    assert custom.read_text(encoding='utf-8') == 'giữ nguyên ñ'
    assert cfg['language'] == 'spanish'
    assert set(cfg['levels'].values()) == {'A1'}
    assert cfg['vocabulary']['promote_targets']['A1'] == 150
    assert cfg['writing']['errors_per_100_words_max']['B2'] == 4
    assert doctor(cfg, db) == []
    assert (root / 'Speaking/C1').is_dir()

def test_inbox_validation_archive_and_dedup(app):
    from lang_tracker.inbox import ingest
    cfg, db = app
    inbox = cfg['_root'] / 'inbox.txt'
    good = 'ERR | grammar | G-SER-ESTAR | soy feliz | estoy feliz | Estoy feliz. | 1'
    bad = 'ERR | grammar | G-TENSE-PRESENT | soy | estoy | ejemplo | 1'
    inbox.write_text('\ufeff@date 2026-11-01\r\n' + good + '\r\n' + bad + '\r\n' + good, encoding='utf-8')
    result = ingest(cfg, db, date(2026, 11, 2))
    assert result['added'] == {'ERR': 1}
    assert result['duplicates'] == 1 and len(result['errors']) == 1
    assert bad in inbox.read_text(encoding='utf-8')
    assert good not in inbox.read_text(encoding='utf-8')
    assert 'G-TENSE-PRESENT' in (cfg['_root'] / 'data/inbox_errors.txt').read_text(encoding='utf-8')
    assert good in (cfg['_root'] / 'data/inbox_archive/2026-11-02.txt').read_text(encoding='utf-8')
    assert db.execute('select count(*) from inbox_records').fetchone()[0] == 1
    inbox.write_text('@date 2026-11-01\n' + good, encoding='utf-8')
    assert ingest(cfg, db, date(2026, 11, 2))['duplicates'] == 1

def test_transaction_failure_keeps_inbox(app):
    from lang_tracker.inbox import ingest
    cfg, db = app
    p = cfg['_root'] / 'inbox.txt'
    original = 'WRITE | 20 | 3 | 5 | grammar=2 | grammar | same'
    p.write_text(original, encoding='utf-8')
    db.execute("CREATE TRIGGER broken BEFORE INSERT ON inbox_records BEGIN SELECT RAISE(ABORT, 'test'); END")
    db.commit()
    with pytest.raises(sqlite3.Error):
        ingest(cfg, db, date(2026, 11, 2))
    assert p.read_text(encoding='utf-8') == original
    assert db.execute('select count(*) from inbox_records').fetchone()[0] == 0

def test_late_failure_rolls_back_whole_batch(app):
    from lang_tracker.inbox import ingest
    cfg, db = app
    p = cfg['_root'] / 'inbox.txt'
    original = 'WRITE | 20 | 3 | 5 | grammar=2 | grammar | same\nSPEAK | Hola | 5 | 3 | 3 | 3'
    p.write_text(original, encoding='utf-8')
    db.execute("CREATE TRIGGER broken BEFORE INSERT ON inbox_records WHEN NEW.tag='SPEAK' BEGIN SELECT RAISE(ABORT, 'test'); END")
    db.commit()
    with pytest.raises(sqlite3.Error):
        ingest(cfg, db, date(2026, 11, 2))
    assert db.execute('select count(*) from inbox_records').fetchone()[0] == 0
    assert p.read_text(encoding='utf-8') == original

def test_bad_date_does_not_reassign_following_rows(app):
    from lang_tracker.inbox import ingest
    cfg, db = app
    p = cfg['_root'] / 'inbox.txt'
    p.write_text('@date impossible\nSPEAK | Hola | 5 | 3 | 3 | 3', encoding='utf-8')
    assert len(ingest(cfg, db, date(2026, 11, 2))['errors']) == 2
    assert 'SPEAK' in p.read_text(encoding='utf-8')

def test_completed_inbox_does_not_keep_stale_date_directives(app):
    from lang_tracker.inbox import ingest
    cfg,db=app
    p=cfg['_root']/'inbox.txt'
    p.write_text('@date 2026-11-01\nSPEAK | Hola | 5 | 3 | 3 | 3',encoding='utf-8')
    ingest(cfg,db,date(2026,11,1))
    assert '@date' not in p.read_text(encoding='utf-8')
    with p.open('a',encoding='utf-8') as f:
        f.write('\nSPEAK | Familia | 5 | 3 | 3 | 3')
    ingest(cfg,db,date(2026,11,2))
    assert db.execute('select date from speaking_log where topic=?',('Familia',)).fetchone()[0]=='2026-11-02'

def test_config_fallback_and_path_boundary(app):
    from lang_tracker.config import load_config
    from lang_tracker.utils import safe_path
    cfg, _ = app
    p = cfg['_root'] / 'config.yaml'
    p.write_text('levels:\n  writing: WRONG\ngrammar:\n  active_after_fails: -2\n', encoding='utf-8')
    fixed = load_config(cfg['_root'])
    assert fixed['levels']['writing'] == 'A1'
    assert fixed['grammar']['active_after_fails'] == 2
    with pytest.raises(ValueError, match='ngoài'):
        safe_path(cfg, '../outside.txt')

def test_config_rejects_impossible_ranges_but_allows_zero_weights(app):
    from lang_tracker.config import load_config
    cfg,db=app
    (cfg['_root']/'config.yaml').write_text('''grammar:
  priority:
    w_fail_7d: 0
  promote:
    min_exercise_accuracy: 2
listening:
  promote_main_idea_min: 101
writing:
  good_score: 5
limits:
  state_words: 800
watch:
  settle_seconds: 1
vocabulary:
  leitner_intervals_days: [0, 3, 7, 14, 30]
''',encoding='utf-8')
    loaded=load_config(cfg['_root'],warn=lambda _:None)
    assert loaded['grammar']['priority']['w_fail_7d']==0
    assert loaded['grammar']['promote']['min_exercise_accuracy']==.8
    assert loaded['listening']['promote_main_idea_min']==70
    assert loaded['writing']['good_score']==3
    assert loaded['limits']['state_words']==349
    assert loaded['watch']['settle_seconds']==3
    assert loaded['vocabulary']['leitner_intervals_days'][0]==1

@pytest.mark.parametrize('line', [
    'WRITE | 0 | 3 | 5 | grammar=3 | grammar | same',
    'WRITE | 10 | 3 | 5 | grammar=nan | grammar | same',
    'LISTEN | x | 5 | A1 | 120 | 2 | 3 | none',
    'READ | x | A1 | 10 | 0 | main=1/1 | hola',
    'EXERCISE | grammar | G-SER-ESTAR | 11 | 10',
    'ERR | grammar | G-SER-ESTAR | x | y | z | 3',
])
def test_invalid_values_are_retained(app, line):
    from lang_tracker.inbox import ingest
    cfg, db = app
    p = cfg['_root'] / 'inbox.txt'
    p.write_text(line, encoding='utf-8')
    assert ingest(cfg, db, date(2026, 11, 2))['errors']
    assert p.read_text(encoding='utf-8') == '@date 2026-11-02\n' + line
