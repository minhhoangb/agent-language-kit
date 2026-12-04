"""Kế hoạch ngắn và báo cáo theo chỉ số riêng của từng kỹ năng."""
import calendar
from copy import deepcopy
from datetime import date, timedelta
from pathlib import Path
from .modules import available_modules, refresh_modules
from .modules.grammar import GRAMMAR_AREAS, lifecycle, item_key
from .modules.reading import KINDS, LABELS, accuracy
from .utils import SKILLS, LEVELS, DIMENSIONS, mean, fmt, compact, week_start, atomic_write


def recent_performance(cfg, db, today):
    modules = available_modules(cfg, db, today)
    writing = modules['writing'].averages(modules['writing'].sessions(5))
    exercises = db.execute("SELECT correct,total FROM exercises WHERE module='grammar' AND level=? AND date<=? ORDER BY date DESC,id DESC LIMIT 5", (cfg['levels']['grammar'], today.isoformat())).fetchall()
    reviews = db.execute('SELECT result FROM vocab_reviews WHERE level=? AND date<=? ORDER BY date DESC,id DESC LIMIT 20', (cfg['levels']['vocabulary'], today.isoformat())).fetchall()
    return dict(grammar=mean([r['correct']/r['total'] for r in exercises]),
                writing=mean([v / 4 for v in writing.values() if v is not None]),
                vocabulary=mean([int(r['result'] == 'pass') for r in reviews]),
                reading=mean([accuracy(r) for r in modules['reading'].logs()[:5]]),
                listening=(modules['listening'].plan_items()['main_none'] / 100 if modules['listening'].plan_items()['main_none'] is not None else None),
                speaking=mean([v/4 for v in modules['speaking'].plan_items()['averages'].values() if v is not None]))


