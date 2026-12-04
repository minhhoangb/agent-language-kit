"""Kiểm tra inbox, ghi transaction, lưu archive rồi mới dọn dòng thành công."""
import json
import math
import re
from collections import Counter
from datetime import date
from pathlib import Path
from .coordination import coordinated
from .db import insert
from .utils import SKILLS, LEVELS, DIMENSIONS, atomic_write, digest

AREAS = ('vocab', 'grammar', 'collocation', 'preposition', 'spelling', 'punctuation', 'cohesion', 'style')
COUNTS = {'ERR': (6, 7), 'PASS': (1, 2), 'WRITE': (4, 7), 'ISSUE': (3, 3), 'VOCAB': (5, 6), 'VTEST': (3, 3), 'READ': (5, 6), 'EXERCISE': (4, 4), 'LISTEN': (7, 8), 'SPEAK': (5, 6), 'TEST': (3, 4)}


def number(value, name, minimum=0, maximum=None, integer=False):
    try:
        n = int(value) if integer else float(value)
    except ValueError:
        raise ValueError(f'{name} phải là số' + (' nguyên' if integer else '')) from None
    if not math.isfinite(n) or n < minimum or (maximum is not None and n > maximum):
        raise ValueError(f'{name} ngoài khoảng cho phép ({minimum}–{maximum if maximum is not None else "không giới hạn"})')
    return n


def choice(value, allowed, name):
    if value not in allowed:
        raise ValueError(f'{name} phải là một trong: {", ".join(allowed)}')
    return value


def scores(value, allowed=DIMENSIONS):
    result = {}
    for part in value.split(','):
        if not part.strip():
            continue
        bits = part.strip().split('=')
        if len(bits) != 2:
            raise ValueError('Điểm phải dạng grammar=3,vocabulary=2')
        key = choice(bits[0].strip().lower(), allowed, 'Chiều chấm')
        if key in result:
            raise ValueError('Chiều chấm bị lặp: ' + key)
        result[key] = number(bits[1].strip(), 'Điểm', 1, 4, True)
    return result


def reading_scores(value):
    result = {k: (0, 0) for k in ('main', 'detail', 'infer', 'context')}
    seen = set()
    for part in value.split(','):
        try:
            key, fraction = part.strip().split('=')
            a, b = fraction.split('/')
        except ValueError:
            raise ValueError('Điểm đọc phải dạng main=2/2,detail=1/2') from None
        choice(key, tuple(result), 'Loại câu hỏi')
        if key in seen:
            raise ValueError('Loại câu hỏi bị lặp')
        total = number(b, 'Số câu', 0, integer=True)
        ok = number(a, 'Số đúng', 0, total, True)
        result[key] = (ok, total)
        seen.add(key)
    if not sum(b for a, b in result.values()):
        raise ValueError('Bài đọc phải có ít nhất một câu hỏi')
    return result


