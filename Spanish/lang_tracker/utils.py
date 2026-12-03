"""Ngày giờ, chuẩn hóa và ghi file an toàn."""
import hashlib
import os
import tempfile
import unicodedata
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

SKILLS = ('grammar', 'vocabulary', 'reading', 'writing', 'listening', 'speaking')
DIMENSIONS = ('grammar', 'vocabulary', 'naturalness', 'clarity', 'logic', 'cohesion')
CODE_AREAS = {'grammar', 'punctuation', 'cohesion', 'style'}
WORD_AREAS = {'vocab', 'collocation', 'preposition', 'spelling'}

def normalize(text):
    """Giữ nguyên dấu; không casefold vì làm đổi ký tự."""
    return unicodedata.normalize('NFC', text.strip()).lower()

def safe_path(cfg, *parts):
    root = Path(cfg['_root']).resolve()
    path = root.joinpath(*parts)
    if not path.resolve().is_relative_to(root):
        raise ValueError(f'Không được truy cập đường dẫn ngoài thư mục Spanish: {path}')
    return path

def atomic_write(path, text):
    """Ghi tạm cùng thư mục, flush xuống đĩa rồi thay tên."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix='.' + path.name, suffix='.tmp', dir=path.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8', newline='') as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)

def today_for(cfg):
    try:
        zone = ZoneInfo(cfg['timezone'])
    except ZoneInfoNotFoundError:
        # Windows thường không có IANA database; Việt Nam/Bangkok cùng UTC+7.
        from datetime import timezone
        if cfg['timezone'] in {'Asia/Ho_Chi_Minh', 'Asia/Bangkok'}:
            zone = timezone(timedelta(hours=7))
        elif cfg['timezone'] in {'UTC', 'Etc/UTC'}:
            zone = timezone.utc
        else:
            raise ValueError('Múi giờ chưa có trên Windows. Dùng Asia/Ho_Chi_Minh hoặc UTC.')
    return datetime.now(zone).date()

def iso_date(value):
    parsed = date.fromisoformat(str(value))
    if parsed.isoformat() != str(value):
        raise ValueError('Ngày phải có dạng YYYY-MM-DD')
    return parsed

def line_hash(day, text):
    canonical = '|'.join(unicodedata.normalize('NFC', s.strip()) for s in text.split('|'))
    tag, *fields = canonical.split('|')
    return hashlib.sha256((str(day) + '\n' + '|'.join([tag.upper(), *fields])).encode('utf-8')).hexdigest()

def week_start(today):
    return today - timedelta(days=today.weekday())

def mean(values):
    values = [v for v in values if v is not None]
    return sum(values) / len(values) if values else None

def fmt(value, digits=1):
    return 'chưa có' if value is None else f'{value:.{digits}f}'

def fmt_ai(value, digits=1):
    """Compact English number formatting for AI documents only."""
    return 'n/a' if value is None else f'{value:.{digits}f}'

def short(text, limit=70):
    return ' '.join(str(text).split())[:limit]

@contextmanager
def run_lock(cfg):
    """Khóa tự nhả khi tiến trình dừng, kể cả khi bị đóng đột ngột."""
    path = safe_path(cfg, 'data', '.tracker.lock')
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('a+b') as handle:
        handle.seek(0)
        if path.stat().st_size == 0:
            handle.write(b'0')
            handle.flush()
        handle.seek(0)
        try:
            if os.name == 'nt':
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise ValueError('Một lệnh tracker khác đang chạy. Chờ lệnh đó xong rồi thử lại.')
        try:
            yield
        finally:
            handle.seek(0)
            if os.name == 'nt':
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
