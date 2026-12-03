"""Nhật ký nghe tự chấm; không sinh bài nghe."""
from datetime import date, timedelta
from .base import Module
from ..db import insert
from ..utils import mean, number, short


class Listening(Module):
    skill='listening'

    def ingest(self,rows):
        for row in rows:
            insert(self.con,'listening_log',row)

    def metrics(self):
        rows=self.rows('listening_log')
        recent=[r for r in rows if 0 <= (self.today-date.fromisoformat(r['date'])).days < self.config['analysis']['month_days']]
        return dict(minutes_7d=sum(r['minutes'] for r in recent if (self.today-date.fromisoformat(r['date'])).days<7),
                    minutes_28d=sum(r['minutes'] for r in recent),
                    subtitles={sub:mean([r['main_pct'] for r in recent if r['subtitle']==sub]) for sub in ('none','en','vi')},
                    weeks=[dict(minutes=sum(r['minutes'] for r in recent if offset*7 <= (self.today-date.fromisoformat(r['date'])).days <(offset+1)*7),
                                main=mean([r['main_pct'] for r in recent if offset*7 <= (self.today-date.fromisoformat(r['date'])).days <(offset+1)*7])) for offset in range(4)])

    def plan_items(self):
        return dict(minutes=self.config['weekly_plan']['listening_min_minutes'])

    def state(self):
        from ..utils import ai_number as number
        m=self.metrics()
        rows=self.rows('listening_log')
        lines=[f'Listening minutes 7/28d: {m["minutes_7d"]:g}/{m["minutes_28d"]:g}.',
               'Main-idea comprehension by subtitles: '+', '.join(k+'='+number(v)+'%' for k,v in m['subtitles'].items()),
               '4 weeks (old→new), minutes/main%: '+'; '.join(f'{w["minutes"]:g}/{number(w["main"])}%' for w in m['weeks'][::-1]),
               'Recent sources: '+('; '.join(short(r['source'],7)+f'({r["source_level"]},{r["subtitle"]})' for r in rows[:3]) or 'none'),
               'Last session: '+(rows[0]['date'] if rows else 'none')+'.']
        if not rows or (self.today-date.fromisoformat(rows[0]['date'])).days>self.config['analysis']['listening_warning_days']:
            lines.append(f'Inactive >{self.config["analysis"]["listening_warning_days"]}d or no history: gently suggest a short listen today.')
        lines.append('Self-report only; no audio recognition/grading. Explain in Vietnamese.')
        return '\n'.join(lines)

    def eligibility(self):
        cfg=self.config['listening']
        recent=self.rows('listening_log')[:cfg['promote_consecutive_sessions']]
        return [('Số lượt liên tiếp',len(recent)==cfg['promote_consecutive_sessions'],f'{len(recent)}/{cfg["promote_consecutive_sessions"]}'),
                ('Không phụ đề, đúng mức, hiểu ý chính',bool(recent) and all(r['subtitle']=='none' and r['source_level']==self.level and r['main_pct']>=cfg['promote_main_idea_min'] for r in recent),
                 '; '.join(f'{r["main_pct"]:g}%/{r["subtitle"]}/{r["source_level"]}' for r in recent) or 'chưa có')]
