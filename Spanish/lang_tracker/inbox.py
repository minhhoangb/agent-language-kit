"""Kiểm tra từng dòng, ghi transaction và chỉ rút dòng đã được lưu an toàn."""
import json
import re
from collections import Counter
from .db import insert
from .utils import SKILLS, DIMENSIONS, CODE_AREAS, WORD_AREAS, iso_date, line_hash, normalize, safe_path, atomic_write

FIELDS = {
    'ERR': ('area code wrong correct sentence severity source', 5),
    'PASS': ('code_or_wrong source', 1),
    'WRITE': ('words sentences minutes scores focus verdict level_note', 6),
    'ISSUE': ('dimension text status', 3),
    'VOCAB': ('word pos meaning_vi example word_level origin grammar_info', 6),
    'VTEST': ('word mode result', 3),
    'READ': ('title text_level words minutes questions unknown_words', 5),
    'EXERCISE': ('module code_or_topic correct total', 4),
    'LISTEN': ('source minutes source_level main_pct detail_pct verbatim_pct subtitle note', 7),
    'SPEAK': ('topic minutes fluency pronunciation vocabulary note', 5),
    'TEST': ('skill test_level result note', 3),
}

def error_codes(cfg):
    mapping = {}
    for line in safe_path(cfg, 'reference/error_codes.md').read_text(encoding='utf-8-sig').splitlines():
        parts = [s.strip() for s in line.split('|')]
        if len(parts) == 3 and parts[0] and parts[1] in CODE_AREAS | WORD_AREAS and not parts[0].startswith('#'):
            mapping[parts[0]] = parts[1]
    return mapping

