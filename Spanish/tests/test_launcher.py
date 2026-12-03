from pathlib import Path
import os
import subprocess
import pytest

@pytest.mark.skipif(os.name!='nt',reason='Trình chạy dành cho Windows')
def test_launcher_finds_python_when_localappdata_is_redirected(tmp_path):
    root=Path(__file__).resolve().parents[1]
    env=dict(os.environ,LOCALAPPDATA=str(tmp_path))
    result=subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(root/'run.ps1'),'--help'],
                          cwd=root,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace')
    assert result.returncode==0,result.stdout+result.stderr
    assert 'ingest' in result.stdout
