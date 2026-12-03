"""Nhật ký nghe tự chấm; không sinh nội dung bài nghe."""
from datetime import date, timedelta
from .base import Module, condition
from ..db import insert, rows
from ..utils import mean, fmt, fmt_ai, short, week_start

class Listening(Module):
    skill='listening'

    def ingest(self, records):
        for record in records:
            insert(self.db,'listening_log',{**record['common'],**record['data']})

    def logs(self):
        return rows(self.db,'listening_log',self.today,self.level)

    def statistics(self):
        logs=self.logs()
        recent=[r for r in logs if r['date']>str(self.today-timedelta(days=28))]
        weekly=[]
        for offset in reversed(range(4)):
            start=week_start(self.today)-timedelta(days=7*offset)
            group=[r for r in recent if start<=date.fromisoformat(r['date'])<start+timedelta(days=7)]
            weekly.append({'date':str(start),'minutes':sum(r['minutes'] for r in group),
                           'subtitle':{sub:mean([r['main_pct'] for r in group if r['subtitle']==sub]) for sub in ('none','en','vi')}})
        return {'minutes_7d':sum(r['minutes'] for r in recent if r['date']>str(self.today-timedelta(days=7))),
                'minutes_28d':sum(r['minutes'] for r in recent),
                'subtitle':{sub:mean([r['main_pct'] for r in recent if r['subtitle']==sub]) for sub in ('none','en','vi')},
                'weekly':weekly}

    def plan_items(self):
        logs=self.logs()
        stale=not logs or (self.today-date.fromisoformat(logs[-1]['date'])).days>self.cfg['listening']['remind_after_days']
        return {'remind':stale,'source':logs[-1]['source'] if logs else 'nguồn tự chọn ở mức hiện tại'}

    def state(self):
        fmt=fmt_ai
        stats=self.statistics()
        logs=self.logs()
        body=f'Listening, last 7/28d: {fmt(stats["minutes_7d"])} / {fmt(stats["minutes_28d"])} min.\n'
        body+='Mean main-idea comprehension by subtitles: '+', '.join(sub+'='+fmt(v)+'%' for sub,v in stats['subtitle'].items())+'.\n'
        body+='4-week trend (minutes; main-idea % by subtitles):\n'
        for week in stats['weekly']:
            body+=week['date']+': '+fmt(week['minutes'])+' min; '+', '.join(sub+'='+fmt(value) for sub,value in week['subtitle'].items())+'.\n'
        body+='Recent sources: '+('; '.join(short(r['source'],35) for r in logs[-3:]) or 'none')+'.\n'
        body+='Last session: '+(logs[-1]['date'] if logs else 'none')+'.\n'
        if self.plan_items()['remind']:
            body+='Gentle reminder: resume with a short listening session.\n'
        body+='Compare comprehension within subtitle groups; improvement means understanding more with fewer subtitles. Self-report only; no generated listening lessons.\n'
        return self.document(body)

    def eligibility(self):
        cfg=self.cfg['listening']
        window=cfg['promote_consecutive_sessions']
        recent=self.logs()[-window:]
        good=all(r['subtitle']=='none' and r['source_level']==self.level and r['main_pct']>=cfg['promote_main_idea_min'] for r in recent)
        return [condition('Nghe liên tiếp không phụ đề',len(recent)>=window and good,
            f'{len(recent)}/{window} lượt gần nhất; từng lượt cần nguồn {self.level}, none, ý chính ≥ {cfg["promote_main_idea_min"]}%.')]
