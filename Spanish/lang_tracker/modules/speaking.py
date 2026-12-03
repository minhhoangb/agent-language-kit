"""Nhật ký nói tự chấm và so sánh khi nói lại chủ đề."""
from datetime import timedelta
from collections import defaultdict
from .base import Module, condition
from ..db import insert, rows
from ..utils import normalize, mean, fmt, fmt_ai, short

AXES=('fluency','pronunciation','vocabulary')

class Speaking(Module):
    skill='speaking'

    def ingest(self, records):
        for record in records:
            data=record['data']
            insert(self.db,'speaking_log',{**record['common'],**data,'topic_key':normalize(data['topic'])})

    def logs(self):
        return rows(self.db,'speaking_log',self.today,self.level)

    def topics(self):
        topics=defaultdict(list)
        for row in self.logs():
            topics[row['topic_key']].append(row)
        return topics

    def statistics(self):
        logs=self.logs()
        recent=logs[-self.cfg['speaking']['promote_window_sessions']:]
        averages={dim:mean([r[dim] for r in recent]) for dim in AXES}
        scored=[dim for dim in AXES if averages[dim] is not None]
        return {'minutes_7d':sum(r['minutes'] for r in logs if r['date']>str(self.today-timedelta(days=7))),
                'minutes_28d':sum(r['minutes'] for r in logs if r['date']>str(self.today-timedelta(days=28))),
                'averages':averages,'weakest':min(scored,key=lambda dim:averages[dim]) if scored else 'fluency'}

    def plan_items(self):
        singles=[group[0] for group in self.topics().values() if len(group)==1]
        oldest=min(singles,key=lambda r:(r['date'],r['id'])) if singles else None
        return {'repeat':oldest['topic'] if oldest else 'chủ đề tự chọn','weakest':self.statistics()['weakest']}

    def state(self):
        fmt=fmt_ai
        stats=self.statistics()
        body=f'Speaking, last 7/28d: {fmt(stats["minutes_7d"])} / {fmt(stats["minutes_28d"])} min.\n'
        body+='Mean, last 4 sessions: '+', '.join(dim+'='+fmt(v) for dim,v in stats['averages'].items())+'.\n'
        repeat=self.plan_items()['repeat'] if any(len(group)==1 for group in self.topics().values()) else 'learner-selected topic'
        body+='Weakest dimension: '+stats['weakest']+'. Repeat topic: '+short(repeat,50)+'.\n'
        body+='## First → latest attempt\n'
        repeated=[group for group in self.topics().values() if len(group)>1]
        repeated.sort(key=lambda group:group[-1]['date'],reverse=True)
        for group in repeated[:self.cfg['limits']['state_recent']]:
            first,last=group[0],group[-1]
            body+=f'- {short(last["topic"],40)}: {first["date"]} → {last["date"]}; '+', '.join(f'{dim} {first[dim]}→{last[dim]}' for dim in AXES)+'.\n'
        body+='Replay old recordings for self-comparison. Self-report only; pay attention to r, j, ñ.\n'
        return self.document(body)

    def eligibility(self):
        cfg=self.cfg['speaking']
        recent=self.logs()[-cfg['promote_window_sessions']:]
        checks=[condition('Số buổi',len(recent)>=cfg['promote_window_sessions'],f'{len(recent)}/{cfg["promote_window_sessions"]}')]
        for dim in AXES:
            score=mean([r[dim] for r in recent])
            checks.append(condition(dim,score is not None and score>=cfg['promote_min_score'],f'{fmt(score)} ≥ {cfg["promote_min_score"]}'))
        return checks
