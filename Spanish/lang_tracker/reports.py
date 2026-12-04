"""Kế hoạch ngắn và báo cáo so sánh; mỗi kỹ năng dùng số liệu riêng."""
from collections import Counter
from datetime import date, timedelta
from .modules import MODULES
from .modules.grammar import Grammar, lifecycle
from .modules.writing import Writing
from .modules.vocabulary import Vocabulary
from .modules.reading import Reading, QUESTIONS
from .modules.speaking import AXES
from .db import rows
from .utils import SKILLS, DIMENSIONS, CODE_AREAS, mean, fmt, short, normalize, week_start, safe_path, atomic_write

def recent_strength(db,cfg,today):
    """Chỉ dùng để xếp lịch; không thay thế cách chấm riêng của từng kỹ năng."""
    grammar=[r for r in rows(db,'exercises',today,cfg['levels']['grammar']) if r['module']=='grammar'][-5:]
    writing=Writing(db,cfg,today).averages()
    vocab=Vocabulary(db,cfg,today).plan_items()
    target=cfg['vocabulary']['promote_targets'].get(cfg['levels']['vocabulary'])
    reading=Reading(db,cfg,today).statistics()['accuracy']
    listening=MODULES['listening'](db,cfg,today).statistics()['subtitle']['none']
    speaking=MODULES['speaking'](db,cfg,today).statistics()['averages']
    return {'grammar':mean([r['correct']/r['total'] for r in grammar]),
            'vocabulary':min(1,vocab['usable']/target) if target else None,
            'reading':mean(list(reading.values())),
            'writing':mean([v/4 for v in writing.values() if v is not None]),
            'listening':listening/100 if listening is not None else None,
            'speaking':mean([v/4 for v in speaking.values() if v is not None])}

def allocate_minutes(db,cfg,today):
    strength=recent_strength(db,cfg,today)
    order=sorted(SKILLS,key=lambda s:(cfg['level_scale'].index(cfg['levels'][s]),strength[s] if strength[s] is not None else 0,SKILLS.index(s)))
    budget=cfg['weekly_plan']['minutes_per_day']
    weights={skill:len(SKILLS)-index for index,skill in enumerate(order)}
    total=sum(weights.values())
    allocation={skill:int(budget*weight/total) for skill,weight in weights.items()}
    remainder=budget-sum(allocation.values())
    for skill in order[:remainder]:
        allocation[skill]+=1
    if allocation['writing']==0 and budget>0:
        donor=max(allocation,key=allocation.get)
        allocation[donor]-=1
        allocation['writing']=1
    return order,allocation,strength

