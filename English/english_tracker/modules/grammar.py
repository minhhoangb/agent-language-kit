"""Vòng đời mục lỗi và hai bảng ưu tiên độc lập."""
from datetime import date, timedelta
from .base import Module
from ..db import insert
from ..utils import normalize, compact, week_start, fmt

GRAMMAR_AREAS = ('grammar', 'punctuation', 'cohesion', 'style')


def item_key(event):
    return event['code'] if event['area'] in GRAMMAR_AREAS else normalize(event['wrong'])


def lifecycle(events, today, config):
    """Count spaced passes on strictly later dates than the latest failure."""
    fails, passes, last_fail, reopened = 0, [], None, 0
    status = 'NEW'
    def can_fix(day):
        if last_fail is None or (day - last_fail).days < config['fixed_after_weeks_clean'] * 7:
            return False
        selected = []
        for passed in passes:
            if not selected or (passed - selected[-1]).days >= config['pass_spacing_days']:
                selected.append(passed)
        return len(selected) >= config['fixed_min_passes']
    # Dates carry no attempt sequence; a failure invalidates all same-day passes.
    for event in sorted(events, key=lambda e: (e['date'], e['result'] != 'fail')):
        day = date.fromisoformat(event['date'])
        if day > today: continue
        if can_fix(day): status = 'FIXED'
        if event['result'] == 'fail':
            if status == 'FIXED': reopened += 1
            last_fail, passes = day, []
            fails += 1
            status = 'REOPENED' if reopened else ('ACTIVE' if fails >= config['active_after_fails'] else 'NEW')
        elif last_fail is not None and day > last_fail:
            passes.append(day)
    if can_fix(today): status = 'FIXED'
    return status, reopened


def calculate_status(events, today, config):
    return lifecycle(events, today, config)[0]


