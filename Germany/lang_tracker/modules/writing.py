"""Trợ lý Writing: chọn trọng tâm từ vấn đề và điểm riêng từng chiều."""
from datetime import date, timedelta
from .base import Module
from .grammar import Grammar
from ..db import insert
from ..utils import mean, number, short, week_start

LABELS = dict(grammar='ngữ pháp',vocabulary='vốn từ',naturalness='tự nhiên',clarity='rõ ý',logic='logic',cohesion='liên kết')


class Writing(Module):
    skill = 'writing'

    def ingest(self, rows):
        for row in rows:
            if 'issue_code' in row:
                issue = self.con.execute('SELECT dimension,text,normalized_text FROM writing_issues WHERE issue_code=?', (row['issue_code'],)).fetchone()
                if issue is None:
                    raise ValueError(f'Mã ISSUE {row["issue_code"]} không tồn tại; xem state Writing.')
                row = {**{k:v for k,v in row.items() if k != 'issue_code'}, **dict(issue)}
            insert(self.con,'issue_events' if 'dimension' in row else 'writing_sessions',row)

    def refresh(self):
        self.con.execute('UPDATE writing_sessions SET errors_count=(SELECT COUNT(*) FROM errors WHERE errors.date=writing_sessions.date AND errors.result="fail" AND errors.source="writing")')
        groups = {}
        for event in self.rows('issue_events',False)[::-1]:
            groups.setdefault((event['dimension'],event['normalized_text']),[]).append(event)
        for (dim,key),events in groups.items():
            first,last = events[0],events[-1]
            values = dict(date=first['date'],level=first['level'],dimension=dim,normalized_text=key,text=last['text'],
                          status=last['status'],first_seen=first['date'],last_seen=last['date'],times_seen=len(events))
            old = self.con.execute('SELECT id FROM writing_issues WHERE dimension=? AND normalized_text=?',(dim,key)).fetchone()
            if old:
                self.con.execute('UPDATE writing_issues SET '+','.join(k+'=?' for k in values)+' WHERE id=?',tuple(values.values())+(old['id'],))
            else:
                insert(self.con,'writing_issues',values)

    def metrics(self):
        sessions = self.rows('writing_sessions')
        cfg = self.config
        recent = sessions[:cfg['analysis']['recent_sessions']]
        averages = {d:mean([s['score_'+d] for s in recent]) for d in cfg['writing']['dimensions']}
        days = {date.fromisoformat(s['date']) for s in self.rows('writing_sessions',False)}
        cursor = self.today if self.today in days else self.today-timedelta(days=1)
        streak = 0
        while cursor in days:
            streak += 1
            cursor -= timedelta(days=1)
        monday = week_start(self.today)
        def rate(start,end):
            selected = [s for s in sessions if start.isoformat() <= s['date'] < end.isoformat()]
            words = sum(s['words'] for s in selected)
            # ERR cùng ngày được yêu cầu gắn vào mỗi WRITE; tổng tuần đếm ERR một lần.
            dates = {s['date'] for s in selected}
            errors = sum(e['result']=='fail' and e['source']=='writing' and e['date'] in dates for e in self.rows('errors',False))
            return errors/words*100 if words else None
        return dict(averages=averages,streak=streak,
                    sessions_7d=sum(0 <= (self.today-date.fromisoformat(s['date'])).days < cfg['analysis']['week_days'] for s in sessions),
                    average_sentence_length=sum(s['words'] for s in recent)/sum(s['sentences'] for s in recent) if recent else None,
                    errors_this_week=rate(monday,self.today+timedelta(days=1)),errors_last_week=rate(monday-timedelta(days=7),monday))

    def plan_items(self):
        cfg = self.config['writing']
        sessions = self.rows('writing_sessions')
        dims = cfg['dimensions']
        averages = self.metrics()['averages']
        reduce = []
        for dim in dims:
            recent = sessions[:cfg['good_streak_sessions']]
            if len(recent) == cfg['good_streak_sessions'] and all(s['score_'+dim] is not None and s['score_'+dim] >= cfg['good_score'] for s in recent):
                reduce.append(dim)
        issues = [dict(x) for x in self.con.execute('SELECT * FROM writing_issues WHERE status="open" AND first_seen<=? ORDER BY last_seen DESC,id DESC', (self.today.isoformat(),))]
        dates = [s['date'] for s in sessions[:cfg['recurring_issue_sessions']]]
        recurring = []
        for issue in issues:
            seen = {x['date'] for x in self.rows('issue_events',False) if x['dimension']==issue['dimension'] and x['normalized_text']==issue['normalized_text'] and x['status']=='open'}
            if len(dates)==cfg['recurring_issue_sessions'] and all(day in seen for day in dates):
                recurring.append(issue)
        old = []
        grammar = Grammar(self.con,self.config,self.today)
        for group in grammar.rankings().values():
            for item in group:
                if item['base_status'] in ('ACTIVE','REOPENED') and self.con.execute('SELECT 1 FROM errors WHERE area=? AND key=? AND source="writing" AND result="fail" LIMIT 1',(item['area'],item['key'])).fetchone():
                    old.append(item)
        old.sort(key=lambda x:-x['priority'])
        last_focus = {d:next((s['date'] for s in sessions if s['focus']==d),'0000') for d in dims}
        stale = sorted(dims,key=lambda d:(last_focus[d],dims.index(d)))
        priorities = [dict(kind='issue',dimension=x['dimension'],text=x['issue_code']+' '+x['text']) for x in recurring[:cfg['issues_top_n']]]
        priorities += [dict(kind='old_error',dimension='grammar' if x['area'] in ('grammar','punctuation') else 'vocabulary',text=x['key']) for x in old[:cfg['old_errors_top_n']]]
        candidates = sorted([d for d in dims if d not in reduce],key=lambda d:(averages[d] if averages[d] is not None else 0,last_focus[d]))
        # Sau chiều điểm thấp nhất, nhường thứ tự cho chiều lâu chưa luyện.
        weakest=candidates[:1]
        ordered=weakest+[d for d in stale if d not in reduce and d not in weakest]
        priorities += [dict(kind='dimension',dimension=d,text=LABELS[d]) for d in ordered]
        return dict(priorities=priorities,reduce=reduce,stale=stale,issues=issues[:cfg['issues_top_n']],old=old[:cfg['old_errors_top_n']])

    def state(self):
        from ..utils import ai_number as number
        metrics,plan = self.metrics(),self.plan_items()
        dims = self.config['writing']['dimensions']
        lines = ['Recent sessions:']
        for s in self.rows('writing_sessions')[:self.config['analysis']['recent_display']]:
            scores = ','.join(d[:3]+':'+number(s['score_'+d]) for d in dims)
            lines.append(f'- {s["date"]}: {s["focus"]}/{s["verdict"]}; {scores}')
        lines += [f'Mean/{self.config["analysis"]["recent_sessions"]} sessions: '+', '.join(d+'='+number(metrics['averages'][d]) for d in dims),
                  'Open issues: '+('; '.join(x['issue_code']+' '+x['dimension']+':'+short(x['text'],5) for x in plan['issues']) or 'none'),
                  'Old errors: '+(', '.join(short(x['key'],3) for x in plan['old']) or 'none'),
                  'Reduce time: '+(','.join(plan['reduce']) or 'none'),
                  'Longest neglected first: '+','.join(plan['stale']),
                  f'Errors/100w this/last week: {number(metrics["errors_this_week"])}/{number(metrics["errors_last_week"])}; mean sentence {number(metrics["average_sentence_length"])} words; streak {metrics["streak"]}d; {metrics["sessions_7d"]} sessions/7d.',
                  'Suggested priorities (AI chooses): '+(' > '.join(x['dimension'] if x['kind']=='dimension' else short(x['text'],5) for x in plan['priorities'][:5]) or 'write 3 baseline sentences'),
                  f'Exercise: ≤{self.config["writing"]["exercise_short_minutes"]}min sentence repair; ≤{self.config["writing"]["exercise_medium_minutes"]}min paragraph rewrite; longer: outline development.',
                  'End: better/same/worse; decide whether to continue or switch focus. Explain in Vietnamese.']
        return '\n'.join(lines)

    def eligibility(self):
        cfg = self.config['writing']
        sessions = self.rows('writing_sessions')[:cfg['promote_window_sessions']]
        result = [('Số buổi',len(sessions)==cfg['promote_window_sessions'],f'{len(sessions)}/{cfg["promote_window_sessions"]}')]
        evaluated = False
        for dim in cfg['dimensions']:
            avg = mean([s['score_'+dim] for s in sessions])
            if avg is not None:
                evaluated = True
                result.append((dim,avg>=cfg['promote_min_score'],number(avg)+f' / cần {cfg["promote_min_score"]}'))
        result.append(('Có chiều được chấm',evaluated,'có' if evaluated else 'chưa chấm'))
        error_rate = mean([s['errors_count']/s['words']*100 for s in sessions])
        limit = cfg['errors_per_100_words_max'].get(self.level)
        result.append(('Lỗi/100 từ',error_rate is not None and limit is not None and error_rate<=limit,f'{number(error_rate)} / tối đa {limit if limit is not None else "C1: không có cấp kế"}'))
        return result