def allocations(cfg, db, today):
    """Chỉ phân bổ thời gian chung; từng kỹ năng vẫn tự đánh giá riêng."""
    performance = recent_performance(cfg, db, today); plan = cfg['weekly_plan']
    total = plan['minutes_per_day']
    minimum = min(plan['minimum_minutes_per_skill'], total // len(SKILLS))
    weights = {s: (len(LEVELS)-LEVELS.index(cfg['levels'][s]))*plan['level_weight'] + (1 - (performance[s] if performance[s] is not None else 0))*plan['weakness_weight'] for s in SKILLS}
    remaining = total - minimum * len(SKILLS)
    exact = {s: remaining * w / sum(weights.values()) for s,w in weights.items()}
    result = {s: minimum + int(exact[s]) for s in SKILLS}
    order = sorted(SKILLS, key=lambda s: (exact[s] - int(exact[s]), weights[s]), reverse=True)
    for s in order[:total-sum(result.values())]: result[s] += 1
    return result


def weekly_plan(cfg, db, today):
    refresh_modules(cfg, db, today)
    modules = available_modules(cfg, db, today); minutes = allocations(cfg, db, today)
    # Chạy Chủ nhật thì lập tuần tiếp theo; các ngày khác lập tuần hiện tại.
    start = week_start(today + timedelta(days=1) if today.weekday() == 6 else today, cfg)
    end = start + timedelta(days=6); year, week, _ = start.isocalendar()
    performance = recent_performance(cfg, db, today)
    order = sorted(SKILLS, key=lambda s: (LEVELS.index(cfg['levels'][s]), performance[s] if performance[s] is not None else -1))
    grammar = modules['grammar'].plan_items(); writing = modules['writing'].plan_items()
    vocab = modules['vocabulary'].plan_items(); reading = modules['reading'].plan_items(); speaking = modules['speaking'].plan_items()
    lines = [f'# Kế hoạch tuần {year}-W{week:02d} ({start:%d/%m}–{end:%d/%m})', f'Thời gian mỗi ngày: {cfg["weekly_plan"]["minutes_per_day"]} phút', '## Thứ tự ưu tiên kỹ năng']
    for i,s in enumerate(order, 1): lines.append(f'{i}. {s.title()} ({cfg["levels"][s]}): {minutes[s]} phút/ngày')
    lines += ['## Writing', 'Trọng tâm: ' + ('; '.join(compact(v, 45) for v in writing['focus'][:2]) or 'duy trì') + ' | Giảm: ' + (','.join(writing['reduce']) or 'chưa có'), '## Grammar']
    for e in grammar['grammar']:
        card = Path('Grammar') / cfg['levels']['grammar'] / 'cards' / (e['code'] + '.md')
        label = card.as_posix() if (Path(cfg['root']) / card).is_file() else 'chưa có thẻ, nhờ AI soạn'
        lines.append(f'- {e["code"]}: {e["fails_30d"]} lần/30 ngày, {e["status"]} | {label}')
    lines += ['## Vocabulary', 'Ôn: ' + (', '.join(compact(w['word'], 20) for w in vocab['due'][:10]) or 'chưa đến hạn') + '; lỗi: ' + (', '.join(compact(e['display_wrong'], 20) for e in grammar['vocabulary']) or 'chưa có'),
              '## Reading', f'{reading["count"]} chat/tuần, nhắm {LABELS[reading["target"]]}. Tự đọc hằng ngày không tính vào số chat.', '## Listening / Speaking', f'Tối thiểu tuần: {minutes["listening"]*7} phút nghe, {minutes["speaking"]*7} phút nói; nói lại {compact(speaking["repeat"] or "chủ đề quen", 25)}.', '## Lịch gợi ý']
    abbreviations = dict(grammar='G', vocabulary='V', reading='R', writing='W', listening='L', speaking='S')
    schedule = ' / '.join(f'{abbreviations[s]} {minutes[s]}p' for s in order)
    lines.append('G=Grammar, V=Vocabulary, R=tự đọc Reading hằng ngày, W=Writing, L=Listening, S=Speaking. Phút học không phải số chat.')
    for day in ('T2','T3','T4','T5','T6','T7','CN'):
        lines.append(f'{day}: {schedule}; ≥{cfg["weekly_plan"]["min_daily_writing_sentences"]} câu viết.')
    lines += ['## Việc tuần này', '- [ ] Dán bản kế hoạch *-ai.md và state cho AI để nhận bài tập.', '- [ ] Nhập kết quả vào inbox, chạy ingest; ôn từ đến hạn.', '- [ ] Cuối tuần chạy check-level và tự đánh giá.']
    with db:
        for e in grammar['grammar'] + grammar['vocabulary']:
            db.execute('INSERT OR IGNORE INTO practice_plan(date,level,area,key,week) VALUES(?,?,?,?,?)', (today.isoformat(), cfg['levels']['grammar'], e['area'], e['key'], start.isoformat()))
        modules['grammar'].refresh()
    text = '\n'.join(lines) + '\n'
    atomic_write(Path(cfg['root']) / 'progress' / f'plan-{year}-W{week:02d}.md', text)
    ai_text = ai_weekly_plan(cfg, modules, minutes, order, grammar, start, end, year, week)
    atomic_write(Path(cfg['root']) / 'progress' / f'plan-{year}-W{week:02d}-ai.md', ai_text)
    return text


def ai_weekly_plan(cfg, modules, minutes, order, grammar, start, end, year, week):
    """Bản dành cho AI dùng cùng số liệu, không dịch bản tiếng Việt bằng API."""
    writing = modules['writing'].plan_items(for_ai=True)
    vocab = modules['vocabulary'].plan_items()
    reading = modules['reading'].plan_items()
    speaking = modules['speaking'].plan_items()
    lines = [f'# Weekly plan {year}-W{week:02d} ({start} to {end})',
             'Teach and explain in Vietnamese; use the corresponding English state files.',
             f'Daily budget: {cfg["weekly_plan"]["minutes_per_day"]} min. Skill priority / daily minutes:']
    lines.extend(f'- {s}: {cfg["levels"][s]}, {minutes[s]} min' for s in order)
    lines.append('Writing focus: ' + ('; '.join(compact(v, 45) for v in writing['focus'][:2]) or 'maintain'))
    lines.append('Reduce writing time on: ' + (', '.join(writing['reduce']) or 'none'))
    lines.append('Grammar targets:')
    for e in grammar['grammar']:
        card = Path('Grammar') / cfg['levels']['grammar'] / 'cards' / (e['code'] + '.md')
        label = card.as_posix() if (Path(cfg['root']) / card).is_file() else 'no card; ask AI to draft one'
        lines.append(f'- {e["code"]}: {e["fails_30d"]} fails/30d, {e["status"]}; {label}')
    lines += ['Vocabulary due: ' + (', '.join(compact(w['word'], 20) for w in vocab['due'][:10]) or 'none'),
              'Lexical errors: ' + (', '.join(compact(e['display_wrong'], 20) for e in grammar['vocabulary']) or 'none'),
              f'New-word limit: {cfg["vocabulary"]["weekly_new_words_max"]}/week.',
              f'Reading: {reading["count"]} chats/week; target={reading["target"]}. Daily independent reading does not count as chats.',
              f'Weekly minimum: listening={minutes["listening"]*7} min, speaking={minutes["speaking"]*7} min.',
              'Repeat speaking topic: ' + compact(speaking['repeat'] or 'a familiar topic', 25),
              f'Mon–Sun: daily Reading minutes are independent reading, not extra chats; write at least {cfg["weekly_plan"]["min_daily_writing_sentences"]} sentences/day.',
              'Practice recurring issues before new material. End sessions with actual inbox records only.']
    return '\n'.join(lines) + '\n'


def month_bounds(month):
    try:
        start = date.fromisoformat(month + '-01')
        if start.strftime('%Y-%m') != month: raise ValueError()
        return start, start.replace(day=calendar.monthrange(start.year, start.month)[1])
    except ValueError:
        raise ValueError('Tháng phải dạng YYYY-MM, ví dụ 2026-11.') from None


def monthly_report(cfg, db, today, month, level=None):
    start,end = month_bounds(month)
    previous_end = start - timedelta(days=1); previous_start = previous_end.replace(day=1)
    bounds = [(start,end), (previous_start,previous_end)]
    def rows(table, begin, finish):
        sql = f'SELECT * FROM {table} WHERE date BETWEEN ? AND ?'
        args = [begin.isoformat(), finish.isoformat()]
        if level: sql += ' AND level=?'; args.append(level)
        return [dict(r) for r in db.execute(sql + ' ORDER BY date,id', args)]
    def pair(values, digits=1): return ' / '.join(fmt(v, digits) for v in values)
    lines = [f'# Báo cáo {month}' + (f' – mức {level}' if level else ''), 'Số liệu: tháng này / tháng trước. Chưa có = thiếu mẫu.']
    write = [rows('writing_sessions',a,b) for a,b in bounds]
    lines += ['## Writing', 'Điểm: ' + '; '.join(d + ' ' + pair([mean([r['score_'+d] for r in group]) for group in write]) for d in DIMENSIONS),
              'Từ: ' + pair([sum(r['words'] for r in g) for g in write],0) + '; lỗi/100 từ: ' + pair([sum(r['errors_count'] for r in g)*100/sum(r['words'] for r in g) if g else None for g in write]) + '; từ/câu: ' + pair([sum(r['words'] for r in g)/sum(r['sentences'] for r in g) if g else None for g in write])]
    issue_groups = [rows('issue_events',a,b) for a,b in bounds]
    lines.append('Vấn đề mới: ' + pair([sum(1 for r in db.execute('SELECT * FROM writing_issues WHERE first_seen BETWEEN ? AND ?', (a.isoformat(), b.isoformat()))) for a,b in bounds],0) + '; lượt giải quyết: ' + pair([len({(r['dimension'],r['text']) for r in g if r['status']=='resolved'}) for g in issue_groups],0))
    grammar = available_modules(cfg, db, today)['grammar']
    transitions = []
    for a,b in bounds:
        fixed = reopened = opened = 0
        for key,events in grammar.histories(b, level).items():
            fails = [e for e in events if e['result']=='fail']
            if fails and a.isoformat() <= min(e['date'] for e in fails) <= b.isoformat(): opened += 1
            before, count_before = lifecycle(events, a-timedelta(days=1), cfg['grammar'])
            cursor = a
            while cursor <= min(b,today):
                after, count_after = lifecycle(events,cursor,cfg['grammar'])
                if after=='FIXED' and before!='FIXED': fixed += 1
                reopened += max(0,count_after-count_before)
                before,count_before = after,count_after; cursor += timedelta(days=1)
        transitions.append((fixed,opened,reopened))
    error_groups = [[e for e in rows('errors',a,b) if e['result']=='fail'] for a,b in bounds]
    counts = []
    for group in error_groups:
        counter = {}
        for e in group:
            key = item_key(e); counter[key] = counter.get(key,0)+1
        counts.append(counter)
    top = sorted(counts[0], key=lambda k:-counts[0][k])[:5]
    absent = sorted(set(counts[1])-set(counts[0]))
    lines += ['## Grammar', 'FIXED/mới/REOPENED: ' + ' / '.join('/'.join(map(str,t)) for t in transitions) + '.',
              'Lặp: ' + ('; '.join(f'{compact(k,22)} {counts[0][k]}/{counts[1].get(k,0)}' for k in top) or 'chưa có') + '; hết tái phạm: ' + (', '.join(compact(k,22) for k in absent[:5]) or 'chưa có')]
    vocab_module = available_modules(cfg, db, today)['vocabulary']
    words = []
    usable = []
    retention = []
    for a,b in bounds:
        all_words = [w for w in vocab_module.words_at(min(b,today)) if not level or w['level']==level]
        words.append([w for w in all_words if a.isoformat() <= w['added_date'] <= b.isoformat()])
        usable.append(sum(vocab_module.snapshot(w,min(b,today))['box_use'] >= cfg['vocabulary']['usable_box'] for w in all_words))
        by_id = {w['id']: w for w in all_words}
        samples = {7:[],30:[]}
        for w in all_words:
            last = {m:w['added_date'] for m in ('recognize','use')}
            for review in db.execute('SELECT * FROM vocab_reviews WHERE word_id=? AND date<=? ORDER BY date,id', (w['id'],b.isoformat())):
                gap = (date.fromisoformat(review['date']) - date.fromisoformat(last[review['mode']])).days
                if review['date'] >= a.isoformat():
                    for n in samples:
                        if gap >= n: samples[n].append(int(review['result']=='pass'))
                last[review['mode']] = review['date']
        retention.append(','.join(f'{n}d={fmt(mean(v)*100 if v else None)}% (n={len(v)})' for n,v in samples.items()))
    lines += ['## Vocabulary', f'Từ mới: {len(words[0])}/{len(words[1])}; dùng được cuối tháng: {pair(usable,0)}.', 'Nhớ sau khoảng ôn ≥7/30 ngày: ' + ' / '.join(retention)]
    read = [rows('reading_log',a,b) for a,b in bounds]
    lines += ['## Reading', f'Bài: {len(read[0])}/{len(read[1])}; wpm {pair([mean([r["wpm"] for r in g]) for g in read])}; từ lạ % {pair([mean([r["unknown_ratio"]*100 for r in g]) for g in read])}.',
              'Đúng: ' + '; '.join(k + ' ' + pair([sum(r[k+'_ok'] for r in g)*100/sum(r[k+'_total'] for r in g) if sum(r[k+'_total'] for r in g) else None for g in read]) + '%' for k in KINDS)]
    listen = [rows('listening_log',a,b) for a,b in bounds]; speak = [rows('speaking_log',a,b) for a,b in bounds]
    at = min(today,end)
    report_cfg = deepcopy(cfg)
    historical_levels = {}
    for change in db.execute('SELECT * FROM level_history ORDER BY date,id'):
        historical_levels.setdefault(change['skill'], change['from_level'])
        if change['date'] <= at.isoformat():
            historical_levels[change['skill']] = change['to_level']
    report_cfg['levels'].update(historical_levels)
    lines += ['## Listening', 'Phút: ' + pair([sum(r['minutes'] for r in g) for g in listen],0) + '; hiểu ý chính: ' + '; '.join(s+' '+pair([mean([r['main_pct'] for r in g if r['subtitle']==s]) for g in listen])+'%' for s in ('none','en','vi')),
              'Chi tiết/từng chữ: ' + '; '.join(k+' '+pair([mean([r[k] for r in g]) for g in listen])+'%' for k in ('detail_pct','verbatim_pct')),
              '## Speaking', 'Phút: ' + pair([sum(r['minutes'] for r in g) for g in speak],0) + '; ' + '; '.join(d+' '+pair([mean([r[d] for r in g]) for g in speak]) for d in ('fluency','pronunciation','vocabulary')),
              'Xu hướng: đối chiếu phút và điểm tháng này/trước, Listening chỉ so trong cùng loại phụ đề.',
              '## Tổng quan', f'Mức tại {at}: ' + ', '.join(s+' '+report_cfg['levels'][s] for s in SKILLS),
              'Kỹ năng chưa có lịch sử đổi mức dùng mức cấu hình hiện tại.']
    modules = available_modules(report_cfg, db, at)
    eligible = [s for s,m in modules.items() if report_cfg['levels'][s] != 'C1' and all(c[1] for c in m.eligibility())]
    lines.append('Đủ điều kiện kiểm tra tại ' + at.isoformat() + ': ' + (', '.join(eligible) or 'chưa kỹ năng nào') + '.')
    text = '\n'.join(lines) + '\n'
    suffix = '-' + level if level else ''
    atomic_write(Path(cfg['root'])/'progress'/f'report-{month}{suffix}.md',text)
    return text