def make_plan(db,cfg,today):
    grammar=Grammar(db,cfg,today)
    with db:
        grammar.refresh()
    order,minutes,strength=allocate_minutes(db,cfg,today)
    start=week_start(today+timedelta(days=1)) if today.weekday()==6 else week_start(today)
    end=start+timedelta(days=6)
    year,week,_=start.isocalendar()
    selected=grammar.plan_items()
    writing=Writing(db,cfg,today).plan_items()
    vocabulary=Vocabulary(db,cfg,today).plan_items()
    reading=Reading(db,cfg,today).plan_items()
    lines=[f'# Kế hoạch tuần {year}-W{week:02} ({start:%d/%m}–{end:%d/%m})',
        f'Thời gian mỗi ngày: {cfg["weekly_plan"]["minutes_per_day"]} phút.',
        '## Thứ tự ưu tiên kỹ năng']
    for index,skill in enumerate(order,1):
        lines.append(f'{index}. {skill.title()} ({cfg["levels"][skill]}): {minutes[skill]} phút/ngày; gần đây {fmt(strength[skill],2)}.')
    focus=' → '.join(short(f['text'],40) for f in writing['focus'][:3]) or 'duy trì nhẹ'
    lines+=['## Writing',f'Trọng tâm: {focus}. Giảm thời gian: {", ".join(writing["reduce"]) or "chưa có"}.',
            '## Grammar']
    for item in selected['grammar']:
        card=safe_path(cfg,'Grammar',cfg['levels']['grammar'],'cards',item['code']+'.md')
        hint=str(card.relative_to(cfg['_root'])) if card.exists() else 'chưa có thẻ, nhờ AI soạn'
        lines.append(f'- {item["code"]}: {item["fails_30d"]} sai/30 ngày, {item["status"]}; thẻ: {hint}.')
    if not selected['grammar']:
        lines.append('Chưa có lỗi cũ; nhờ AI chọn bài phù hợp mức.')
    if cfg['levels']['grammar'] in {'A1','A2'}:
        lines.append('A1–A2: ưu tiên giống/hòa hợp, ser/estar, chia hiện tại, bỏ yo/tú thừa, por/para và dấu ¿ ¡.')
    lines+=['## Vocabulary',
            'Từ cần ôn: '+(', '.join(short(w['word'],25) for w in vocabulary['due'][:8]) or 'chưa đến hạn')+'.',
            'Lỗi từ vựng top 5: '+(', '.join(short(i['key'],25) for i in selected['vocabulary']) or 'chưa có')+'.',
            '## Reading',f'{reading["texts"]} chat/tuần; nhắm câu hỏi {reading["question"]}. Tự đọc hằng ngày không tính vào số chat.',
            '## Listening / Speaking',f'Mục tiêu tuần: nghe {minutes["listening"]*7} phút; nói {minutes["speaking"]*7} phút. Tự ghi nhật ký.',
            '## Lịch gợi ý',f'Mỗi ngày tối thiểu {cfg["weekly_plan"]["min_daily_writing_sentences"]} câu Writing. Phút Reading hằng ngày là tự đọc, không phải thêm chat.']
    schedule=', '.join(f'{s.title()} {minutes[s]}' for s in order)
    for day in ('T2','T3','T4','T5','T6','T7','CN'):
        lines.append(f'{day}: {schedule} (phút).')
    lines+=['## Việc tuần này','- [ ] Dán bản kế hoạch *-ai.md và state cho AI để nhận một bài luyện.',
            '- [ ] Lưu kết quả vào inbox.txt rồi chạy ingest.',
            '- [ ] Cuối tuần xem lại; đủ điều kiện mới làm bài kiểm tra.']
    text='\n'.join(lines)+'\n'
    path=safe_path(cfg,'progress',f'plan-{year}-W{week:02}.md')
    atomic_write(path,text)
    ai_lines=[f'# Weekly plan {year}-W{week:02} ({start}–{end})',
        f'Variety: {cfg["variety"]}. Teach in Vietnamese with level-appropriate Spanish examples.',
        f'Daily budget: {cfg["weekly_plan"]["minutes_per_day"]} min; minimum Writing: {cfg["weekly_plan"]["min_daily_writing_sentences"]} sentences every day.',
        'Priority and daily minutes: '+', '.join(f'{s}({cfg["levels"][s]})={minutes[s]}' for s in order)+'.',
        'Writing focus: '+(' → '.join(short(f['text'],40) for f in writing['focus'][:3]) or 'light maintenance')+'.',
        'Reduce Writing time: '+(', '.join(writing['reduce']) or 'none')+'.',
        'Grammar priorities:']
    for item in selected['grammar']:
        card=safe_path(cfg,'Grammar',cfg['levels']['grammar'],'cards',item['code']+'.md')
        hint=card.relative_to(cfg['_root']).as_posix() if card.exists() else 'missing card; ask tutor to draft it'
        ai_lines.append(f'- {item["code"]}: {item["fails_30d"]} fails/30d, {item["status"]}; card: {hint}.')
    if not selected['grammar']:
        ai_lines.append('No unresolved grammar errors; choose a level-appropriate task.')
    if cfg['levels']['grammar'] in {'A1','A2'}:
        ai_lines.append('A1–A2: gender/number agreement, ser/estar, present conjugation, excess yo/tú, por/para, ¿ ¡.')
    ai_lines += ['Vocabulary due: '+(', '.join(short(w['word'],25) for w in vocabulary['due'][:8]) or 'none')+'.',
        'Lexical error priorities: '+(', '.join(short(i['key'],25) for i in selected['vocabulary']) or 'none')+'.',
        f'Reading: {reading["texts"]} chats/week; target {reading["question"]} questions. Daily independent reading does not count as chats.',
        f'Weekly self-report goals: listening={minutes["listening"]*7} min; speaking={minutes["speaking"]*7} min.',
        'Daily Reading minutes are independent reading, not extra chats; adjust task length to actual available time.',
        'Read the relevant state and tutoring prompt. Choose one task; record real results in inbox format.',
        'Explain better/same/worse in Vietnamese. Eligibility suggests a test, never automatic promotion.']
    atomic_write(path.with_name(path.stem+'-ai.md'),'\n'.join(ai_lines)+'\n')
    with db:
        for item in selected['grammar']+selected['vocabulary']:
            db.execute("UPDATE error_items SET status='PRACTICING',practicing_week=? WHERE id=?",(str(start),item['id']))
    return path,text

def month_bounds(month):
    try:
        first=date.fromisoformat(month+'-01')
        if first.strftime('%Y-%m')!=month:
            raise ValueError()
    except ValueError:
        raise ValueError('Tháng cần có dạng YYYY-MM, ví dụ 2026-11.')
    following=(first.replace(day=28)+timedelta(days=4)).replace(day=1)
    return first,following-timedelta(days=1)

