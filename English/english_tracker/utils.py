"""Ngày tháng và ghi file không để lại file ghi dở."""
import hashlib
import os
import tempfile
import unicodedata
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

LEVELS = ('A1', 'A2', 'B1', 'B2', 'C1')
SKILLS = ('grammar', 'vocabulary', 'reading', 'writing', 'listening', 'speaking')
DIMENSIONS = ('grammar', 'vocabulary', 'naturalness', 'clarity', 'logic', 'cohesion')


def normalize(value):
    return ' '.join(unicodedata.normalize('NFC', value).casefold().split())


def atomic_write(path, content):
    """Thay file sau khi đã ghi và đẩy toàn bộ nội dung xuống đĩa."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix='.' + path.name, suffix='.tmp', dir=path.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def digest(day, tag, fields):
    return hashlib.sha256((str(day) + '|' + tag.upper() + '|' + '|'.join(fields)).encode('utf-8')).hexdigest()


def local_today(cfg):
    from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
    try:
        return datetime.now(ZoneInfo(cfg['timezone'])).date()
    except ZoneInfoNotFoundError:
        # Windows thường không có IANA database; Việt Nam không đổi giờ mùa hè.
        if cfg['timezone'] in ('Asia/Ho_Chi_Minh', 'Asia/Bangkok'):
            return datetime.now(timezone(timedelta(hours=7))).date()
        raise ValueError('Máy thiếu dữ liệu múi giờ này; dùng Asia/Ho_Chi_Minh trong config.yaml.')


def week_start(day, cfg):
    weekday = 0 if cfg['week_starts_on'] == 'monday' else 6
    return day - timedelta(days=(day.weekday() - weekday) % 7)


def mean(values):
    values = [v for v in values if v is not None]
    return sum(values) / len(values) if values else None


def fmt(value, digits=1):
    return 'chưa có' if value is None else f'{value:.{digits}f}'


def fmt_ai(value, digits=1):
    """Giữ nhãn thiếu dữ liệu tiếng Anh trong nội dung dành cho AI."""
    return 'n/a' if value is None else f'{value:.{digits}f}'


def compact(value, limit=60):
    value = ' '.join(str(value).split())
    return value if len(value) <= limit else value[:limit - 1] + '…'


def streak(days, today):
    days = set(days)
    cursor = today if today.isoformat() in days else today - timedelta(days=1)
    count = 0
    while cursor.isoformat() in days:
        count += 1
        cursor -= timedelta(days=1)
    return count