def parse_line(line, cfg, codes):
    parts = [s.strip() for s in line.split('|')]
    tag = parts.pop(0).upper()
    if tag not in FIELDS:
        raise ValueError(f'Thẻ {tag} không hợp lệ.')
    if tag == 'ISSUE' and len(parts) == 2:
        code, status = parts[0].upper(), normalize(parts[1])
        if not re.fullmatch(r'W-[0-9]{3,}', code):
            raise ValueError('Mã ISSUE phải có dạng W-017; lấy mã từ state Writing.')
        if status not in ('open', 'resolved'):
            raise ValueError('status phải là: open, resolved.')
        return tag, {'issue_code': code, 'status': status}
    field_string, minimum = FIELDS[tag]
    fields = field_string.split()
    if not minimum <= len(parts) <= len(fields):
        raise ValueError(f'{tag} cần từ {minimum} đến {len(fields)} trường, đã có {len(parts)}. Không dùng dấu | trong nội dung.')
    data = dict(zip(fields, parts + [''] * (len(fields) - len(parts))))
    def required(*names):
        for name in names:
            if not data[name]:
                raise ValueError(f'Trường {name} không được trống.')
    def choice(name, options, default=None):
        value = normalize(data[name] or default or '')
        if value not in options:
            raise ValueError(f'{name} phải là: {", ".join(options)}.')
        data[name] = value
    def number(name, low, high=float('inf'), integer=False):
        try:
            value = int(data[name]) if integer else float(data[name])
        except (ValueError, TypeError):
            raise ValueError(f'{name} phải là số hợp lệ.')
        if not low <= value <= high or value == float('inf'):
            raise ValueError(f'{name} nằm ngoài khoảng cho phép ({low}..{high}).')
        data[name] = value
    def level(name):
        data[name] = data[name].upper()
        if data[name] not in cfg['level_scale']:
            raise ValueError(f'{name} phải thuộc A1, A2, B1, B2, C1.')
    if tag == 'ERR':
        choice('area', CODE_AREAS | WORD_AREAS)
        required('code', 'wrong', 'correct', 'sentence')
        data['code'] = data['code'].upper()
        if data['code'] not in codes or codes[data['code']] != data['area']:
            raise ValueError(f'Mã {data["code"]} không có trong bảng mã lỗi hoặc sai area; xem reference/error_codes.md.')
        data['severity'] = data['severity'] or '1'
        number('severity', 1, 2, True)
        choice('source', ('writing', 'exercise'), 'writing')
    elif tag == 'PASS':
        required('code_or_wrong')
        choice('source', ('writing', 'exercise'), 'exercise')
    elif tag == 'WRITE':
        number('words', 1, integer=True)
        number('sentences', 1, integer=True)
        if data['sentences'] > data['words']:
            raise ValueError('Số câu không thể lớn hơn số từ.')
        number('minutes', 0.001)
        scores = {}
        for piece in filter(None, data['scores'].split(',')):
            try:
                key, value = [p.strip() for p in piece.split('=')]
                value = int(value)
            except ValueError:
                raise ValueError('scores cần dạng grammar=3,clarity=2; điểm nguyên 1–4.')
            if key not in DIMENSIONS or key in scores or not 1 <= value <= 4:
                raise ValueError('Chiều điểm sai/trùng hoặc điểm ngoài 1–4.')
            scores[key] = value
        data['scores'] = scores
        choice('focus', DIMENSIONS)
        choice('verdict', ('better', 'same', 'worse'))
    elif tag == 'ISSUE':
        choice('dimension', DIMENSIONS)
        choice('status', ('open', 'resolved'))
        required('text')
    elif tag == 'VOCAB':
        required('word', 'pos', 'meaning_vi', 'example')
        level('word_level')
        choice('origin', ('reading', 'writing', 'listening', 'speaking', 'other'))
    elif tag == 'VTEST':
        required('word')
        choice('mode', ('recognize', 'use'))
        choice('result', ('pass', 'fail'))
    elif tag == 'READ':
        required('title')
        level('text_level')
        number('words', 1, integer=True)
        number('minutes', 0.001)
        questions = {}
        for piece in data['questions'].split(','):
            try:
                key, value = [p.strip() for p in piece.split('=')]
                ok, total = map(int, value.split('/'))
            except ValueError:
                raise ValueError('Điểm đọc cần dạng main=2/2,detail=1/2,infer=0/1,context=1/1.')
            if key not in ('main', 'detail', 'infer', 'context') or key in questions or not 0 <= ok <= total:
                raise ValueError('Loại câu hỏi/trị số đọc sai hoặc trùng.')
            questions[key] = (ok, total)
        if sum(total for _, total in questions.values()) <= 0:
            raise ValueError('Bài đọc cần ít nhất một câu hỏi.')
        data['questions'] = questions
        data['unknown_words'] = [s.strip() for s in data['unknown_words'].split(',') if s.strip()]
        if len(data['unknown_words']) > data['words']:
            raise ValueError('Số từ lạ không thể lớn hơn số từ bài đọc.')
    elif tag == 'EXERCISE':
        choice('module', SKILLS)
        required('code_or_topic')
        number('correct', 0, integer=True)
        number('total', 1, integer=True)
        if data['correct'] > data['total']:
            raise ValueError('Số câu đúng không thể lớn hơn tổng số câu.')
        if data['module'] == 'grammar' and data['code_or_topic'].upper() not in codes:
            raise ValueError('Mã bài tập grammar không có trong reference/error_codes.md.')
    elif tag == 'LISTEN':
        required('source')
        level('source_level')
        number('minutes', 0.001)
        for name in ('main_pct', 'detail_pct', 'verbatim_pct'):
            number(name, 0, 100)
        choice('subtitle', ('none', 'en', 'vi'))
    elif tag == 'SPEAK':
        required('topic')
        number('minutes', 0.001)
        for name in ('fluency', 'pronunciation', 'vocabulary'):
            number(name, 1, 4, True)
    elif tag == 'TEST':
        choice('skill', SKILLS)
        level('test_level')
        choice('result', ('pass', 'fail'))
    return tag, data

def skill_for(tag, data):
    return {'ERR': 'grammar', 'PASS': 'grammar', 'WRITE': 'writing', 'ISSUE': 'writing',
            'VOCAB': 'vocabulary', 'VTEST': 'vocabulary', 'READ': 'reading',
            'LISTEN': 'listening', 'SPEAK': 'speaking'}.get(tag, data.get('skill', data.get('module', 'grammar')))

def dispatch(db, cfg, tag, data, common):
    # Các module đăng ký xử lý ở đây; mỗi module giữ quy tắc riêng.
    if tag in {'ERR', 'PASS', 'EXERCISE'}:
        from .modules.grammar import Grammar
        Grammar(db, cfg, iso_date(common['date'])).ingest([{'tag':tag,'data':data,'common':common}])
    if tag in {'WRITE', 'ISSUE'}:
        from .modules.writing import Writing
        Writing(db,cfg,iso_date(common['date'])).ingest([{'tag':tag,'data':data,'common':common}])
    if tag in {'VOCAB','VTEST','READ','LISTEN','SPEAK'}:
        from .modules import MODULES
        MODULES[skill_for(tag,data)](db,cfg,iso_date(common['date'])).ingest([{'tag':tag,'data':data,'common':common}])
    if tag == 'TEST':
        insert(db, 'level_tests', {**common, **data})