def retention(db,word_list,start,end,gap,level=None):
    """Chỉ đo lượt ôn sau khoảng cách thật ≥ N ngày, không dùng lượt ôn dồn."""
    outcomes=[]
    for word in word_list:
        last={'recognize':word['added_date'],'use':word['added_date']}
        for review in db.execute('SELECT * FROM vocab_reviews WHERE word_id=? AND date<=? ORDER BY date,id',(word['id'],str(end))):
            mode=review['mode']
            elapsed=(date.fromisoformat(review['date'])-date.fromisoformat(last[mode])).days
            if str(start)<=review['date'] and elapsed>=gap and (level is None or review['level']==level):
                outcomes.append(review['result']=='pass')
            last[mode]=review['date']
    return mean(outcomes)

def month_metrics(db,cfg,start,end,level=None):
    def logs(table):
        return [r for r in rows(db,table,end,level) if r['date']>=str(start)]
    writing=logs('writing_sessions')
    errors=[r for r in logs('errors') if r['result']=='fail']
    words=sum(r['words'] for r in writing)
    sentences=sum(r['sentences'] for r in writing)
    issues_new=sum(str(start)<=r['first_seen']<=str(end) and (level is None or db.execute(
        'SELECT 1 FROM writing_issue_events WHERE issue_id=? AND date=? AND level=?',
        (r['id'],r['first_seen'],level)).fetchone() is not None) for r in db.execute('SELECT * FROM writing_issues'))
    resolved={r['issue_id'] for r in logs('writing_issue_events') if r['status']=='resolved'}
    grammar=Grammar(db,cfg,end)
    fixed,reopened,new=0,0,0
    for item in grammar.items():
        new+=str(start)<=item['first_seen']<=str(end) and (level is None or item['level_first_seen']==level)
        history=grammar.history(item['id'])
        prior=lifecycle(history,start-timedelta(days=1),cfg['grammar'])
        for delta in range((end-start).days+1):
            day=start+timedelta(days=delta)
            status=lifecycle(history,day,cfg['grammar'])
            relevant=[e for e in history if e['date']<=str(day)]
            matches=level is None or bool(relevant and relevant[-1]['level']==level)
            fixed+=matches and status=='FIXED' and prior!='FIXED'
            reopened+=matches and status=='REOPENED' and prior!='REOPENED'
            prior=status
    vocabulary=Vocabulary(db,cfg,end)
    bank=[w for w in vocabulary.words() if level is None or w['level']==level]
    reading=logs('reading_log')
    listen=logs('listening_log')
    speak=logs('speaking_log')
    return {
        'writing':{'words':words,'length':words/sentences if sentences else None,
            'rate':sum(r['source']=='writing' and r['result']=='fail' and r['date'] in {s['date'] for s in writing}
                       for r in rows(db,'errors',end) if r['date']>=str(start))/words*100 if words else None,
            'scores':{dim:mean([r['score_'+dim] for r in writing]) for dim in DIMENSIONS},'new':issues_new,'resolved':len(resolved)},
        'grammar':{'fixed':fixed,'reopened':reopened,'new':new,'counts':Counter(r['code'] if r['area'] in CODE_AREAS else normalize(r['wrong']) for r in errors)},
        'vocabulary':{'new':sum(str(start)<=w['added_date']<=str(end) for w in bank),
            'usable':sum(vocabulary.snapshot(w,end)['box_use']>=3 for w in bank),
            'r7':retention(db,bank,start,end,7,level),'r30':retention(db,bank,start,end,30,level)},
        'reading':{'count':len(reading),**Reading(db,cfg,end).statistics(reading)},
        'listening':{'minutes':sum(r['minutes'] for r in listen),
            'subtitles':{sub:mean([r['main_pct'] for r in listen if r['subtitle']==sub]) for sub in ('none','en','vi')}},
        'speaking':{'minutes':sum(r['minutes'] for r in speak),'scores':{dim:mean([r[dim] for r in speak]) for dim in AXES}},
    }

