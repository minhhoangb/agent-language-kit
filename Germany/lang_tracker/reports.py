"""Kế hoạch tuần và báo cáo tháng ngắn, mỗi kỹ năng có chỉ số riêng."""
import calendar
from datetime import date,timedelta
from .modules import classes,refresh
from .modules.grammar import lifecycle
from .modules.reading import KINDS
from .modules.speaking import DIMS
from .utils import inside,atomic_write,week_start,mean,number,short


def status(con,cfg,today):
    registry=classes()
    writing=registry['writing'](con,cfg,today).metrics()
    vocab=registry['vocabulary'](con,cfg,today).plan_items()
    counts=dict(con.execute('SELECT status,count(*) FROM error_items GROUP BY status').fetchall())
    return ('Mức: '+', '.join(s.title()+' '+cfg['levels'][s] for s in cfg['levels'])
            +f'\nChuỗi ngày viết: {writing["streak"]}; trạng thái lỗi: {counts or "chưa có"}.'
            +f'\nTừ đến hạn nhận ra/dùng: {len(vocab["due"]["recognize"])}/{len(vocab["due"]["use"])}.')


def recent_readiness(module):
    """Chỉ để chia thời gian; không dùng để chấm hay quyết định lên cấp."""
    skill=module.skill
    if skill=='writing':
        avg=mean(list(module.metrics()['averages'].values()))
        return avg/4 if avg is not None else 0
    if skill=='grammar':
        rows=[r for r in module.rows('exercises') if r['module']=='grammar'][:5]
        return sum(r['correct'] for r in rows)/sum(r['total'] for r in rows) if rows else 0
    if skill=='vocabulary':
        p=module.plan_items()
        target=module.config['vocabulary']['promote_targets'].get(module.level)
        return min(1,p['usable']/target) if target else 1
    if skill=='reading':
        return mean(list(module.metrics()['accuracy'].values())) or 0
    if skill=='listening':
        value=module.metrics()['subtitles']['none']
        return value/100 if value is not None else 0
    if skill=='speaking':
        value=mean(list(module.metrics()['averages'].values()))
        return value/4 if value is not None else 0