def after_ingest(db, cfg, today):
    from .modules.grammar import Grammar
    Grammar(db, cfg, today).refresh()
    from .modules.writing import Writing
    Writing(db,cfg,today).refresh()
    from .modules.vocabulary import Vocabulary
    Vocabulary(db,cfg,today).refresh()

def recover_inbox(cfg,db,today):
    """Nhận diện commit cũ kể cả khi chạy lại sang ngày hôm sau."""
    journal=safe_path(cfg,'data/inbox_pending.json')
    if not journal.exists():
        return 0
    saved=json.loads(journal.read_text(encoding='utf-8'))
    committed=all(db.execute('SELECT 1 FROM inbox_records WHERE line_hash=?',(key,)).fetchone() for key in saved['hashes'])
    recovered=0
    if committed or 'default_day' in saved:
        # A rolled-back batch still owns its original fallback date; remove no rows.
        remaining=saved['remaining'] if committed else f'@date {saved["default_day"]}\n'+saved['original']
        bom='\ufeff' if saved.get('bom') else ''
        path=safe_path(cfg,'inbox.txt')
        current=path.read_text(encoding='utf-8-sig')
        if current==remaining:
            pass
        elif current==saved['original']:
            atomic_write(path,bom+remaining)
        elif current.startswith(saved['original']) and (
            saved['original'].endswith(('\r','\n')) or current[len(saved['original']):].startswith(('\r','\n'))
        ):
            extra=current[len(saved['original']):]
            first_record=next((line.strip() for line in extra.splitlines() if line.strip() and not line.lstrip().startswith('#')), '')
            if first_record and not first_record.lower().startswith('@date'):
                print(f'Cảnh báo: phần mới sau phục hồi thiếu @date; đang dùng ngày {today}. Thêm @date YYYY-MM-DD với ngày buổi học để tránh ghi sai ngày.')
            atomic_write(path,bom+remaining+f'\n@date {today}\n'+extra)
        else:
            raise ValueError('Inbox đã sửa trong khi lô cũ chưa hoàn tất. Giữ nguyên inbox hiện tại; đối chiếu original/remaining trong data/inbox_pending.json và archive để xác định ngày gốc trước khi tiếp tục.')
        recovered=len(saved['hashes']) if committed else 0
        print(f'Đã phục hồi ngày gốc của lô cũ; {recovered} dòng đã lưu, không nhập lại.')
    journal.unlink()
    return recovered

