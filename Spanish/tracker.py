"""Điểm vào công cụ học tiếng Tây Ban Nha."""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, 'reconfigure'):
        stream.reconfigure(encoding='utf-8')

if __name__ == '__main__':
    try:
        from lang_tracker.cli import main
        raise SystemExit(main(Path(__file__).resolve().parent))
    except ModuleNotFoundError as exc:
        project_root = Path(__file__).resolve().parent
        launcher = project_root / 'run.bat'
        if exc.name == 'lang_tracker' or (exc.name or '').startswith('lang_tracker.'):
            print(f'Không tìm thấy gói chương trình {exc.name}. Hãy sao chép đầy đủ thư mục Spanish, rồi chạy: & "{launcher}" --help', file=sys.stderr)
        else:
            print(f'Thiếu thư viện {exc.name}. Chạy: & "{sys.executable}" -m pip install -r "{project_root / "requirements.txt"}". Sau đó chạy: & "{launcher}" --help', file=sys.stderr)
        raise SystemExit(1)