def plan(con,cfg,today):
    with con:
        refresh(con,cfg,today)
    start=week_start(today)
    modules={s:cls(con,cfg,today) for s,cls in classes().items()}
    ranked=sorted(modules,key=lambda s:(cfg['level_scale'].index(cfg['levels'][s]),recent_readiness(modules[s])))
    pcfg=cfg['weekly_plan']
    total=pcfg['minutes_per_day']
    weights={s:pcfg['allocation_level_weight']*(len(cfg['level_scale'])-cfg['level_scale'].index(cfg['levels'][s]))
                +pcfg['allocation_score_weight']*(1-recent_readiness(modules[s]))+(len(ranked)-ranked.index(s))/len(ranked) for s in ranked}
    allocation={s:int(total*weights[s]/sum(weights.values())) for s in ranked}
    remainder=total-sum(allocation.values())
    for s in ranked[:remainder]:
        allocation[s]+=1
    # Writing tối thiểu vẫn có mỗi ngày dù kỹ năng khác đang thấp hơn.
    minimum=min(pcfg['writing_min_minutes'],total)
    while allocation['writing']<minimum:
        donor=max((s for s in ranked if s!='writing'),key=lambda s:allocation[s])
        if allocation[donor]<=0:
            break
        allocation[donor]-=1
        allocation['writing']+=1
    lines=[f'# Kế hoạch tuần {start.isocalendar().year}-W{start.isocalendar().week:02d} ({start:%d/%m}–{start+timedelta(days=6):%d/%m})',
           f'Thời gian mỗi ngày: {total} phút.', '## Thứ tự ưu tiên kỹ năng']
    lines += [f'{i}. {s.title()} ({cfg["levels"][s]}): {allocation[s]} phút/ngày.' for i,s in enumerate(ranked,1)]
    wp=modules['writing'].plan_items()
    lines += ['## Writing','Trọng tâm: '+(' > '.join(short(x['text'],5) for x in wp['priorities'][:3]) or 'bắt đầu bằng 3 câu')
              +'; giảm: '+(','.join(wp['reduce']) or 'chưa có')+'.', '## Grammar']
    gp=modules['grammar'].plan_items()
    with con:
        for item in gp['grammar']:
            card=inside(cfg['root'],'Grammar',cfg['levels']['grammar'],'cards',item['code']+'.md')
            link=str(card.relative_to(cfg['root'])) if card.exists() else 'chưa có thẻ, nhờ AI soạn'
            lines.append(f'- {item["code"]}: {item["fails_30d"]} lần/30ngày, {item["status"]}; thẻ: {link}.')
        for item in gp['grammar']+gp['vocabulary']:
            if item['base_status']!='FIXED':
                con.execute('UPDATE error_items SET status="PRACTICING",practicing_week=? WHERE id=?',(start.isoformat(),item['id']))
    if not gp['grammar']:
        lines.append('- Chưa có lỗi; A1–A2 ưu tiên V2, cách, giống/mạo từ khi AI soạn bài.')
    vp=modules['vocabulary'].plan_items()
    words={w['word']:w for mode in vp['due'].values() for w in mode}
    lines += ['## Vocabulary', 'Ôn: '+(', '.join(short(w['display_word'],3) for w in list(words.values())[:10]) or 'chưa đến hạn')
              +f'; tối đa {cfg["vocabulary"]["weekly_new_words_max"]} từ mới/tuần.',
              'Lỗi cụm từ: '+('; '.join(short(x['key'],4) for x in gp['vocabulary']) or 'chưa có'),
              '## Reading',f'{cfg["reading"]["weekly_texts"]} chat/tuần; nhắm vào {modules["reading"].plan_items()["focus"]}. Phút Reading hằng ngày là tự đọc, không tính thêm chat.',
              '## Listening / Speaking', f'Mục tiêu tối thiểu: {min(allocation["listening"],pcfg["listening_min_minutes"])} phút nghe, {min(allocation["speaking"],pcfg["speaking_min_minutes"])} phút nói/ngày; tự ghi nhật ký.',
              '## Lịch gợi ý',
              f'Mỗi ngày giữ {pcfg["min_daily_writing_sentences"]} câu Writing; phút cho từng kỹ năng theo bảng ưu tiên.',
              'T2: lỗi cũ; T3: đọc + ghi từ; T4: ôn đến hạn; T5: viết lại; T6: đọc + ghi từ; T7: nói lại chủ đề; CN: nhìn lại tuần.',
              '## Việc tuần này', '- [ ] Dán bản kế hoạch *-ai.md và state cho AI để nhận một bài luyện phù hợp.',
              '- [ ] Dán kết quả vào inbox, chạy ingest; cuối tuần xem check-level.']
    text='\n'.join(lines)+'\n'
    if len(text.split())>cfg['system']['report_max_words']:
        raise ValueError('Kế hoạch dài quá; giảm số mục ưu tiên trong config.')
    atomic_write(inside(cfg['root'],'progress',f'plan-{start.isocalendar().year}-W{start.isocalendar().week:02d}.md'),text)
    ai_lines=[f'# Weekly plan {start.isocalendar().year}-W{start.isocalendar().week:02d}',
              f'Budget: {total} min/day. Daily Writing minimum: {pcfg["min_daily_writing_sentences"]} sentences.',
              'Priority/time: '+', '.join(f'{s}({cfg["levels"][s]}) {allocation[s]}min' for s in ranked),
              'Writing focus: '+(' > '.join(x['dimension'] if x['kind']=='dimension' else short(x['text'],5) for x in wp['priorities'][:3]) or 'baseline writing')
              +'; reduce: '+(','.join(wp['reduce']) or 'none'),
              'Grammar: '+('; '.join(f'{x["code"]} {x["fails_30d"]} fails/30d {x["status"]}' for x in gp['grammar']) or 'no recorded errors; A1–A2: V2/case/gender'),
              'Vocabulary due: '+(', '.join(short(w['display_word'],3) for w in list(words.values())[:10]) or 'none')
              +f'; max {cfg["vocabulary"]["weekly_new_words_max"]} new/week.',
              'Lexical errors: '+('; '.join(short(x['key'],4) for x in gp['vocabulary']) or 'none'),
              f'Reading: {cfg["reading"]["weekly_texts"]} chats/week; focus {modules["reading"].plan_items()["focus"]}. Daily Reading minutes are independent reading, not extra chats.',
              f'Listening/Speaking minimum: {min(allocation["listening"],pcfg["listening_min_minutes"])} / {min(allocation["speaking"],pcfg["speaking_min_minutes"])} min/day; self-report only.',
              'Mon old errors; Tue reading+words; Wed due review; Thu rewrite; Fri reading+words; Sat repeat speaking topic; Sun review.',
              'Respond in Vietnamese with level-appropriate German examples (de-DE). Use the relevant prompt/state; choose one exercise. No invented records.']
    ai_text='\n'.join(ai_lines)+'\n'
    atomic_write(inside(cfg['root'],'progress',f'plan-{start.isocalendar().year}-W{start.isocalendar().week:02d}-ai.md'),ai_text)
    return text