def ingest(cfg, db, today):
    recovered=recover_inbox(cfg,db,today)
    path = safe_path(cfg, 'inbox.txt')
    bom='\ufeff' if path.read_bytes().startswith(b'\xef\xbb\xbf') else ''
    original = path.read_text(encoding='utf-8-sig')
    lines = original.splitlines(keepends=True)
    day, valid, errors = today, [], []
    explicit_date = False
    warned_dates = set()
    undated = set()
    codes = error_codes(cfg)
    for index, line in enumerate(lines):
        text = line.strip()
        if not text or text.startswith('#'):
            continue
        if text.lower().startswith('@date'):
            explicit_date = True
            try:
                directive, value = text.split()
                if directive.lower() != '@date':
                    raise ValueError()
                day = iso_date(value)
            except ValueError:
                day = None
                errors.append((index + 1, 'Ngày không hợp lệ; cần @date YYYY-MM-DD.', text))
            continue
        try:
            if day is None:
                raise ValueError('Sửa dòng @date phía trên trước khi nhập bản ghi này.')
            if not explicit_date:
                undated.add(index)
            if not explicit_date and day not in warned_dates:
                print(f'Cảnh báo: thiếu @date trước dòng {index + 1}; đang dùng ngày {day}. Thêm @date YYYY-MM-DD với ngày buổi học để tránh ghi sai ngày.')
                warned_dates.add(day)
            tag, data = parse_line(text, cfg, codes)
            skill = skill_for(tag, data)
            common = {'date': str(day), 'level': cfg['levels'][skill], 'line_hash': line_hash(day, text)}
            valid.append((index, tag, data, common))
        except ValueError as exc:
            errors.append((index + 1, str(exc), text))
    added, duplicates, processed = Counter(), 0, set()
    notices = []
    # Ghi toàn bộ lô hợp lệ trong cùng transaction; lỗi DB rollback cả lô.
    with db:
        db.execute('BEGIN IMMEDIATE')
        for index, tag, data, common in valid:
            if db.execute('SELECT 1 FROM inbox_records WHERE line_hash=?', (common['line_hash'],)).fetchone():
                duplicates += 1
                processed.add(index)
                continue
            db.execute('SAVEPOINT inbox_line')
            try:
                dispatch(db, cfg, tag, data, common)
                insert(db, 'inbox_records', {**common, 'tag': tag, 'payload': json.dumps(data, ensure_ascii=False)})
                db.execute('RELEASE inbox_line')
                added[tag] += 1
                processed.add(index)
                if tag == 'VOCAB' and normalize(data['pos']) in {'n', 'noun', 'danh từ', 'sustantivo', 'n.m', 'n.f'}:
                    if not data['grammar_info']:
                        notices.append('Cảnh báo: danh từ ' + data['word'] + ' thiếu grammar_info (mạo từ + giống).')
                    if not normalize(data['word']).startswith(('el ', 'la ', 'los ', 'las ', 'un ', 'una ')):
                        notices.append('Cảnh báo: danh từ ' + data['word'] + ' nên lưu kèm mạo từ el/la.')
                if tag == 'READ' and data['unknown_words']:
                    notices.append('Từ lạ: ' + ', '.join(data['unknown_words']) + '. Thêm bằng VOCAB kèm nghĩa; chưa tự thêm vào kho.')
            except ValueError as exc:
                db.execute('ROLLBACK TO inbox_line')
                db.execute('RELEASE inbox_line')
                errors.append((index + 1, str(exc), lines[index].strip()))
        after_ingest(db, cfg, today)
        remaining=''.join(line for index,line in enumerate(lines) if index not in processed)
        if processed and not errors:
            remaining=''.join(line for line in remaining.splitlines(keepends=True) if not line.strip().lower().startswith('@date'))
        elif undated - processed:
            remaining=f'@date {today}\n'+remaining
        needs_cleanup=bool(processed) or remaining != original
        if needs_cleanup:
            atomic_write(safe_path(cfg,'data/inbox_pending.json'),json.dumps({
                'original':original,'remaining':remaining,'default_day':str(today),'bom':bool(bom),
                'hashes':[common['line_hash'] for index,tag,data,common in valid if index in processed]},ensure_ascii=False))
        # Archive trước commit/rút inbox: nếu ghi thất bại, transaction rollback.
        if processed:
            archive = safe_path(cfg, 'data/inbox_archive', str(today) + '.txt')
            previous = archive.read_text(encoding='utf-8') if archive.exists() else ''
            content = f'\n# Lô xử lý ngày {today}; giữ chỉ thị ngày gốc\n@date {today}\n'
            for index, line in enumerate(lines):
                if index in processed or line.strip().lower().startswith('@date'):
                    content += line.rstrip('\r\n') + '\n'
            atomic_write(archive, previous + content)
        error_file = safe_path(cfg, 'data/inbox_errors.txt')
        atomic_write(error_file, ''.join(f'Dòng {n}: {reason}\n{line}\n\n' for n, reason, line in sorted(errors)))
    acknowledged = original
    if needs_cleanup:
        # Người dùng vừa lưu thêm nội dung thì giữ nguyên, lần sau hash loại trùng.
        if path.read_text(encoding='utf-8-sig') == original:
            atomic_write(path,bom+remaining)
            safe_path(cfg,'data/inbox_pending.json').unlink()
            acknowledged = remaining
        else:
            notices.append('Inbox vừa thay đổi; đã giữ nguyên file. Chạy ingest lại để xử lý phần mới.')
    result = {'added': dict(added), 'duplicates': duplicates, 'errors': errors, 'notices': notices,
              'recovered': recovered, 'inbox_snapshot': acknowledged}
    print('Đã thêm: ' + (', '.join(f'{k}: {v}' for k, v in sorted(added.items())) or '0 bản ghi'))
    print(f'Dòng lỗi: {len(errors)}; đã có, bỏ qua: {duplicates}.')
    for notice in notices:
        print(notice)
    if errors:
        print('Sửa các dòng còn lại trong inbox.txt; xem data/inbox_errors.txt để biết lý do.')
    return result
