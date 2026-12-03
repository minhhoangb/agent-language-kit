from pathlib import Path
import subprocess
import sys


def test_windows_launcher_finds_real_python_despite_store_alias():
    root=Path(__file__).resolve().parent.parent
    completed=subprocess.run(['cmd.exe','/c',str(root/'run.cmd'),'--help'],cwd=root,capture_output=True)
    assert completed.returncode==0,completed.stdout.decode('utf-8',errors='replace')+completed.stderr.decode('utf-8',errors='replace')
    assert b'check-level' in completed.stdout


def test_init_creates_self_contained_materials_without_overwriting(tmp_path):
    from lang_tracker.cli import initialize
    root=tmp_path/'Germany'
    initialize(root)
    for skill in ('writing','grammar','vocabulary','reading','listening','speaking','common_rules'):
        path=root/'prompts'/f'{skill}.md'
        assert path.exists() and path.stat().st_size>100
    marker=root/'prompts/writing.md'
    marker.write_text('Ghi chú của tôi',encoding='utf-8')
    initialize(root)
    assert marker.read_text(encoding='utf-8')=='Ghi chú của tôi'


def test_cli_help_for_every_command_and_missing_promotion_flag():
    root=Path(__file__).resolve().parent.parent
    commands=['init','ingest','watch','status','state','plan','report','check-level','promote','demote','export','backup','doctor']
    for command in commands:
        result=subprocess.run([sys.executable,str(root/'tracker.py'),command,'--help'],cwd=root,capture_output=True)
        assert result.returncode==0,(command,result.stderr)
    result=subprocess.run([sys.executable,str(root/'tracker.py'),'promote','writing'],cwd=root,capture_output=True)
    assert result.returncode==1 and b'--test-passed' in result.stdout
