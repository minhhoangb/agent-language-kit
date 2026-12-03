"""Chạy: python tracker.py --help."""
import sys
from pathlib import Path

if __name__ == '__main__':
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8')
    try:
        from english_tracker.cli import main
    except ModuleNotFoundError as exc:
        project_root = Path(__file__).resolve().parent
        launcher = project_root / 'run.bat'
        if exc.name == 'english_tracker' or (exc.name or '').startswith('english_tracker.'):
            print(f'Không tìm thấy gói chương trình {exc.name}. Hãy sao chép đầy đủ thư mục English, rồi chạy: & "{launcher}" --help')
        else:
            print(f'Thiếu thư viện {exc.name}. Chạy: & "{sys.executable}" -m pip install -r "{project_root / "requirements.txt"}". Sau đó chạy: & "{launcher}" --help')
        raise SystemExit(1)
    raise SystemExit(main())
