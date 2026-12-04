"""Kiểm tra từng dòng, commit một lần, lưu archive trước khi rút inbox."""
from collections import Counter
from contextlib import closing
from datetime import date
import hashlib
import json
import re
from .config import load_config, SKILLS, LEVELS
from .db import connect, insert
from .utils import inside, atomic_write, project_lock, normalize

CODE_AREAS = {'grammar', 'punctuation', 'cohesion', 'style'}
WORD_AREAS = {'vocab', 'collocation', 'preposition', 'spelling'}
SIZES = {'ERR': (6,7), 'PASS':(1,2), 'WRITE':(6,7), 'ISSUE':(3,3),
         'VOCAB':(6,7), 'VTEST':(3,3), 'READ':(5,6), 'EXERCISE':(4,4),
         'LISTEN':(7,8), 'SPEAK':(5,6), 'TEST':(3,4)}


def error_codes(root):
    codes = {}
    for line in inside(root, 'reference', 'error_codes.md').read_text(encoding='utf-8-sig').splitlines():
        parts = [p.strip() for p in line.split('|')]
        if len(parts) == 3 and re.fullmatch(r'[A-Z]+-[A-Z0-9-]+', parts[0]):
            codes[parts[0]] = parts[1]
    return codes


def numeric(value, label, minimum=0, maximum=None, integer=False):
    try:
        result = int(value) if integer else float(value)
    except ValueError as exc:
        raise ValueError(f'{label} phải là số' + (' nguyên.' if integer else '.')) from exc
    import math
    if not math.isfinite(result) or result < minimum or (maximum is not None and result > maximum):
        raise ValueError(f'{label} ngoài khoảng cho phép ({minimum}..{maximum or "không giới hạn"}).')
    return result


def choice(value, allowed, label):
    if value not in allowed:
        raise ValueError(f'{label} phải là: {", ".join(allowed)}.')
    return value