def month_bounds(month):
    try:
        start=date.fromisoformat(month+'-01')
    except ValueError as exc:
        raise ValueError('Tháng phải có dạng YYYY-MM, ví dụ 2026-11.') from exc
    return start,date(start.year,start.month,calendar.monthrange(start.year,start.month)[1])


def month_metrics(con,cfg,start,end):
    def rows(table):
        return [dict(r) for r in con.execute(f'SELECT * FROM {table} WHERE date BETWEEN ? AND ? ORDER BY date,id',(start.isoformat(),end.isoformat()))]
    writing=rows('writing_sessions')
    errors=rows('errors')
    words=sum(s['words'] for s in writing)
    errors_count=sum(e['result']=='fail' and e['source']=='writing' for e in errors)
    issues=rows('issue_events')
    w=dict(scores={d:mean([r['score_'+d] for r in writing]) for d in cfg['writing']['dimensions']},words=words,
           error_rate=errors_count/words*100 if words else None,
           sentence_length=words/sum(r['sentences'] for r in writing) if writing else None,
           resolved=len({(r['dimension'],r['normalized_text']) for r in issues if r['status']=='resolved'}),
           new=con.execute('SELECT count(*) FROM writing_issues WHERE first_seen BETWEEN ? AND ?',(start.isoformat(),end.isoformat())).fetchone()[0])
    all_errors=[dict(r) for r in con.execute('SELECT * FROM errors WHERE date<=? ORDER BY date,id',(end.isoformat(),))]
    groups={}
    for e in all_errors:
        groups.setdefault((e['area'],e['key']),[]).append(e)
    fixed,reopened=set(),set()
    for key,history in groups.items():
        before=lifecycle(history,start-timedelta(days=1),cfg)['status']
        day=start
        while day<=end:
            current=lifecycle(history,day,cfg)['status']
            if current=='FIXED' and before!='FIXED':
                fixed.add(key)
            if current=='REOPENED' and before!='REOPENED':
                reopened.add(key)
            before=current
            day+=timedelta(days=1)
    fails={}
    for e in errors:
        if e['result']=='fail':
            key=(e['area'],e['key'])
            fails[key]=fails.get(key,0)+1
    g=dict(fixed=len(fixed),reopened=len(reopened),new=sum(start.isoformat()<=v[0]['date']<=end.isoformat() for v in groups.values()),fails=fails)
    bank=[dict(r) for r in con.execute('SELECT * FROM vocab_bank WHERE added_date<=?',(end.isoformat(),))]
    from .modules.vocabulary import Vocabulary
    vm=Vocabulary(con,cfg,end)
    usable=sum(vm.snapshot(r,end)['box_use']>=cfg['vocabulary']['usable_box'] for r in bank)
    reviews=[dict(r) for r in con.execute('SELECT * FROM vocab_reviews WHERE date<=? ORDER BY date,id',(end.isoformat(),))]
    previous={(r['id'],mode):date.fromisoformat(r['added_date']) for r in bank for mode in ('recognize','use')}
    retention={7:[],30:[]}
    for review in reviews:
        key=(review['word_id'],review['mode'])
        day=date.fromisoformat(review['date'])
        gap=(day-previous.get(key,day)).days
        if start<=day<=end and not review['line_hash'].endswith(':writing-reset'):
            for interval in retention:
                if gap>=interval:
                    retention[interval].append(review['result']=='pass')
        previous[key]=day
    v=dict(new=sum(start.isoformat()<=r['added_date']<=end.isoformat() for r in bank),usable=usable,
           retention={k:mean(vals) for k,vals in retention.items()})
    reading=rows('reading_log')
    r=dict(count=len(reading),accuracy={},wpm=mean([r['wpm'] for r in reading]),unknown=mean([r['unknown_ratio'] for r in reading]))
    for kind in KINDS:
        total=sum(x[kind+'_total'] for x in reading)
        r['accuracy'][kind]=sum(x[kind+'_ok'] for x in reading)/total if total else None
    listening=rows('listening_log')
    l=dict(minutes=sum(r['minutes'] for r in listening),main={sub:mean([r['main_pct'] for r in listening if r['subtitle']==sub]) for sub in ('none','en','vi')})
    speaking=rows('speaking_log')
    s=dict(minutes=sum(r['minutes'] for r in speaking),scores={dim:mean([r[dim] for r in speaking]) for dim in DIMS})
    return dict(writing=w,grammar=g,vocabulary=v,reading=r,listening=l,speaking=s)