def make_report(db,cfg,month,today,level=None):
    if level is not None and level not in cfg['level_scale']:
        raise ValueError('Mức lọc báo cáo không hợp lệ.')
    start,end=month_bounds(month)
    end=min(end,today)
    if end<start:
        raise ValueError('Chưa thể báo cáo tháng tương lai.')
    prev_end=start-timedelta(days=1)
    prev_start=prev_end.replace(day=1)
    current=month_metrics(db,cfg,start,end,level)
    previous=month_metrics(db,cfg,prev_start,prev_end,level)
    def pair(group,key,digits=1):
        return f'{fmt(current[group][key],digits)}/{fmt(previous[group][key],digits)}'
    scope='Mọi mức' if level is None else 'Lọc mức '+level
    lines=[f'# Báo cáo {month} (đến {end})',f'Số liệu: tháng này / {prev_start:%Y-%m}. {scope} trong từng kỹ năng.',
           '## Writing',
           'Điểm '+', '.join(f'{dim} {fmt(current["writing"]["scores"][dim])}/{fmt(previous["writing"]["scores"][dim])}' for dim in DIMENSIONS)+'.',
           f'Từ {pair("writing","words",0)}; từ/câu {pair("writing","length")}; lỗi/100 từ {pair("writing","rate")}.',
           f'Vấn đề mới {pair("writing","new",0)}; giải quyết {pair("writing","resolved",0)}.',
           '## Grammar',f'FIXED {pair("grammar","fixed",0)}; mở mới {pair("grammar","new",0)}; REOPENED {pair("grammar","reopened",0)}.']
    counts,old_counts=current['grammar']['counts'],previous['grammar']['counts']
    lines.append('Top lỗi lặp: '+('; '.join(f'{short(k,24)} {n}/{old_counts[k]}' for k,n in counts.most_common(5)) or 'chưa có')+'.')
    lines.append('Tháng trước nay không lặp: '+(', '.join(short(k,24) for k in list(old_counts.keys()-counts.keys())[:5]) or 'chưa có')+'.')
    lines+=['## Vocabulary',f'Từ mới {pair("vocabulary","new",0)}; dùng được {pair("vocabulary","usable",0)}; nhớ 7 ngày {pair("vocabulary","r7",2)}, 30 ngày {pair("vocabulary","r30",2)}.',
        '(Nhớ: tỉ lệ pass ở lượt ôn cách lần trước ≥7/30 ngày; thiếu mẫu = chưa có.)',
        '## Reading',f'Số bài {pair("reading","count",0)}; wpm {pair("reading","wpm")}; từ lạ {pair("reading","unknown_ratio",3)}.',
        'Đúng theo loại: '+', '.join(f'{q} {fmt(current["reading"]["accuracy"][q],2)}/{fmt(previous["reading"]["accuracy"][q],2)}' for q in QUESTIONS)+'.',
        '## Listening / Speaking',f'Nghe {pair("listening","minutes")} phút; ý chính % '+', '.join(sub+' '+fmt(current['listening']['subtitles'][sub])+'/'+fmt(previous['listening']['subtitles'][sub]) for sub in ('none','en','vi'))+'.',
        f'Nói {pair("speaking","minutes")} phút; '+', '.join(dim+' '+fmt(current['speaking']['scores'][dim])+'/'+fmt(previous['speaking']['scores'][dim]) for dim in AXES)+'.',
        'Xu hướng ý chính theo phụ đề: '+', '.join(sub+' '+change(current['listening']['subtitles'][sub],previous['listening']['subtitles'][sub]) for sub in ('none','en','vi'))+'.',
        'Xu hướng nói: '+', '.join(dim+' '+change(current['speaking']['scores'][dim],previous['speaking']['scores'][dim]) for dim in AXES)+'.',
        '## Tổng quan',f'Mức cấu hình hiện tại ({today}): '+', '.join(s.title()+' '+cfg['levels'][s] for s in SKILLS)+'.']
    eligible=[s.title() for s,module in MODULES.items() if cfg['levels'][s]!='C1' and all(c['passed'] for c in module(db,cfg,end).eligibility())]
    lines.append(f'Đủ điều kiện làm bài kiểm tra (theo mức cấu hình hiện tại, dữ liệu đến {end}): '+(', '.join(eligible) or 'chưa có')+'. Lên cấp luôn cần xác nhận đã qua kiểm tra.')
    text='\n'.join(lines)+'\n'
    path=safe_path(cfg,'progress',f'report-{month}'+('-'+level if level else '')+'.md')
    atomic_write(path,text)
    return path,text

def change(current,previous):
    if current is None or previous is None:
        return 'thiếu mẫu'
    return f'{current-previous:+.1f}'

def status(db,cfg,today):
    grammar=Grammar(db,cfg,today)
    with db:
        grammar.refresh()
    counts=Counter(i['status'] for i in grammar.items())
    vocabulary=Vocabulary(db,cfg,today).plan_items()
    return ('Mức: '+', '.join(s.title()+'='+cfg['levels'][s] for s in SKILLS)+'\n'
            +f'Chuỗi ngày viết: {Writing(db,cfg,today).metrics()["streak"]}\n'
            +'Mục lỗi: '+(', '.join(k+'='+str(v) for k,v in sorted(counts.items())) or 'chưa có')+'\n'
            +f'Từ đến hạn: nhận ra {vocabulary["recognize_due"]}; tự dùng {vocabulary["use_due"]}.\n')
