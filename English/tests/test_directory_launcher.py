from pathlib import Path
import os
import shutil
import subprocess
import sys
import pytest

pytestmark = pytest.mark.skipif(os.name != 'nt', reason='Windows launcher tests')
SOURCE = Path(__file__).resolve().parents[1]
PACKAGE = 'english_tracker'
LEGACY = 'tracker.cmd'


def run_bat(launcher, arguments, cwd):
    # /s strips the outer pair; the inner pair keeps a spaced batch path intact.
    command = f'"{os.environ.get("COMSPEC", "cmd.exe")}" /d /s /c ""{launcher}" {arguments}"'
    return subprocess.run(command, cwd=cwd, capture_output=True, text=True, encoding='utf-8', errors='replace')


def test_run_bat_help_from_unrelated_directory(tmp_path):
    result = run_bat(SOURCE/'run.bat', '--help', tmp_path)
    assert result.returncode == 0, result.stdout + result.stderr
    assert 'ingest' in result.stdout and 'state' in result.stdout
    assert not (tmp_path/'data').exists()


@pytest.fixture
def copied_app(tmp_path):
    root = tmp_path/'dự án có khoảng trắng'
    root.mkdir()
    for name in ('run.bat', LEGACY, 'run.ps1', 'tracker.py'):
        path = SOURCE/name
        if path.exists():
            shutil.copy2(path, root/name)
    shutil.copytree(SOURCE/PACKAGE, root/PACKAGE, ignore=shutil.ignore_patterns('__pycache__'))
    from english_tracker.config import initialize
    initialize(root)
    return root


def test_run_bat_handles_spaces_unicode_and_ignores_cwd_config(copied_app, tmp_path):
    root = copied_app
    outside = tmp_path/'outside'
    outside.mkdir()
    (outside/'config.yaml').write_text('not valid: [', encoding='utf-8')
    (outside/'inbox.txt').write_text('do not import this', encoding='utf-8')
    before = (root/'config.yaml').read_bytes()
    result = run_bat(root/'run.bat', 'doctor', outside)
    assert result.returncode == 0, result.stdout + result.stderr
    assert (root/'config.yaml').read_bytes() == before
    assert (outside/'inbox.txt').read_text(encoding='utf-8') == 'do not import this'
    assert not (outside/'data').exists()


def test_run_bat_preserves_invalid_command_exit_code(tmp_path):
    result = run_bat(SOURCE/'run.bat', 'not-a-real-command', tmp_path)
    assert result.returncode == 2, result.stdout + result.stderr


def test_missing_project_package_is_vietnamese_and_points_to_run_bat(tmp_path):
    copied = tmp_path/'copied'
    copied.mkdir()
    shutil.copy2(SOURCE/'tracker.py', copied/'tracker.py')
    env = dict(os.environ)
    env.pop('PYTHONPATH', None)
    result = subprocess.run([sys.executable, str(copied/'tracker.py'), '--help'],
                            cwd=tmp_path, env=env, capture_output=True, text=True, encoding='utf-8', errors='replace')
    output = result.stdout + result.stderr
    assert result.returncode == 1
    assert 'Không tìm thấy gói chương trình' in output
    assert PACKAGE in output and 'run.bat' in output
    assert 'pip install' not in output and 'Traceback' not in output


def test_missing_third_party_dependency_keeps_installation_guidance(tmp_path):
    copied = tmp_path/'copied'
    copied.mkdir()
    shutil.copy2(SOURCE/'tracker.py', copied/'tracker.py')
    package = copied/PACKAGE
    package.mkdir()
    (package/'__init__.py').write_text('import not_real_dependency_for_launcher_test', encoding='utf-8')
    env = dict(os.environ)
    env.pop('PYTHONPATH', None)
    result = subprocess.run([sys.executable, str(copied/'tracker.py'), '--help'],
                            cwd=tmp_path, env=env, capture_output=True, text=True, encoding='utf-8', errors='replace')
    output = result.stdout + result.stderr
    assert result.returncode == 1
    assert 'Thiếu thư viện not_real_dependency_for_launcher_test' in output
    assert 'pip install' in output and 'requirements.txt' in output
    assert f'"{copied/"requirements.txt"}"' in output and 'run.bat' in output
    assert 'Không tìm thấy gói chương trình' not in output

def test_missing_config_reports_vietnamese_guidance_without_raw_os_error(tmp_path):
    from english_tracker.config import load_config
    with pytest.raises(ValueError) as error:
        load_config(tmp_path/'không có'/'config.yaml')
    message = str(error.value)
    assert 'Không tìm thấy' in message and 'run.bat' in message and '--config' in message
    assert 'No such file' not in message and '[Errno' not in message


def test_run_bat_forwards_quoted_custom_config_path(tmp_path):
    from english_tracker.config import initialize
    root = tmp_path/'cấu hình riêng có dấu'
    cfg = initialize(root)
    result = run_bat(SOURCE/'run.bat', f'--config "{root/"config.yaml"}" doctor', tmp_path)
    assert result.returncode == 0, result.stdout + result.stderr