def parse(raw, day, cfg, codes):
    parts = [p.strip() for p in raw.split('|')]
    tag, fields = parts[0].upper(), parts[1:]
    if tag not in SIZES:
        raise ValueError('Thẻ không hợp lệ: ' + tag)
    lo, hi = SIZES[tag]
    code_update = tag == 'ISSUE' and len(fields) == 2
    if not code_update and not lo <= len(fields) <= hi:
        raise ValueError(f'{tag} cần {lo}..{hi} trường; không dùng dấu | trong nội dung.')
    if not code_update:
        fields += [''] * (hi - len(fields))
    f = fields
    row = {}
    skill = {'ERR':'grammar','PASS':'grammar','WRITE':'writing','ISSUE':'writing',
             'VOCAB':'vocabulary','VTEST':'vocabulary','READ':'reading','EXERCISE':'grammar',
             'LISTEN':'listening','SPEAK':'speaking','TEST':'grammar'}[tag]
    if tag == 'ERR':
        area = choice(f[0].lower(), sorted(CODE_AREAS | WORD_AREAS), 'area')
        code = f[1].upper()
        if code not in codes or codes[code] != area:
            raise ValueError(f'Mã lỗi {code} không có trong bảng mã tiếng Đức hoặc sai area.')
        if not all(f[2:5]):
            raise ValueError('ERR cần cụm sai, cụm đúng và câu ví dụ.')
        row = dict(area=area,key=code if area in CODE_AREAS else normalize(f[2]),code=code,
                   wrong=f[2],correct=f[3],sentence=f[4],severity=numeric(f[5],'severity',1,2,True),
                   source=choice(f[6].lower() or 'writing',['writing','exercise'],'source'),result='fail')
    elif tag == 'PASS':
        if not f[0]:
            raise ValueError('PASS cần mã lỗi hoặc cụm từng sai.')
        row = dict(target=f[0],source=choice(f[1].lower() or 'exercise',['writing','exercise'],'source'))
    elif tag == 'WRITE':
        row = dict(words=numeric(f[0],'số từ',1,integer=True),sentences=numeric(f[1],'số câu',1,integer=True),
                   minutes=numeric(f[2],'số phút',0.01), focus=choice(f[4],cfg['writing']['dimensions'],'focus'),
                   verdict=choice(f[5],['better','same','worse'],'verdict'),level_note=f[6])
        for dim in cfg['writing']['dimensions']:
            row['score_' + dim] = None
        for pair in f[3].split(',') if f[3] else []:
            k,v = pair.split('=')
            choice(k.strip(), cfg['writing']['dimensions'],'chiều chấm điểm')
            row['score_' + k.strip()] = numeric(v,'điểm',1,4,True)
    elif tag == 'ISSUE':
        if code_update:
            code = f[0].upper()
            if not re.fullmatch(r'W-[0-9]{3,}', code):
                raise ValueError('Mã ISSUE phải có dạng W-017; lấy mã từ state Writing.')
            row = dict(issue_code=code,status=choice(f[1],['open','resolved'],'status'))
        else:
            if not f[1]:
                raise ValueError('ISSUE cần mô tả vấn đề.')
            row = dict(dimension=choice(f[0],cfg['writing']['dimensions'],'dimension'),text=f[1],
                       normalized_text=normalize(f[1]),status=choice(f[2],['open','resolved'],'status'))
    elif tag == 'VOCAB':
        if not all(f[:4]):
            raise ValueError('VOCAB cần từ, loại từ, nghĩa tiếng Việt và ví dụ.')
        row = dict(word=normalize(f[0]),display_word=f[0],pos=f[1],meaning_vi=f[2],example=f[3],
                   word_level=choice(f[4],LEVELS,'word_level'),origin=choice(f[5],['reading','writing','listening','speaking','other'],'origin'),grammar_info=f[6])
    elif tag == 'VTEST':
        row = dict(word=normalize(f[0]),mode=choice(f[1],['recognize','use'],'mode'),result=choice(f[2],['pass','fail'],'result'))
    elif tag == 'READ':
        if not f[0]:
            raise ValueError('READ cần tiêu đề.')
        row = dict(title=f[0],text_level=choice(f[1],LEVELS,'level bài đọc'),words=numeric(f[2],'số từ',1,integer=True),minutes=numeric(f[3],'số phút',0.01),unknown_words=f[5])
        for k in ['main','detail','infer','context']:
            row[k+'_ok'] = row[k+'_total'] = 0
        for pair in f[4].split(','):
            key,ratio = pair.split('=')
            key = choice(key.strip(),['main','detail','infer','context'],'loại câu hỏi')
            a,b = ratio.split('/')
            total = numeric(b,'tổng câu hỏi',1,integer=True)
            row[key+'_total'] = total
            row[key+'_ok'] = numeric(a,'số đúng',0,total,True)
        row['unknown_count'] = len([w for w in f[5].split(',') if w.strip()])
        if row['unknown_count'] > row['words']:
            raise ValueError('Số từ lạ vượt số từ bài đọc.')
        row['wpm'] = row['words']/row['minutes']
        row['unknown_ratio'] = row['unknown_count']/row['words']
    elif tag == 'EXERCISE':
        skill = choice(f[0],SKILLS,'module')
        total = numeric(f[3],'tổng câu',1,integer=True)
        if not f[1]:
            raise ValueError('EXERCISE cần mã/chủ đề.')
        if skill == 'grammar' and f[1] not in codes:
            raise ValueError('Mã bài tập grammar không có trong bảng mã tiếng Đức.')
        row = dict(module=skill,code_or_topic=f[1],correct=numeric(f[2],'số đúng',0,total,True),total=total)
    elif tag == 'LISTEN':
        if not f[0]:
            raise ValueError('LISTEN cần nguồn nghe.')
        row = dict(source=f[0],minutes=numeric(f[1],'phút',0.01),source_level=choice(f[2],LEVELS,'level nguồn'),
                   main_pct=numeric(f[3],'ý chính %',0,100),detail_pct=numeric(f[4],'chi tiết %',0,100),
                   verbatim_pct=numeric(f[5],'từng chữ %',0,100),subtitle=choice(f[6],['none','en','vi'],'subtitle'),note=f[7])
    elif tag == 'SPEAK':
        if not f[0]:
            raise ValueError('SPEAK cần chủ đề.')
        row = dict(topic=f[0],normalized_topic=normalize(f[0]),minutes=numeric(f[1],'phút',0.01),
                   fluency=numeric(f[2],'lưu loát',1,4,True),pronunciation=numeric(f[3],'phát âm',1,4,True),
                   vocabulary=numeric(f[4],'vốn từ',1,4,True),note=f[5])
    elif tag == 'TEST':
        skill = choice(f[0],SKILLS,'skill')
        row = dict(skill=skill,test_level=choice(f[1],LEVELS,'mức kiểm tra'),result=choice(f[2],['pass','fail'],'result'),note=f[3])
    digest = hashlib.sha256((day.isoformat()+'|'+tag+'|'+'|'.join(fields)).encode('utf-8')).hexdigest()
    row.update(date=day.isoformat(),level=cfg['levels'][skill],line_hash=digest)
    return tag, row


