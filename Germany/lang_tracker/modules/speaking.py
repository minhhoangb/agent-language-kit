"""Nhật ký nói tự chấm và so sánh cùng chủ đề."""
from datetime import date
from .base import Module
from ..db import insert
from ..utils import mean, number, short

DIMS=('fluency','pronunciation','vocabulary')


class Speaking(Module):
    skill='speaking'

    def ingest(self,rows):
        for row in rows:
            insert(self.con,'speaking_log',row)

    def metrics(self):
        rows=self.rows('speaking_log')
        return dict(minutes_7d=sum(r['minutes'] for r in rows if (self.today-date.fromisoformat(r['date'])).days<7),
                    minutes_28d=sum(r['minutes'] for r in rows if (self.today-date.fromisoformat(r['date'])).days<28),
                    averages={d:mean([r[d] for r in rows[:self.config['speaking']['promote_window_sessions']]]) for d in DIMS})

    def plan_items(self):
        groups={}
        for row in self.rows('speaking_log',False)[::-1]:
            groups.setdefault(row['normalized_topic'],[]).append(row)
        singles=[v[0] for v in groups.values() if len(v)==1]
        return dict(repeat_topic=min(singles,key=lambda x:(x['date'],x['id']))['topic'] if singles else None,
                    minutes=self.config['weekly_plan']['speaking_min_minutes'],groups=groups)

    def state(self):
        from ..utils import ai_number as number
        m=self.metrics()
        plan=self.plan_items()
        assessed=[d for d in DIMS if m['averages'][d] is not None]
        lowest=min(assessed,key=lambda d:m['averages'][d]) if assessed else 'insufficient data'
        lines=[f'Speaking minutes 7/28d: {m["minutes_7d"]:g}/{m["minutes_28d"]:g}.',
               f'Mean/{self.config["speaking"]["promote_window_sessions"]} sessions: '+', '.join(d+'='+number(m['averages'][d]) for d in DIMS),
               'Weakest dimension: '+lowest+'.',
               'Suggested repeat topic: '+short(plan['repeat_topic'] or 'none',12)+'.']
        for topic,history in list(plan['groups'].items())[-5:]:
            if len(history)>1:
                a,b=history[0],history[-1]
                scores=lambda r:'/'.join(f'{r[d]:g}' for d in DIMS)
                lines.append(f'- {short(b["topic"],6)}: {a["date"]}→{b["date"]}; {scores(a)} → {scores(b)}')
        lines.append('Replay old recordings for comparison; ratings are self-reported. Explain in Vietnamese.')
        return '\n'.join(lines)

    def eligibility(self):
        cfg=self.config['speaking']
        rows=self.rows('speaking_log')[:cfg['promote_window_sessions']]
        result=[('Số buổi',len(rows)==cfg['promote_window_sessions'],f'{len(rows)}/{cfg["promote_window_sessions"]}')]
        for dim in DIMS:
            avg=mean([r[dim] for r in rows])
            result.append((dim,avg is not None and avg>=cfg['promote_min_score'],number(avg)+f' / cần {cfg["promote_min_score"]}'))
        return result
