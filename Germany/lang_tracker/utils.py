"""Chuỗi Unicode, đường dẫn và ghi file an toàn."""
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import tempfile
import unicodedata


def normalize(value):
    return unicodedata.normalize('NFC', value.strip()).lower()


def inside(root, *parts):
    """Chặn cả đường dẫn tương đối vượt gốc và liên kết ra thư mục khác."""
    root = Path(root).resolve()
    target = root.joinpath(*parts).resolve()
    if not target.is_relative_to(root):
        raise ValueError('Đường dẫn nằm ngoài thư mục gốc Germany; đã dừng để bảo vệ dữ liệu.')
    return target


def atomic_write(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix='.' + path.name, suffix='.tmp', dir=path.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8', newline='') as stream:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
    finally:
        if Path(name).exists():
            Path(name).unlink()


@contextmanager
def project_lock(root):
    """Khóa OS tự nhả nếu tiến trình dừng đột ngột; dùng chung mọi lệnh ghi."""
    path = inside(root, 'data', 'tracker.lock')
    path.parent.mkdir(parents=True, exist_ok=True)
    stream = path.open('a+b')
    try:
        if path.stat().st_size == 0:
            stream.write(b'0')
            stream.flush()
        stream.seek(0)
        if os.name == 'nt':
            import msvcrt
            try:
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError as exc:
                raise ValueError('Có lệnh khác đang chạy. Chờ lệnh đó xong rồi thử lại.') from exc
        else:
            import fcntl
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield
    finally:
        stream.close()


def today_in_zone(config):
    try:
        from zoneinfo import ZoneInfo
        return datetime.now(ZoneInfo(config['timezone'])).date()
    except (ImportError, KeyError):
        # Windows có thể thiếu tzdata; hai múi giờ Việt Nam/Thái Lan cố định UTC+7.
        if config['timezone'] in ('Asia/Ho_Chi_Minh', 'Asia/Bangkok'):
            return datetime.now(timezone(timedelta(hours=7))).date()
        raise ValueError('Máy thiếu dữ liệu múi giờ; hãy dùng Asia/Ho_Chi_Minh trong config.')


def short(value, words=8):
    tokens = str(value or '').replace('\n', ' ').split()
    return ' '.join(tokens[:words]) + ('…' if len(tokens) > words else '')


def mean(values):
    values = [v for v in values if v is not None]
    return sum(values) / len(values) if values else None


def number(value):
    return 'chưa có' if value is None else f'{value:.1f}'


def ai_number(value):
    return 'n/a' if value is None else f'{value:.1f}'


def week_start(day):
    return day - timedelta(days=day.weekday())