def store(con, tag, row, cfg, today):
    # Các module được bổ sung lần lượt theo milestone; nhật ký là nguồn gốc.
    from .modules import handlers
    if tag in handlers():
        return handlers()[tag](con, cfg, today).ingest([row])
    table = {'ERR':'errors','EXERCISE':'exercises','WRITE':'writing_sessions','ISSUE':'issue_events',
             'READ':'reading_log','LISTEN':'listening_log','SPEAK':'speaking_log','TEST':'level_tests'}.get(tag)
    if table:
        return insert(con,table,row)
    raise ValueError(f'{tag}: module chưa sẵn sàng.')


def ingest(root, today):
    cfg = load_config(root)
    with project_lock(root), closing(connect(root)) as con:
        path = inside(root, 'inbox.txt')
        original = path.read_bytes()
        text = original.decode('utf-8-sig')
        lines = text.splitlines(keepends=True)
        codes = error_codes(root)
        parsed, errors = [], []
        pending_row=con.execute('SELECT value FROM meta WHERE key="pending_ingest"').fetchone()
        pending=json.loads(pending_row[0]) if pending_row else None
        default_day=today
        recovered_dates={}
        recovered_line_days={}
        if pending:
            if 'original_text' in pending and not any(
                text == snapshot or (snapshot and any(text.startswith(snapshot.rstrip('\r\n')+newline)
                                                       for newline in ('\n','\r\n','\r')))
                for snapshot in (pending['original_text'], pending['remaining'])
            ):
                raise ValueError('Inbox đã sửa khi lượt nhập cũ chưa dọn xong; giữ nguyên inbox và pending_ingest để đối chiếu ngày gốc trước khi tiếp tục.')
            # Hoàn thành archive của commit cũ trước khi bắt đầu lượt mới.
            archive=inside(root,'data','inbox_archive',pending['archive_day']+'.txt')
            before=archive.read_text(encoding='utf-8') if archive.exists() else ''
            if pending['archive_text']:
                atomic_write(archive,before+pending['archive_text'])
            recovered_dates=pending['line_dates']
            if 'undated_days' in pending:
                recovered_dates={}
                if text.startswith(pending['original_text']):
                    recovered_line_days=pending['undated_days']
            if hashlib.sha256(original).hexdigest()==pending['inbox_digest']:
                default_day=date.fromisoformat(pending['default_day'])
            print('Đang hoàn tất lượt nhập bị gián đoạn; giữ ngày gốc cho các dòng đã lưu.')
        day=default_day
        explicit_date=False
        warned_dates=set()
        undated_days={}
        for i, line in enumerate(lines):
            clean = line.strip()
            if not clean or clean.startswith('#'):
                continue
            if clean.startswith('@date'):
                explicit_date=True
                try:
                    token = clean.split()
                    if len(token) != 2 or token[0] != '@date':
                        raise ValueError('Ngày phải có dạng @date YYYY-MM-DD.')
                    day = date.fromisoformat(token[1])
                except ValueError:
                    day = None
                    errors.append((i+1,'Ngày không hợp lệ; dùng @date YYYY-MM-DD.',clean))
                continue
            try:
                if day is None:
                    raise ValueError('Ngày phía trên bị sai; sửa @date trước.')
                recovered_day=recovered_line_days.get(str(i),recovered_dates.get(clean)) if not explicit_date else None
                effective_day=date.fromisoformat(recovered_day) if recovered_day else day
                if not explicit_date:
                    undated_days[i]=effective_day.isoformat()
                if not explicit_date and effective_day not in warned_dates:
                    print(f'Cảnh báo: thiếu @date trước dòng {i + 1}; đang dùng ngày {effective_day}. Thêm @date YYYY-MM-DD với ngày buổi học để tránh ghi sai ngày.')
                    warned_dates.add(effective_day)
                tag,row = parse(clean,effective_day,cfg,codes)
                parsed.append((i,tag,row,line))
            except (ValueError, TypeError) as exc:
                errors.append((i+1,str(exc),clean))
        added, duplicates, done = Counter(), 0, []
        with con:
            # SAVEPOINT đầu tiên tự mở transaction; phải BEGIN ngoài để RELEASE không commit sớm.
            con.execute('BEGIN IMMEDIATE')
            for i,tag,row,line in parsed:
                if con.execute('SELECT 1 FROM inbox_records WHERE line_hash=?',(row['line_hash'],)).fetchone():
                    duplicates += 1
                    done.append(i)
                    continue
                # SAVEPOINT cho lỗi tham chiếu người dùng; lỗi SQLite rollback cả batch.
                con.execute('SAVEPOINT row_ingest')
                try:
                    store(con,tag,row,cfg,today)
                    insert(con,'inbox_records',{k:row[k] for k in ('date','level','line_hash')} | dict(tag=tag,raw=line.rstrip('\r\n')))
                except ValueError as exc:
                    con.execute('ROLLBACK TO row_ingest')
                    errors.append((i+1,str(exc),line.strip()))
                else:
                    done.append(i)
                    added[tag] += 1
                finally:
                    con.execute('RELEASE row_ingest')
            from .modules import refresh
            refresh(con,cfg,today)
            # Pin rejected legacy lines before parsing can succeed on a later day.
            remaining=[]
            retained_day=None
            for i,line in enumerate(lines):
                if i in done:
                    continue
                if i in undated_days and undated_days[i] != retained_day:
                    retained_day=undated_days[i]
                    remaining.append(f'@date {retained_day}\n')
                remaining.append(line)
            remaining=''.join(remaining)
            needs_cleanup=bool(done) or remaining != text
            if needs_cleanup:
                archive_text=''.join(f'@date {row["date"]}\n{line.rstrip()}\n' for i,tag,row,line in parsed if i in done)
                receipt=dict(inbox_digest=hashlib.sha256(original).hexdigest(),default_day=default_day.isoformat(),
                             archive_day=today.isoformat(),archive_text=archive_text,
                             line_dates={line.strip():row['date'] for i,tag,row,line in parsed if i in done},
                             original_text=text,remaining=remaining,undated_days=undated_days)
                receipt['line_dates'].update({lines[i].strip():day for i,day in undated_days.items()})
                con.execute('INSERT OR REPLACE INTO meta(key,value) VALUES ("pending_ingest",?)',
                            (json.dumps(receipt,ensure_ascii=False),))
        # Nếu archive/đĩa lỗi, inbox nguyên vẹn; lần sau chống trùng bằng DB.
        if done:
            archive = inside(root,'data','inbox_archive',today.isoformat()+'.txt')
            before = archive.read_text(encoding='utf-8') if archive.exists() else ''
            atomic_write(archive,before+receipt['archive_text'])
        atomic_write(inside(root,'data','inbox_errors.txt'),''.join(f'Dòng {n}: {why}\n{raw}\n' for n,why,raw in errors))
        changed=path.read_bytes()!=original
        if changed:
            print('Inbox vừa được sửa khi đang xử lý; giữ nguyên file. Chạy ingest lần nữa để dọn dòng đã có.')
        elif needs_cleanup:
            atomic_write(path, ('\ufeff' if original.startswith(b'\xef\xbb\xbf') else '')+remaining)
        if not changed:
            with con:
                con.execute('DELETE FROM meta WHERE key="pending_ingest"')
        print('Đã thêm: '+(', '.join(f'{k}: {v}' for k,v in added.items()) or '0')+f'; {len(errors)} dòng lỗi; {duplicates} đã có, bỏ qua.')
        for n,why,_ in errors:
            print(f'Dòng {n}: {why}')
        for i,tag,row,line in parsed:
            if i in done and tag == 'READ' and row['unknown_words']:
                print('Nhắc: thêm từ lạ bằng VOCAB kèm nghĩa: '+row['unknown_words'])
        from .backup import backup
        from .export_excel import export_all
        try:
            backup(root,cfg,today)
        except (OSError,ValueError) as exc:
            print(f'Chưa sao lưu được: {exc}. Dữ liệu đã nhập vẫn ở DB; chạy backup sau.')
        export_all(root,cfg)
        return dict(added=dict(added),duplicates=duplicates,errors=errors)
