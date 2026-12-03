"""Trợ lý Writing: nhìn lại, xếp trọng tâm, giảm phần đã ổn."""
from datetime import timedelta
from .base import Module, condition
from .grammar import Grammar, lifecycle
from ..db import insert, rows
from ..utils import DIMENSIONS, normalize, mean, fmt, fmt_ai, short, week_start

class Writing(Module):
    skill = 'writing'

    def ingest(self, records):
        for record in records:
            data, common = record['data'], record['common']
            if record['tag'] == 'WRITE':
                values = {k:v for k,v in data.items() if k!='scores'}
                values.update({'score_'+dimension:score for dimension,score in data['scores'].items()})
                insert(self.db,'writing_sessions',{**common,**values})
            else:
                if 'issue_code' in data:
                    issue = self.db.execute('SELECT id FROM writing_issues WHERE issue_code=?', (data['issue_code'],)).fetchone()
                    if issue is None:
                        raise ValueError(f'Mã ISSUE {data["issue_code"]} không tồn tại; xem state Writing.')
                    item_id = issue['id']
                else:
                    key=normalize(data['text'])
                    self.db.execute('''INSERT INTO writing_issues(dimension,text,text_key,status,first_seen,last_seen,times_seen)
                        VALUES(?,?,?,?,?,?,1) ON CONFLICT(dimension,text_key) DO UPDATE SET text=excluded.text''',
                        (data['dimension'],data['text'],key,data['status'],common['date'],common['date']))
                    item_id=self.db.execute('SELECT id FROM writing_issues WHERE dimension=? AND text_key=?',(data['dimension'],key)).fetchone()[0]
                insert(self.db,'writing_issue_events',{**common,'issue_id':item_id,'status':data['status']})

    def refresh(self):
        self.db.execute('''UPDATE writing_sessions SET errors_count=(SELECT COUNT(*) FROM errors
            WHERE errors.date=writing_sessions.date AND source='writing' AND result='fail')''')
        for issue in self.db.execute('SELECT id FROM writing_issues').fetchall():
            events=[dict(r) for r in self.db.execute('SELECT * FROM writing_issue_events WHERE issue_id=? ORDER BY date,id',(issue['id'],))]
            if events:
                self.db.execute('UPDATE writing_issues SET first_seen=?,last_seen=?,times_seen=?,status=? WHERE id=?',
                    (events[0]['date'],events[-1]['date'],sum(e['status']=='open' for e in events),events[-1]['status'],issue['id']))

    def sessions(self):
        return rows(self.db,'writing_sessions',self.today,self.level)

    def averages(self, sessions=None):
        sessions=self.sessions()[-self.cfg['limits']['recent_window']:] if sessions is None else sessions
        return {dim:mean([s['score_'+dim] for s in sessions]) for dim in DIMENSIONS}

    def metrics(self):
        sessions=self.sessions()
        days={s['date'] for s in rows(self.db,'writing_sessions',self.today) if s['words']>0}
        cursor=self.today if str(self.today) in days else self.today-timedelta(days=1)
        streak=0
        while str(cursor) in days:
            streak+=1
            cursor-=timedelta(days=1)
        week=week_start(self.today)
        def rate(start,end):
            words=sum(s['words'] for s in sessions if str(start)<=s['date']<=str(end))
            errors=self.db.execute("""SELECT COUNT(*) FROM errors WHERE source='writing' AND result='fail'
                AND date BETWEEN ? AND ? AND EXISTS (SELECT 1 FROM writing_sessions s
                WHERE s.date=errors.date AND s.level=?)""",(str(start),str(end),self.level)).fetchone()[0]
            return errors/words*100 if words else None
        return {'streak':streak,'sessions_7d':sum(s['date']>str(self.today-timedelta(days=7)) for s in sessions),
                'sentence_length':sum(s['words'] for s in sessions)/sum(s['sentences'] for s in sessions) if sessions else None,
                'rate_this_week':rate(week,self.today),'rate_last_week':rate(week-timedelta(days=7),week-timedelta(days=1))}

    def plan_items(self):
        sessions=self.sessions()
        config=self.cfg['writing']
        recent=sessions[-self.cfg['limits']['recent_window']:]
        averages=self.averages(recent)
        good_window=config['good_streak_sessions']
        reduce=[dim for dim in DIMENSIONS if len(sessions)>=good_window and all(
            s['score_'+dim] is not None and s['score_'+dim]>=config['good_score'] for s in sessions[-good_window:])]
        last_focus={dim:max((s['date'] for s in sessions if s['focus']==dim),default='') for dim in DIMENSIONS}
        oldest=sorted(DIMENSIONS,key=lambda dim:(last_focus[dim],DIMENSIONS.index(dim)))
        issues=[]
        open_issues=[]
        n=config['recurring_issue_sessions']
        for item in self.db.execute('SELECT * FROM writing_issues ORDER BY first_seen,id'):
            item=dict(item)
            events=[dict(r) for r in self.db.execute('SELECT * FROM writing_issue_events WHERE issue_id=? AND date<=? ORDER BY date,id',(item['id'],str(self.today)))]
            if not events or events[-1]['status']!='open':
                continue
            open_issues.append(item)
            dates={e['date'] for e in events if e['status']=='open'}
            if len(sessions)>=n and all(s['date'] in dates for s in sessions[-n:]):
                issues.append(item)
        grammar=Grammar(self.db,self.cfg,self.today)
        old_errors=[]
        for group in grammar.rankings().values():
            for item in group:
                history=grammar.history(item['id'])
                status=lifecycle(history,self.today,self.cfg['grammar'])
                if status in {'ACTIVE','REOPENED'} and any(e['source']=='writing' and e['result']=='fail' for e in history):
                    old_errors.append(item)
        old_errors.sort(key=lambda e:-e['priority'])
        focus=[]
        for item in issues:
            if item['dimension'] not in reduce:
                focus.append({'kind':'issue','dimension':item['dimension'],'text':item['issue_code']+' '+short(item['text'])})
        for item in old_errors:
            # Sửa một lỗi cụ thể trước; giảm thời gian luyện cả chiều là việc riêng.
            focus.append({'kind':'error','text':item['key']})
        eligible=[dim for dim in DIMENSIONS if dim not in reduce]
        scored=sorted((dim for dim in eligible if averages[dim] is not None),key=lambda dim:(averages[dim],last_focus[dim]))
        for dim in scored:
            focus.append({'kind':'score','dimension':dim,'text':f'{dim} ({fmt(averages[dim])})'})
        for dim in oldest:
            if dim in eligible and not any(f.get('dimension')==dim for f in focus):
                focus.append({'kind':'unpracticed','dimension':dim,'text':dim})
        return {'focus':focus,'reduce':reduce,'oldest':oldest,'issues':issues,'open_issues':open_issues,'errors':old_errors,'averages':averages}

    def state(self):
        fmt=fmt_ai
        plan=self.plan_items()
        stats=self.metrics()
        body='## Suggested focus (ranked)\n'
        selected=plan['focus'][:self.cfg['limits']['state_items']]
        body+=' → '.join(short(f['text'],45) for f in selected) if selected else 'Stable dimensions; choose light maintenance.'
        body+='\n## Last 3 sessions\n'
        for s in self.sessions()[-self.cfg['limits']['state_recent']:]:
            scores=','.join(f'{d}={fmt(s["score_"+d],0)}' for d in DIMENSIONS if s['score_'+d] is not None)
            body+=f'{s["date"]}: {s["focus"]}/{s["verdict"]}; {scores}.\n'
        body+='Mean, last 5: '+', '.join(f'{d}={fmt(v)}' for d,v in plan['averages'].items())+'.\n'
        body+='Open issues: '+('; '.join(i['issue_code']+' '+i['dimension']+': '+short(i['text'],45) for i in plan['open_issues'][:5]) or 'none')+'.\n'
        body+='Old ACTIVE/REOPENED errors: '+('; '.join(short(i['key'],30) for i in plan['errors'][:5]) or 'none')+'.\n'
        body+='Reduce time: '+(', '.join(plan['reduce']) or 'none')+'.\n'
        body+='Least recently practiced: '+', '.join(plan['oldest'][:3])+'.\n'
        body+=f'Errors/100 words this/last week: {fmt(stats["rate_this_week"])}/{fmt(stats["rate_last_week"])}; words/sentence: {fmt(stats["sentence_length"])}; streak: {stats["streak"]} days; last 7d: {stats["sessions_7d"]} sessions.\n'
        body+='One task: ≤10 min sentence repair; 11–25 min paragraph rewrite; >25 min develop an outline. End: better/same/worse; continue or switch focus.\n'
        return self.document(body)

    def eligibility(self):
        config=self.cfg['writing']
        window=config['promote_window_sessions']
        recent=self.sessions()[-window:]
        checks=[condition('Số buổi',len(recent)>=window,f'{len(recent)}/{window}')]
        for dim,score in self.averages(recent).items():
            if score is not None:
                checks.append(condition(dim,score>=config['promote_min_score'],f'{fmt(score)} ≥ {config["promote_min_score"]}'))
        checks.append(condition('Có chấm điểm',any(v is not None for v in self.averages(recent).values()),'Các chiều chưa chấm không được tự tính điểm.'))
        error_rate=mean([s['errors_count']/s['words']*100 for s in recent])
        threshold=config['errors_per_100_words_max'].get(self.level)
        checks.append(condition('Lỗi/100 từ',threshold is not None and error_rate is not None and error_rate<=threshold,f'{fmt(error_rate)} ≤ {threshold if threshold is not None else "đã ở mức cao nhất"}'))
        return checks
