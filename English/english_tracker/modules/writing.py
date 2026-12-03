"""Sáu chiều Writing, vấn đề lặp và gợi ý trọng tâm."""
from datetime import timedelta
from .base import Module
from ..db import insert
from ..inbox import scores
from ..utils import DIMENSIONS, normalize, mean, fmt, fmt_ai, compact, streak, week_start


class TrackerModule(Module):
    name = 'writing'

    def ingest(self, rows):
        for row in rows:
            f = row['fields']
            if row['tag'] == 'WRITE':
                values = dict(date=row['date'], level=self.level, words=int(f[0]), sentences=int(f[1]), minutes=float(f[2]), focus=f[4], verdict=f[5], level_note=f[6], line_hash=row['line_hash'])
                values.update({'score_' + k: v for k, v in scores(f[3]).items()})
                insert(self.db, 'writing_sessions', values)
            elif row['tag'] == 'ISSUE':
                if len(f) == 2:
                    issue = self.db.execute('SELECT dimension,text FROM writing_issues WHERE issue_code=?', (f[0],)).fetchone()
                    if issue is None:
                        raise ValueError(f'Mã ISSUE {f[0]} không tồn tại; xem state Writing.')
                    dimension, text, status = issue['dimension'], issue['text'], f[1]
                else:
                    dimension, text, status = f[0], normalize(f[1]), f[2]
                insert(self.db, 'issue_events', dict(date=row['date'], level=self.level, dimension=dimension, text=text, status=status, line_hash=row['line_hash']))

    def refresh(self):
        # Cùng ngày có nhiều WRITE: chia lỗi theo số từ, tổng không bị nhân đôi.
        self.db.execute('''UPDATE writing_sessions SET errors_count =
            (SELECT COUNT(*) FROM errors e WHERE e.date=writing_sessions.date AND e.writing_level=writing_sessions.level AND e.source='writing' AND e.result='fail')
            * 1.0 * words / (SELECT SUM(w.words) FROM writing_sessions w WHERE w.date=writing_sessions.date AND w.level=writing_sessions.level)''')
        groups = {}
        for row in self.db.execute('SELECT * FROM issue_events WHERE date<=? ORDER BY date,id', (self.today.isoformat(),)).fetchall():
            groups.setdefault((row['dimension'], row['text']), []).append(row)
        # Keep the issue registry: rebuilding it would reassign public codes after backdated imports.
        for (dimension, text), events in groups.items():
            first, last = events[0], events[-1]
            self.db.execute('''INSERT INTO writing_issues(date,level,dimension,text,status,first_seen,last_seen,times_seen) VALUES(?,?,?,?,?,?,?,?)
                ON CONFLICT(dimension,text) DO UPDATE SET date=excluded.date,level=excluded.level,
                status=excluded.status,first_seen=excluded.first_seen,last_seen=excluded.last_seen,times_seen=excluded.times_seen''',
                (first['date'], first['level'], dimension, text, last['status'], first['date'], last['date'], len(events)))

    def sessions(self, limit=None):
        query = 'SELECT * FROM writing_sessions WHERE level=? AND date<=? ORDER BY date DESC,id DESC'
        args = [self.level, self.today.isoformat()]
        if limit is not None: query += ' LIMIT ?'; args.append(limit)
        return [dict(r) for r in self.db.execute(query, args)]

    def averages(self, sessions):
        return {d: mean([s['score_' + d] for s in sessions]) for d in DIMENSIONS}

    def plan_items(self, for_ai=False):
        config = self.cfg['writing']
        sessions = self.sessions()
        recent = sessions[:config['recent_sessions']]
        averages = self.averages(recent)
        reduce = [d for d in DIMENSIONS if len(sessions) >= config['good_streak_sessions'] and all(s['score_' + d] is not None and s['score_' + d] >= config['good_score'] for s in sessions[:config['good_streak_sessions']])]
        recent_dates = [s['date'] for s in sessions[:config['recurring_issue_sessions']]]
        issues = []
        for issue in self.db.execute("SELECT * FROM writing_issues WHERE status='open' AND first_seen<=? ORDER BY last_seen DESC,id", (self.today.isoformat(),)):
            if len(recent_dates) < config['recurring_issue_sessions']: continue
            # ISSUE không có session_id: chỉ xác nhận lặp trên các ngày buổi học khác nhau.
            if len(set(recent_dates)) < config['recurring_issue_sessions']: continue
            if all(self.db.execute("SELECT 1 FROM issue_events WHERE dimension=? AND text=? AND status='open' AND date=?", (issue['dimension'], issue['text'], day)).fetchone() for day in recent_dates):
                issues.append(dict(issue))
        old = [dict(r) for r in self.db.execute("SELECT * FROM error_items i WHERE status IN ('ACTIVE','REOPENED','PRACTICING') AND EXISTS(SELECT 1 FROM errors e WHERE e.source='writing' AND e.result='fail' AND e.area=i.area AND (e.code=i.key OR lower(trim(e.wrong))=i.key)) ORDER BY reopened_count DESC,fail_count_total DESC")]
        focus = [f'{r["dimension"]}: {r["issue_code"]} {compact(r["text"], 35)}' for r in issues if r['dimension'] not in reduce]
        # Một chiều ổn không che mất lỗi cũ cụ thể cần sửa.
        focus.extend(('Recurring error ' if for_ai else 'Lỗi cũ ') + r['code'] for r in old[:config['state_issues_limit']])
        weakest = sorted((d for d in DIMENSIONS if d not in reduce and averages[d] is not None), key=lambda d: averages[d])
        focus.extend(d for d in weakest if not any(v.startswith(d + ':') for v in focus))
        last_focus = {d: next((s['date'] for s in sessions if s['focus'] == d), '') for d in DIMENSIONS}
        neglected = sorted(DIMENSIONS, key=lambda d: last_focus[d])
        focus.extend(d for d in neglected if d not in reduce and d not in focus)
        return dict(focus=focus, reduce=reduce, neglected=neglected, averages=averages, issues=issues, old=old)

    def metrics(self, sessions):
        words = sum(s['words'] for s in sessions)
        sentences = sum(s['sentences'] for s in sessions)
        return dict(words=words, sentence_length=words / sentences if sentences else None,
                    errors_per_100=sum(s['errors_count'] for s in sessions) * 100 / words if words else None,
                    streak=streak([s['date'] for s in sessions], self.today))

    def state(self):
        sessions = self.sessions(); items = self.plan_items(for_ai=True); config = self.cfg['writing']
        start = week_start(self.today, self.cfg)
        current = [s for s in sessions if s['date'] >= start.isoformat()]
        previous = [s for s in sessions if (start - timedelta(days=7)).isoformat() <= s['date'] < start.isoformat()]
        metrics = self.metrics(sessions)
        lines = [f'# Writing {self.level}', 'Recent sessions:']
        for s in sessions[:3]:
            marks = ','.join(f'{d}={s["score_" + d]}' for d in DIMENSIONS if s['score_' + d] is not None)
            lines.append(f'- {s["date"]} {s["focus"] or "unselected"}/{s["verdict"]}: {marks or "unscored"}')
        lines.append(f'Means, last {config["recent_sessions"]}: ' + ', '.join(f'{d}={fmt_ai(v)}' for d, v in items['averages'].items()))
        opened = self.db.execute("SELECT issue_code,dimension,text FROM writing_issues WHERE status='open' AND first_seen<=? ORDER BY last_seen DESC LIMIT ?", (self.today.isoformat(), config['state_issues_limit'])).fetchall()
        lines.append('Open issues: ' + ('; '.join(r['issue_code'] + ' ' + r['dimension'] + ':' + compact(r['text'], 35) for r in opened) or 'none'))
        lines.append('Recurring errors: ' + (', '.join(e['code'] for e in items['old'][:config['state_issues_limit']]) or 'none'))
        lines.append('Reduce time: ' + (', '.join(items['reduce']) or 'none'))
        lines.append('Least recently practiced: ' + ', '.join(items['neglected'][:2]))
        lines.append(f'Errors/100 words, this/last week: {fmt_ai(self.metrics(current)["errors_per_100"])}/{fmt_ai(self.metrics(previous)["errors_per_100"])}; mean words/sentence={fmt_ai(metrics["sentence_length"])}; streak={metrics["streak"]} days; {len([s for s in sessions if s["date"] >= (self.today-timedelta(days=6)).isoformat()])} sessions/7d.')
        lines.append('Suggested priorities: ' + (' → '.join(compact(f, 45) for f in items['focus'][:5]) or 'maintain; choose another dimension'))
        lines.append(f'Practice: ≤{config["sentence_exercise_minutes"]} min sentence correction; {config["sentence_exercise_minutes"]+1}–{config["paragraph_exercise_minutes"]} min paragraph rewrite; >{config["paragraph_exercise_minutes"]} min develop ideas from an outline.')
        return '\n'.join(lines) + '\n'

    def eligibility(self):
        config = self.cfg['writing']; n = config['promote_window_sessions']
        sessions = self.sessions(n); averages = self.averages(sessions)
        checked = [v for v in averages.values() if v is not None]
        threshold = config['errors_per_100_words_max'].get(self.level)
        error_rate = mean([s['errors_count'] * 100 / s['words'] for s in sessions])
        return [(f'Có đủ {n} buổi ở {self.level}', len(sessions) >= n, f'{len(sessions)}/{n}'),
                ('TB mọi chiều có chấm đạt ngưỡng', bool(checked) and all(v >= config['promote_min_score'] for v in checked), ', '.join(f'{d}={fmt(v)}' for d,v in averages.items())),
                ('Lỗi/100 từ trong giới hạn', threshold is not None and error_rate is not None and error_rate <= threshold, f'{fmt(error_rate)}/{threshold if threshold is not None else "C1 tối đa"}')]
