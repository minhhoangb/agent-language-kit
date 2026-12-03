from pathlib import Path
from english_tracker.cli import main


def test_end_to_end_every_command(tmp_path, monkeypatch):
    assert main(['init','--root',str(tmp_path)]) == 0
    config = ['--config',str(tmp_path/'config.yaml')]
    fixture = Path(__file__).parent/'fixtures/all_tags.txt'
    (tmp_path/'inbox.txt').write_bytes(fixture.read_bytes())
    for cmd in (['ingest'],['status'],['state','all'],['plan'],['report','2026-11'],['check-level','reading'],['export'],['backup'],['doctor']):
        assert main(config+cmd) == 0
    assert main(config+['promote','reading']) == 1
    monkeypatch.setattr('builtins.input',lambda _: 'y')
    assert main(config+['promote','reading','--test-passed']) == 0
    assert main(config+['demote','reading']) == 0
    for skill in ('Grammar','Writing','Vocabulary','Reading','Listening','Speaking'):
        level = 'A1' if skill in ('Listening','Speaking') else 'A2'
        assert len((tmp_path/skill/level/'state.md').read_text(encoding='utf-8').split()) < 350


def test_watch_debounces_and_does_not_loop_on_own_save(tracker, monkeypatch):
    import english_tracker.cli as cli
    cfg,db,today = tracker
    now = [0]; calls = []
    def sleep(seconds):
        now[0] += seconds
        if now[0] == 1:
            (Path(cfg['root'])/'inbox.txt').write_text('# đang lưu\n',encoding='utf-8')
        if now[0] > 8: raise KeyboardInterrupt
    def ingest(*args):
        calls.append(now[0])
        (Path(cfg['root'])/'inbox.txt').write_text('',encoding='utf-8')
        return {'inbox_signature': cli.file_signature(Path(cfg['root'])/'inbox.txt')}
    monkeypatch.setattr(cli, 'run_ingest', ingest)
    assert cli.watch(cfg,db,clock=lambda: now[0],sleep=sleep) == 0
    assert calls == [4]


def test_windows_launcher_uses_installed_python(tracker):
    import os
    import subprocess
    import pytest
    if os.name != 'nt': pytest.skip('Trình chạy dành cho Windows')
    cfg,db,today = tracker
    script = Path(__file__).resolve().parents[1]/'tracker.cmd'
    result = subprocess.run(['cmd.exe','/c',str(script),'--config',cfg['_path'],'doctor'],capture_output=True)
    assert result.returncode == 0, result.stdout + result.stderr