def report(con,cfg,today,month):
    start,end=month_bounds(month)
    previous_end=start-timedelta(days=1)
    previous_start=previous_end.replace(day=1)
    now=month_metrics(con,cfg,start,min(end,today))
    before=month_metrics(con,cfg,previous_start,previous_end)
    pair=lambda a,b:number(a)+'/'+number(b)
    lines=[f'# Báo cáo {month} · so với {previous_start:%Y-%m}', 'Các cặp số: tháng này / tháng trước.', '## Writing']
    a,b=now['writing'],before['writing']
    lines += [', '.join(d+':'+pair(a['scores'][d],b['scores'][d]) for d in cfg['writing']['dimensions']),
              f'Lỗi/100từ {pair(a["error_rate"],b["error_rate"])}; số từ {a["words"]}/{b["words"]}; câu TB {pair(a["sentence_length"],b["sentence_length"])}; vấn đề mới {a["new"]}/{b["new"]}, giải quyết {a["resolved"]}/{b["resolved"]}.', '## Grammar']
    a,b=now['grammar'],before['grammar']
    lines.append(f'FIXED {a["fixed"]}/{b["fixed"]}; mới {a["new"]}/{b["new"]}; REOPENED {a["reopened"]}/{b["reopened"]}.')
    top=sorted(a['fails'],key=lambda k:-a['fails'][k])[:5]
    lines.append('Top lỗi: '+('; '.join(short(k[1],3)+f' {a["fails"][k]}/{b["fails"].get(k,0)}' for k in top) or 'chưa có')+'.')
    clean=[k for k in b['fails'] if k not in a['fails']]
    lines.append('Tháng trước sai, nay chưa lặp: '+(', '.join(short(k[1],3) for k in clean[:5]) or 'chưa có')+'.')
    a,b=now['vocabulary'],before['vocabulary']
    lines += ['## Vocabulary',f'Từ mới {a["new"]}/{b["new"]}; dùng được {a["usable"]}/{b["usable"]}; nhớ sau ≥7ngày {pair(a["retention"][7],b["retention"][7])}; ≥30ngày {pair(a["retention"][30],b["retention"][30])} (tỉ lệ 0–1, chưa có nếu chưa đủ lượt).', '## Reading']
    a,b=now['reading'],before['reading']
    lines.append(f'{a["count"]}/{b["count"]} bài; '+', '.join(k+':'+pair(a['accuracy'][k],b['accuracy'][k]) for k in KINDS)+f'; wpm {pair(a["wpm"],b["wpm"])}; từ lạ {pair(a["unknown"],b["unknown"])} (tỉ lệ 0–1).')
    a,b=now['listening'],before['listening']
    lines += ['## Listening',f'Phút {a["minutes"]:g}/{b["minutes"]:g}; ý chính theo phụ đề '+', '.join(k+':'+pair(a['main'][k],b['main'][k])+'%' for k in ('none','en','vi'))+'.']
    a,b=now['speaking'],before['speaking']
    lines += ['## Speaking',f'Phút {a["minutes"]:g}/{b["minutes"]:g}; '+', '.join(k+':'+pair(a['scores'][k],b['scores'][k]) for k in DIMS)+'.', '## Tổng quan']
    # Mức tại thời điểm kết thúc tháng: suy ngược từ lịch sử đổi mức.
    historical=dict(cfg['levels'])
    for row in con.execute('SELECT * FROM level_history WHERE date>? ORDER BY date DESC,id DESC',(min(end,today).isoformat(),)):
        historical[row['skill']]=row['from_level']
    lines.append('Mức: '+', '.join(s+' '+l for s,l in historical.items())+'.')
    historical_cfg=dict(cfg,levels=historical)
    ready=[s for s,cls in classes().items() if all(ok for _,ok,_ in cls(con,historical_cfg,min(end,today)).eligibility())]
    lines.append('Đủ điều kiện kiểm tra: '+(', '.join(ready) or 'chưa đủ dữ liệu/điều kiện')+'. Lên cấp vẫn cần xác nhận đã qua bài kiểm tra.')
    text='\n'.join(lines)+'\n'
    if len(text.split())>cfg['system']['report_max_words']:
        raise ValueError('Báo cáo vượt giới hạn; giảm độ dài ghi chú/tên mục.')
    atomic_write(inside(cfg['root'],'progress',f'report-{month}.md'),text)
    return text
