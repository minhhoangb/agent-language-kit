"""Nhật ký nói tự chấm; so sánh cùng chủ đề."""
from datetime import timedelta
from .base import Module
from ..db import insert
from ..utils import normalize, mean, fmt, fmt_ai, compact

DIMS = ('fluency', 'pronunciation', 'vocabulary')


class TrackerModule(Module):
    name = 'speaking'

    def ingest(self, rows):
        for row in rows:
            if row['tag'] != 'SPEAK': continue
            f = row['fields']
            insert(self.db, 'speaking_log', dict(date=row['date'], level=self.level, topic=normalize(f[0]), minutes=float(f[1]), fluency=int(f[2]), pronunciation=int(f[3]), vocabulary=int(f[4]), note=f[5], line_hash=row['line_hash']))

    def logs(self):
        return [dict(r) for r in self.db.execute('SELECT * FROM speaking_log WHERE level=? AND date<=? ORDER BY date DESC,id DESC', (self.level, self.today.isoformat()))]

    def plan_items(self):
        logs = self.logs(); topics = {}
        for row in reversed(logs): topics.setdefault(row['topic'], []).append(row)
        singles = [rows[0] for rows in topics.values() if len(rows) == 1]
        repeat = min(singles, key=lambda r: (r['date'],r['id']))['topic'] if singles else None
        averages = {d: mean([r[d] for r in logs[:self.cfg['speaking']['promote_window_sessions']]]) for d in DIMS}
        return dict(repeat=repeat, averages=averages, topics=topics)

    def state(self):
        logs = self.logs(); items = self.plan_items(); measured = [d for d in DIMS if items['averages'][d] is not None]
        lines = [f'# Speaking {self.level}', 'Speaking minutes, 7/28d: ' + '/'.join(f'{sum(r["minutes"] for r in logs if r["date"] >= (self.today-timedelta(days=n-1)).isoformat()):.1f}' for n in (7,28)),
            f'Means, last {self.cfg["speaking"]["promote_window_sessions"]}: ' + ', '.join(d + '=' + fmt_ai(v) for d,v in items['averages'].items()),
            'Weakest dimension: ' + (min(measured, key=lambda d: items['averages'][d]) if measured else 'n/a'),
            'Repeat topic: ' + compact(items['repeat'] or 'choose a familiar topic', 50)]
        repeated = [(topic, rows) for topic, rows in items['topics'].items() if len(rows) > 1]
        repeated.sort(key=lambda pair: pair[1][-1]['date'], reverse=True)
        for topic, rows in repeated[:3]:
            first,last = rows[0],rows[-1]
            lines.append(f'{compact(topic, 35)}: {first["date"]} → {last["date"]}; ' + ', '.join(f'{d} {first[d]}→{last[d]}' for d in DIMS))
        lines.append('Replay earlier recordings for comparison; all scores are self-reported.')
        return '\n'.join(lines) + '\n'

    def eligibility(self):
        c = self.cfg['speaking']; logs = self.logs()[:c['promote_window_sessions']]
        checks = [(f'Đủ {c["promote_window_sessions"]} buổi', len(logs) == c['promote_window_sessions'], str(len(logs)))]
        for d in DIMS:
            avg = mean([r[d] for r in logs])
            checks.append((f'TB {d} ≥ {c["promote_min_score"]}', avg is not None and avg >= c['promote_min_score'], fmt(avg)))
        return checks
