from pathlib import Path

import pytest
from openpyxl import load_workbook

from conftest import feed
from english_tracker.cli import run_ingest
from english_tracker.export_excel import export_all


def test_export_sanitizes_learner_fields_without_changing_sources(tracker):
    cfg, db, today = tracker
    root = Path(cfg['root'])
    # These controls survive the inbox parser's line splitting and trimming.
    controls = '\x00\x01\x08\x0e\x1b\ufffe\uffff'
    original = controls + '=tiếng việt — café 😀'
    expected = '=tiếng việt — café 😀'
    text = (
        f'@date {today}\n'
        f'READ | {original} | A2 | 100 | 2 | main=1/1\n'
        f'VOCAB | greeting | noun | {original} | {original} | A2\n'
        f'ERR | grammar | G-SVA | he go | he goes | {original} | 1\n'
        f'WRITE | 100 | 5 | 10 | grammar=3 | grammar | same | {original}\n'
        f'ISSUE | logic | {original} | open\n'
        f'LISTEN | {original} | 5 | A1 | 80 | 60 | 20 | none | {original}\n'
        f'SPEAK | Family | 5 | 2 | 2 | 2 | {original}\n'
    )
    result = feed(tracker, text)
    assert result['errors'] == result['duplicates'] == 0
    assert sum(result['added'].values()) == 7
    # Snapshot all persisted records, including receipts and unexported tables.
    before_db = (root / 'data/english.db').read_bytes()
    before_inbox = (root / 'inbox.txt').read_bytes()
    archive = root / 'data/inbox_archive' / f'{today}.txt'
    before_archive = archive.read_bytes()
    assert original.encode('utf-8') in before_archive

    messages = export_all(cfg, db)
    assert len(messages) == 6 and all(m.startswith('Đã xuất ') for m in messages)
    fields = [
        ('reading', 'reading_log', 'title'),
        ('vocabulary', 'vocab_bank', 'meaning_vi'),
        ('vocabulary', 'vocab_bank', 'example'),
        ('grammar', 'errors', 'sentence'),
        ('writing', 'writing_sessions', 'level_note'),
        ('writing', 'writing_issues', 'text'),
        ('writing', 'issue_events', 'text'),
        ('listening', 'listening_log', 'source'),
        ('listening', 'listening_log', 'note'),
        ('speaking', 'speaking_log', 'note'),
    ]
    for skill, table, field in fields:
        assert db.execute(f'SELECT CAST({field} AS BLOB) FROM {table}').fetchone()[0] == original.encode('utf-8')
        path = root / skill.title() / cfg['levels'][skill] / 'tracking.xlsx'
        workbook = load_workbook(path, data_only=False)
        try:
            sheet = workbook[table]
            headers = [c.value for c in sheet[1]]
            cell = sheet.cell(2, headers.index(field) + 1)
            assert cell.value == expected
            assert cell.data_type == 's'
            assert sheet.cell(2, headers.index('id') + 1).data_type == 'n'
        finally:
            workbook.close()
    assert (root / 'data/english.db').read_bytes() == before_db
    assert (root / 'inbox.txt').read_bytes() == before_inbox
    assert archive.read_bytes() == before_archive

    # An unrelated later session must also export the already persisted values.
    (root / 'inbox.txt').write_text(f'@date {today}\nREAD | Next | A2 | 120 | 3 | main=1/1\n', encoding='utf-8')
    later = run_ingest(cfg, db, today)
    assert later['added']['READ'] == 1 and later['errors'] == 0
    assert db.execute('SELECT COUNT(*) FROM reading_log').fetchone()[0] == 2