def validate(tag, fields, codes):
    if tag not in COUNTS:
        raise ValueError('Thẻ không hợp lệ: ' + tag)
    if tag == 'ISSUE' and len(fields) == 2:
        code = fields[0].upper()
        if not re.fullmatch(r'W-[0-9]{3,}', code):
            raise ValueError('Mã ISSUE phải có dạng W-017; lấy mã từ state Writing.')
        return [code, choice(fields[1].lower(), ('open', 'resolved'), 'status')]
    lo, hi = COUNTS[tag]
    if not lo <= len(fields) <= hi:
        raise ValueError(f'{tag} cần {lo}–{hi} trường; nhận {len(fields)} (không dùng | trong nội dung)')
    f = fields + [''] * (hi - len(fields))
    def required(index, name):
        if not f[index]:
            raise ValueError('Thiếu ' + name)
    if tag == 'ERR':
        f[0] = choice(f[0].lower(), AREAS, 'area')
        required(1, 'code'); required(2, 'wrong'); required(3, 'correct')
        if f[0] == 'grammar' and f[1] not in codes:
            raise ValueError('Mã grammar chưa có trong reference/error_codes.md: ' + f[1])
        number(f[5], 'severity', 1, 2, True)
        f[6] = choice((f[6] or 'writing').lower(), ('writing', 'exercise'), 'source')
    elif tag == 'PASS':
        required(0, 'mục đã từng sai')
        f[1] = choice((f[1] or 'exercise').lower(), ('writing', 'exercise'), 'source')
    elif tag == 'WRITE':
        for i, label in enumerate(('words', 'sentences', 'minutes')):
            number(f[i], label, 1 if i < 2 else .000001, integer=i < 2)
        if int(f[1]) > int(f[0]):
            raise ValueError('Số câu không được lớn hơn số từ')
        scores(f[3]); f[4] = f[4].lower()
        if f[4]: choice(f[4], DIMENSIONS, 'focus')
        f[5] = (f[5] or 'same').lower()
        choice(f[5], ('better', 'same', 'worse'), 'verdict')
    elif tag == 'ISSUE':
        f[0] = choice(f[0].lower(), DIMENSIONS, 'dimension')
        required(1, 'nội dung vấn đề'); f[2] = choice(f[2].lower(), ('open', 'resolved'), 'status')
    elif tag == 'VOCAB':
        required(0, 'word'); required(2, 'meaning_vi')
        choice(f[4].upper(), LEVELS, 'word_level'); f[4] = f[4].upper()
        f[5] = choice((f[5] or 'other').lower(), ('reading', 'writing', 'listening', 'speaking', 'other'), 'origin')
    elif tag == 'VTEST':
        required(0, 'word'); f[1] = choice(f[1].lower(), ('recognize', 'use'), 'mode'); f[2] = choice(f[2].lower(), ('pass', 'fail'), 'result')
    elif tag == 'READ':
        required(0, 'title'); f[1] = choice(f[1].upper(), LEVELS, 'level')
        number(f[2], 'words', 1, integer=True); number(f[3], 'minutes', .000001)
        reading_scores(f[4])
    elif tag == 'EXERCISE':
        f[0] = choice(f[0].lower(), SKILLS, 'module'); required(1, 'code_or_topic')
        total = number(f[3], 'total', 1, integer=True); number(f[2], 'correct', 0, total, True)
    elif tag == 'LISTEN':
        required(0, 'source'); number(f[1], 'minutes', .000001); f[2] = choice(f[2].upper(), LEVELS, 'level')
        for i in (3, 4, 5): number(f[i], 'Phần trăm nghe hiểu', 0, 100)
        f[6] = choice(f[6].lower(), ('none', 'en', 'vi'), 'subtitle')
    elif tag == 'SPEAK':
        required(0, 'topic'); number(f[1], 'minutes', .000001)
        for i in (2, 3, 4): number(f[i], 'Điểm nói', 1, 4, True)
    elif tag == 'TEST':
        f[0] = choice(f[0].lower(), SKILLS, 'skill'); f[1] = choice(f[1].upper(), LEVELS, 'level'); f[2] = choice(f[2].lower(), ('pass', 'fail'), 'result')
    return f


def dispatch(cfg, db, rows, today):
    """Một transaction ở bên gọi bao trùm cả sổ nhận và dữ liệu kỹ năng."""
    from .modules import available_modules
    modules = available_modules(cfg, db, today)
    for row in rows:
        if row['tag'] == 'TEST':
            f = row['fields']
            insert(db, 'level_tests', dict(date=row['date'], level=f[1], skill=f[0], result=f[2], note=f[3], line_hash=row['line_hash']))
        else:
            for module in modules.values():
                module.ingest([row])