class TrackerModule(Module):
    name = 'grammar'

    def ingest(self, rows):
        for row in rows:
            tag, f = row['tag'], row['fields']
            if tag == 'ERR':
                insert(self.db, 'errors', dict(date=row['date'], level=self.level, writing_level=self.cfg['levels']['writing'], area=f[0], code=f[1], wrong=f[2], correct=f[3], sentence=f[4], severity=int(f[5]), source=f[6], result='fail', line_hash=row['line_hash']))
            elif tag == 'PASS':
                matches = self.db.execute("SELECT * FROM errors WHERE result='fail' AND date<=? ORDER BY date DESC,id DESC", (row['date'],)).fetchall()
                matches = [e for e in matches if e['code'] == f[0] or normalize(e['wrong']) == normalize(f[0])]
                keys = {(e['area'], item_key(e)) for e in matches}
                if not matches: raise ValueError('PASS chưa khớp mục từng sai; nhập ERR trước: ' + f[0])
                if len(keys) > 1: raise ValueError('PASS khớp nhiều mục; dùng mã hoặc cụm sai chính xác hơn')
                e = matches[0]
                insert(self.db, 'errors', dict(date=row['date'], level=self.level, writing_level=self.cfg['levels']['writing'], area=e['area'], code=e['code'], wrong=e['wrong'], correct=e['correct'], sentence='', severity=1, source=f[1], result='pass', line_hash=row['line_hash']))
            elif tag == 'EXERCISE':
                insert(self.db, 'exercises', dict(date=row['date'], level=self.cfg['levels'][f[0]], module=f[0], code_or_topic=f[1], correct=int(f[2]), total=int(f[3]), line_hash=row['line_hash']))

    def histories(self, end=None, level=None):
        end = end or self.today
        query = 'SELECT * FROM errors WHERE date<=?'
        args = [end.isoformat()]
        if level: query += ' AND level=?'; args.append(level)
        histories = {}
        for event in self.db.execute(query + ' ORDER BY date,id', args):
            key = (event['area'], item_key(event))
            histories.setdefault(key, []).append(dict(event))
        for event in self.db.execute("SELECT * FROM exercises WHERE module='grammar' AND date<=? ORDER BY date,id", (end.isoformat(),)):
            if event['correct'] / event['total'] < self.cfg['grammar']['fixed_min_exercise_accuracy']: continue
            for key, events in histories.items():
                if key[1] == event['code_or_topic'] and any(e['date'] <= event['date'] for e in events):
                    # Lifecycle uses dates, never unrelated error/exercise IDs or import order.
                    events.append(dict(date=event['date'], result='pass', severity=1, source='exercise'))
        return histories

    def refresh(self):
        histories = self.histories()
        for (area, key), events in histories.items():
            fails = [e for e in events if e['result'] == 'fail']
            if not fails: continue
            status, reopened = lifecycle(events, self.today, self.cfg['grammar'])
            week = week_start(self.today, self.cfg).isoformat()
            planned = self.db.execute('SELECT 1 FROM practice_plan WHERE area=? AND key=? AND week=?', (area, key, week)).fetchone()
            if planned and status in ('NEW', 'ACTIVE'): status = 'PRACTICING'
            passed = [e['date'] for e in events if e['result'] == 'pass']
            values = dict(date=fails[0]['date'], level=fails[0]['level'], area=area, key=key, code=fails[-1]['code'], display_wrong=fails[-1]['wrong'], display_correct=fails[-1]['correct'], status=status, fail_count_total=len(fails), first_seen=fails[0]['date'], last_fail=fails[-1]['date'], last_pass=max(passed) if passed else None, reopened_count=reopened, level_first_seen=fails[0]['level'])
            columns = ','.join(values)
            updates = ','.join(f'{k}=excluded.{k}' for k in values if k not in ('area', 'key'))
            self.db.execute(f'INSERT INTO error_items ({columns}) VALUES ({",".join("?" for _ in values)}) ON CONFLICT(area,key) DO UPDATE SET {updates}', tuple(values.values()))
            self.db.execute('INSERT INTO error_status_history(date,level,area,key,status) VALUES(?,?,?,?,?) ON CONFLICT(date,area,key) DO UPDATE SET status=excluded.status', (self.today.isoformat(), self.level, area, key, status))

    def rankings(self):
        result = dict(grammar=[], vocabulary=[])
        histories = self.histories()
        weights = self.cfg['grammar']['priority']
        for row in self.db.execute("SELECT * FROM error_items WHERE status!='FIXED'"):
            item = dict(row)
            fails = [e for e in histories.get((row['area'], row['key']), []) if e['result'] == 'fail']
            recent30 = [e for e in fails if 0 <= (self.today - date.fromisoformat(e['date'])).days < 30]
            recent7 = [e for e in fails if 0 <= (self.today - date.fromisoformat(e['date'])).days < 7]
            score = len(recent30) * weights['w_fail_30d'] + len(recent7) * weights['w_fail_7d']
            if row['status'] == 'REOPENED': score += weights['bonus_reopened']
            if any(e['severity'] == 2 for e in recent30): score += weights['bonus_severity2']
            if not any((self.today - date.fromisoformat(e['date'])).days < 14 for e in fails): score -= weights['penalty_clean_14d']
            item.update(priority=score, fails_30d=len(recent30))
            result['grammar' if row['area'] in GRAMMAR_AREAS else 'vocabulary'].append(item)
        for items in result.values(): items.sort(key=lambda e: (-e['priority'], e['key']))
        return result

    def plan_items(self):
        rankings = self.rankings()
        return {k: rows[:self.cfg['grammar']['weekly_top_n' if k == 'grammar' else 'vocab_top_n']] for k, rows in rankings.items()}

    def state(self):
        ranking = self.plan_items()
        lines = [f'# Grammar {self.level}', 'Grammar priorities:']
        for e in ranking['grammar']:
            lines.append(f'- {e["code"]}: {e["status"]}, {e["fails_30d"]} fails/30d, priority={e["priority"]}; {compact(e["display_wrong"], 35)} → {compact(e["display_correct"], 35)}')
        lines.append('Lexical errors (separate from word bank):')
        for e in ranking['vocabulary']:
            lines.append(f'- {compact(e["display_wrong"], 35)} → {compact(e["display_correct"], 35)}: {e["status"]}')
        return '\n'.join(lines) + '\n'

    def eligibility(self):
        config = self.cfg['grammar']['promote']
        weeks = config['consecutive_weeks']
        end = week_start(self.today, self.cfg) - timedelta(days=1)
        checks = []
        for i in range(weeks):
            cutoff = end - timedelta(weeks=i); start = cutoff - timedelta(days=6)
            active = sum(calculate_status(events, cutoff, self.cfg['grammar']) in ('ACTIVE', 'REOPENED') for (area, key), events in self.histories(cutoff).items() if area in GRAMMAR_AREAS)
            exercises = self.db.execute("SELECT correct,total FROM exercises WHERE module='grammar' AND level=? AND date BETWEEN ? AND ?", (self.level, start.isoformat(), cutoff.isoformat())).fetchall()
            accuracy = sum(e['correct'] / e['total'] for e in exercises) / len(exercises) if exercises else None
            checks.append((f'Tuần kết thúc {cutoff}: lỗi tồn đọng ≤ {config["max_active_items"]}, bài tập ≥ {config["min_exercise_accuracy"]:.0%}', active <= config['max_active_items'] and accuracy is not None and accuracy >= config['min_exercise_accuracy'], f'{active} lỗi; chính xác {fmt(accuracy * 100 if accuracy is not None else None)}%'))
        return checks