def test_export_handles_persisted_controls_and_preserves_legal_unicode(tracker):
    cfg, db, _ = tracker
    root = Path(cfg['root'])
    assert feed(tracker, 'READ | Seed | A2 | 100 | 2 | main=1/1\n')['errors'] == 0
    # Include controls that splitlines treats as boundaries, e.g. U+000B.
    # Seed only the temporary DB to model previously stored learner text.
    original = ('\x00\x01\x02\x03\x04\x05\x06\x07\x08\x0b\x0c'
                '\x0e\x0f\x10\x11\x12\x13\x14\x15\x16\x17\x18\x19\x1a\x1b\x1c\x1d\x1e\x1f\ufffe\uffff'
                '=Tiếng Việt\tline\nnext\rend\x7f\x85\x9f\ufffd😀')
    expected = '=Tiếng Việt\tline\nnext\rend\x7f\x85\x9f\ufffd😀'
    with db:
        db.execute('UPDATE reading_log SET title=?', (original,))
    before = (root / 'data/english.db').read_bytes()
    assert export_all(cfg, db)[0].startswith('Đã xuất ')
    workbook = load_workbook(root / 'Reading/A2/tracking.xlsx')
    try:
        sheet = workbook['reading_log']
        headers = [c.value for c in sheet[1]]
        cell = sheet.cell(2, headers.index('title') + 1)
        assert cell.value == expected and cell.data_type == 's'
    finally:
        workbook.close()
    assert db.execute('SELECT CAST(title AS BLOB) FROM reading_log').fetchone()[0] == original.encode('utf-8')
    assert (root / 'data/english.db').read_bytes() == before


def test_locked_export_reports_saved_ingestion_and_can_retry(tracker, monkeypatch, capsys):
    import english_tracker.export_excel as exporter
    from english_tracker.db import connect

    cfg, db, today = tracker
    root = Path(cfg['root'])
    feed(tracker, 'READ | Seed | A2 | 100 | 2 | main=1/1\n')
    export_all(cfg, db)
    target = root / 'Reading/A2/tracking.xlsx'
    before = target.read_bytes()
    original_replace = exporter.os.replace

    def locked_excel(source, destination):
        if Path(destination) == target:
            raise PermissionError('locked')
        return original_replace(source, destination)

    text = f'@date {today}\nREAD | =Copied\x01title | A2 | 120 | 3 | main=1/1\n'
    (root / 'inbox.txt').write_text(text, encoding='utf-8')
    capsys.readouterr()
    with monkeypatch.context() as patch:
        patch.setattr(exporter.os, 'replace', locked_excel)
        result = run_ingest(cfg, db, today)
    output = capsys.readouterr().out
    assert result['added']['READ'] == 1 and result['errors'] == 0
    assert 'Đã thêm: READ: 1' in output and 'Excel đang mở' in output
    assert target.read_bytes() == before
    assert (root / 'inbox.txt').read_text(encoding='utf-8') == ''
    assert '=Copied\x01title'.encode() in (root / 'data/inbox_archive' / f'{today}.txt').read_bytes()
    persisted = connect(cfg)
    try:
        assert persisted.execute('SELECT title FROM reading_log ORDER BY id').fetchall()[1][0] == '=Copied\x01title'
    finally:
        persisted.close()
    assert export_all(cfg, db)[0].startswith('Đã xuất ')
    assert list(target.parent.glob('*.xlsx')) == [target]
    workbook = load_workbook(target)
    try:
        sheet = workbook['reading_log']
        headers = [c.value for c in sheet[1]]
        cell = sheet.cell(3, headers.index('title') + 1)
        assert cell.value == '=Copiedtitle' and cell.data_type == 's'
    finally:
        workbook.close()


def test_unexpected_export_failure_is_not_hidden_after_ingestion(tracker, monkeypatch, capsys):
    from openpyxl.worksheet.worksheet import Worksheet

    cfg, db, today = tracker
    root = Path(cfg['root'])
    (root / 'inbox.txt').write_text(f'@date {today}\nREAD | Saved | A2 | 100 | 2 | main=1/1\n', encoding='utf-8')

    def broken_append(*args, **kwargs):
        raise RuntimeError('unexpected exporter defect')

    monkeypatch.setattr(Worksheet, 'append', broken_append)
    with pytest.raises(RuntimeError, match='unexpected exporter defect'):
        run_ingest(cfg, db, today)
    assert 'Đã thêm: READ: 1' in capsys.readouterr().out
    assert db.execute('SELECT title FROM reading_log').fetchone()[0] == 'Saved'
    assert (root / 'inbox.txt').read_text(encoding='utf-8') == ''
