from pathlib import Path
import pytest
from conftest import feed


def test_successful_date_group_does_not_date_next_session(tracker):
    cfg,db,today = tracker
    feed(tracker,'@date 2026-11-01\nTEST | reading | A2 | pass\n')
    p = Path(cfg['root'])/'inbox.txt'
    assert '@date' not in p.read_text(encoding='utf-8')
    with p.open('a',encoding='utf-8') as stream: stream.write('TEST | writing | A2 | pass\n')
    from english_tracker.inbox import ingest
    ingest(cfg,db,today)
    assert db.execute("select date from level_tests where skill='writing'").fetchone()[0] == str(today)


def test_pending_level_preserves_unrelated_config_edit(tracker,monkeypatch):
    import yaml
    import english_tracker.levels as levels
    from english_tracker.config import load_config
    cfg,db,today = tracker
    original = levels.atomic_write
    monkeypatch.setattr(levels,'atomic_write',lambda *args: (_ for _ in ()).throw(PermissionError('test')))
    with pytest.raises(PermissionError): levels.change_level(cfg,db,today,'reading',True,True,lambda _: 'y')
    p = Path(cfg['_path']); edited = yaml.safe_load(p.read_text(encoding='utf-8'))
    edited['weekly_plan']['minutes_per_day'] = 90
    p.write_text(yaml.safe_dump(edited),encoding='utf-8')
    monkeypatch.setattr(levels,'atomic_write',original)
    levels.recover_pending(cfg,db)
    fresh = load_config(p)
    assert fresh['levels']['reading'] == 'B1'
    assert fresh['weekly_plan']['minutes_per_day'] == 90


def test_watch_retries_external_edit_during_ingest(tracker,monkeypatch):
    import english_tracker.cli as cli
    cfg,db,today = tracker; now = [0]; calls = []
    p = Path(cfg['root'])/'inbox.txt'
    def ingest(*args):
        calls.append(now[0])
        if len(calls) == 1:
            p.write_text('TEST | writing | A2 | pass\n',encoding='utf-8')
            return {'inbox_signature':None}
        p.write_text('',encoding='utf-8')
        return {'inbox_signature':cli.file_signature(p)}
    def sleep(seconds):
        now[0] += seconds
        if now[0] > 12: raise KeyboardInterrupt
    monkeypatch.setattr(cli,'run_ingest',ingest)
    cli.watch(cfg,db,clock=lambda:now[0],sleep=sleep)
    assert len(calls) == 2


def test_next_day_retry_after_archive_failure_keeps_original_date(tracker,monkeypatch):
    import english_tracker.inbox as inbox
    from datetime import timedelta
    cfg,db,today = tracker
    p = Path(cfg['root'])/'inbox.txt'
    p.write_text('READ | old | A2 | 100 | 2 | main=1/1\n',encoding='utf-8')
    original = inbox.atomic_write
    def fail_archive(path,text):
        if Path(path).parent.name == 'inbox_archive': raise PermissionError('locked')
        return original(path,text)
    monkeypatch.setattr(inbox,'atomic_write',fail_archive)
    with pytest.raises(PermissionError): inbox.ingest(cfg,db,today)
    # Người dùng thêm buổi mới rồi chạy lại vào ngày hôm sau.
    with p.open('a',encoding='utf-8') as stream: stream.write('READ | new | A2 | 100 | 2 | main=1/1\n')
    monkeypatch.setattr(inbox,'atomic_write',original)
    result = inbox.ingest(cfg,db,today+timedelta(days=1))
    assert result['duplicates'] == 1
    assert [tuple(r) for r in db.execute('SELECT title,date FROM reading_log ORDER BY id')] == [('old',str(today)),('new',str(today+timedelta(days=1)))]


def test_retained_undated_error_is_pinned(tracker):
    from datetime import timedelta
    import english_tracker.inbox as inbox
    cfg,db,today = tracker
    feed(tracker,'TEST | reading | A2 | pass\nBAD | x\n')
    p = Path(cfg['root'])/'inbox.txt'
    text = p.read_text(encoding='utf-8')
    assert '@date '+str(today) in text
    p.write_text(text.replace('BAD | x','TEST | writing | A2 | pass'),encoding='utf-8')
    inbox.ingest(cfg,db,today+timedelta(days=1))
    assert db.execute("SELECT date FROM level_tests WHERE skill='writing'").fetchone()[0] == str(today)


def test_later_word_level_edit_does_not_rewrite_past_weeks(tracker):
    from english_tracker.modules.vocabulary import TrackerModule
    cfg,db,today = tracker
    cfg['vocabulary']['promote_targets']['A2'] = 1
    feed(tracker,'@date 2026-10-01\nVOCAB | hello | interjection | xin chào | Hello! | A2\n@date 2026-10-02\nVTEST | hello | use | pass\n@date 2026-10-09\nVTEST | hello | use | pass\n')
    module = TrackerModule(cfg,db,today)
    assert all(c[1] for c in module.eligibility())
    feed(tracker,'VOCAB | hello | interjection | xin chào | Hello! | B1\n')
    assert all(c[1] for c in module.eligibility())