@coordinated
def ingest(cfg, db, today):
    root = Path(cfg['root']); path = root / 'inbox.txt'
    original = path.read_bytes()
    lines = original.decode('utf-8-sig').splitlines(keepends=True)
    pending = db.execute("SELECT value FROM meta WHERE key='pending_inbox'").fetchone()
    receipt = json.loads(pending[0]) if pending else {'lines': [], 'dates': []}
    common_prefix = 0
    for before, now in zip(receipt['lines'], lines):
        # Appending after a final line without a newline must retain its original date.
        if before.rstrip('\r\n') != now.rstrip('\r\n'): break
        common_prefix += 1
    codes = {line.split('|')[0].strip() for line in (root / 'reference/error_codes.md').read_text(encoding='utf-8-sig').splitlines() if '|' in line}
    parsed, errors = [], {}
    effective_dates = []
    day = today.isoformat()
    explicit_date = False
    warned_dates = set()
    for index, raw in enumerate(lines):
        effective_dates.append(day)
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        if line.lower().startswith('@date'):
            explicit_date = True
            try:
                value = line.split()[1]
                day = date.fromisoformat(value).isoformat()
                if line.lower() != '@date ' + day: raise ValueError()
            except (ValueError, IndexError):
                errors[index] = 'Ngày không hợp lệ; dùng @date YYYY-MM-DD'
                day = None
            effective_dates[index] = day
            continue
        try:
            effective = receipt['dates'][index] if index < common_prefix else day
            effective_dates[index] = effective
            if effective is None: raise ValueError('Cần sửa chỉ thị @date phía trên')
            if not explicit_date and effective not in warned_dates:
                print(f'Cảnh báo: thiếu @date trước dòng {index + 1}; đang dùng ngày {effective}. Thêm @date YYYY-MM-DD với ngày buổi học để tránh ghi sai ngày.')
                warned_dates.add(effective)
            bits = [x.strip() for x in line.split('|')]
            tag = bits[0].upper()
            fields = validate(tag, bits[1:], codes)
            parsed.append(dict(index=index, date=effective, tag=tag, fields=fields, line_hash=digest(effective, tag, fields)))
        except ValueError as exc:
            errors[index] = str(exc)
    result = dict(added=Counter(), duplicates=0, errors=0, messages=[])
    processed = set()
    db.execute('BEGIN IMMEDIATE')
    try:
        for row in parsed:
            if db.execute('SELECT 1 FROM inbox_records WHERE line_hash=?', (row['line_hash'],)).fetchone():
                result['duplicates'] += 1; processed.add(row['index']); continue
            db.execute('SAVEPOINT inbox_line')
            try:
                dispatch(cfg, db, [row], today)
                insert(db, 'inbox_records', dict(date=row['date'], tag=row['tag'], level='', payload=json.dumps(row['fields'], ensure_ascii=False), levels_json=json.dumps(cfg['levels']), line_hash=row['line_hash']))
            except ValueError as exc:
                db.execute('ROLLBACK TO inbox_line'); db.execute('RELEASE inbox_line')
                errors[row['index']] = str(exc); continue
            db.execute('RELEASE inbox_line')
            result['added'][row['tag']] += 1; processed.add(row['index'])
            if row['tag'] == 'READ' and row['fields'][5]:
                result['messages'].append('Từ lạ: ' + row['fields'][5] + '. Thêm bằng VOCAB kèm nghĩa; chưa tự thêm.')
        from .modules import refresh_modules
        refresh_modules(cfg, db, today)
        # Giữ ngày thật của snapshot đã commit nếu dọn file bị gián đoạn qua đêm.
        db.execute("INSERT INTO meta(key,value) VALUES('pending_inbox',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (json.dumps({'lines': lines, 'dates': effective_dates}, ensure_ascii=False),))
        db.commit()
    except Exception:
        db.rollback()
        raise
    # Có commit nhưng lỗi ghi file: lần sau nhận trùng rồi tiếp tục dọn an toàn.
    inbox_signature = None
    if processed:
        archive = root / 'data/inbox_archive' / (today.isoformat() + '.txt')
        previous = archive.read_text(encoding='utf-8') if archive.exists() else ''
        body = ''.join('@date ' + row['date'] + '\n' + lines[row['index']].rstrip('\r\n') + '\n' for row in parsed if row['index'] in processed)
        atomic_write(archive, previous + body)
    if path.read_bytes() != original:
        result['messages'].append('Inbox đổi khi đang xử lý; giữ toàn bộ file. Chạy ingest lại để dọn dòng đã có.')
    else:
        # Chỉ giữ @date khi còn dòng cần ngữ cảnh; ghim ngày cả dòng lỗi chưa ghi.
        keep = set(range(len(lines))) - processed
        directives = [i for i, raw in enumerate(lines) if raw.strip().lower().startswith('@date')]
        for n, i in enumerate(directives):
            stop = directives[n+1] if n+1 < len(directives) else len(lines)
            remaining = any(j in keep and lines[j].strip() and not lines[j].lstrip().startswith('#') for j in range(i+1,stop))
            if i not in errors and not remaining: keep.discard(i)
        remaining_lines = []
        context = None
        for i, raw in enumerate(lines):
            if i not in keep: continue
            stripped = raw.strip()
            if stripped.lower().startswith('@date'):
                context = effective_dates[i]
            elif stripped and not stripped.startswith('#') and effective_dates[i] is not None and context != effective_dates[i]:
                remaining_lines.append('@date ' + effective_dates[i] + '\n')
                context = effective_dates[i]
            remaining_lines.append(raw)
        content = ''.join(remaining_lines)
        if content != original.decode('utf-8-sig'): atomic_write(path, content)
        info = path.stat(); inbox_signature = (info.st_mtime_ns, info.st_size)
    error_text = ''.join(f'Dòng {i + 1}: {reason}\n{lines[i].rstrip()}\n' for i, reason in sorted(errors.items()))
    atomic_write(root / 'data/inbox_errors.txt', error_text)
    if inbox_signature is not None:
        with db: db.execute("DELETE FROM meta WHERE key='pending_inbox'")
    result['errors'] = len(errors)
    result['inbox_signature'] = inbox_signature
    return result
