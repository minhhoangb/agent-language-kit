"""Nhật ký nghe tự chấm; không sinh nội dung bài nghe."""
from datetime import timedelta, date
from .base import Module
from ..db import insert
from ..utils import mean, fmt_ai, compact, week_start


class TrackerModule(Module):
    name = 'listening'

    def ingest(self, rows):
        for row in rows:
            if row['tag'] != 'LISTEN': continue
            f = row['fields']
            insert(self.db, 'listening_log', dict(date=row['date'], level=self.level, source=f[0], minutes=float(f[1]), source_level=f[2], main_pct=float(f[3]), detail_pct=float(f[4]), verbatim_pct=float(f[5]), subtitle=f[6], note=f[7], line_hash=row['line_hash']))

    def logs(self):
        return [dict(r) for r in self.db.execute('SELECT * FROM listening_log WHERE level=? AND date<=? ORDER BY date DESC,id DESC', (self.level, self.today.isoformat()))]

    def plan_items(self):
        logs = [r for r in self.logs() if r['date'] >= (self.today - timedelta(days=27)).isoformat()]
        return dict(main_none=mean([r['main_pct'] for r in logs if r['subtitle'] == 'none']))

    def state(self):
        logs = self.logs(); recent = [r for r in logs if r['date'] >= (self.today - timedelta(days=27)).isoformat()]
        seven = sum(r['minutes'] for r in recent if r['date'] >= (self.today - timedelta(days=6)).isoformat())
        lines = [f'# Listening {self.level}', f'Listening minutes, 7/28d: {seven:.1f}/{sum(r["minutes"] for r in recent):.1f}.',
                 'Mean main-idea comprehension by subtitles (28d): ' + '; '.join(s + '=' + fmt_ai(mean([r['main_pct'] for r in recent if r['subtitle'] == s])) + '%' for s in ('none', 'en', 'vi'))]
        start = week_start(self.today, self.cfg)
        for i in reversed(range(4)):
            begin = start - timedelta(weeks=i); end = begin + timedelta(days=6)
            week = [r for r in logs if begin.isoformat() <= r['date'] <= end.isoformat()]
            lines.append(f'Week {begin}: {sum(r["minutes"] for r in week):.0f} min; ' + ', '.join(s + ':' + fmt_ai(mean([r['main_pct'] for r in week if r['subtitle'] == s])) for s in ('none','en','vi')))
        lines.append('Recent sources: ' + (', '.join(compact(r['source'], 35) for r in logs[:3]) or 'none'))
        last = logs[0]['date'] if logs else None
        lines.append('Last listened: ' + (last or 'never') + ('; reminder: listen briefly today.' if last is None or (self.today-date.fromisoformat(last)).days > self.cfg['listening']['remind_after_days'] else '.'))
        return '\n'.join(lines) + '\n'

    def eligibility(self):
        c = self.cfg['listening']; n = c['promote_consecutive_sessions']
        # Bỏ lượt có phụ đề; trong chuỗi không phụ đề, nguồn khác mức làm đứt chuỗi.
        logs = [r for r in self.logs() if r['subtitle'] == 'none'][:n]
        passed = len(logs) == n and all(r['source_level'] == self.level and r['main_pct'] >= c['promote_main_idea_min'] for r in logs)
        return [(f'{n} lượt không phụ đề liên tiếp, nguồn {self.level}, hiểu ≥ {c["promote_main_idea_min"]}%', passed, ', '.join(f'{r["main_pct"]:.0f}%/{r["source_level"]}' for r in logs) or 'chưa có')]
