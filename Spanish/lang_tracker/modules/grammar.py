"""Lỗi đếm theo mã/cụm; vòng đời thuần túy và ưu tiên riêng."""
from datetime import date, timedelta
from .base import Module, condition
from ..db import insert, rows
from ..utils import CODE_AREAS, normalize, week_start, mean, fmt, short

def _fixed(events, today, cfg):
    failures = [e for e in events if e['result'] == 'fail' and e['date'] <= str(today)]
    if not failures:
        return False
    last = max(e['date'] for e in failures)
    if (today - date.fromisoformat(last)).days < cfg['fixed_after_weeks_clean'] * 7:
        return False
    passes = sorted({e['date'] for e in events if e['result'] == 'pass' and last < e['date'] <= str(today)})
    selected = []
    for day in passes:
        if not selected or (date.fromisoformat(day) - date.fromisoformat(selected[-1])).days >= cfg['fixed_pass_spacing_days']:
            selected.append(day)
    return len(selected) >= cfg['fixed_min_passes']

def lifecycle_details(history, today, cfg, practicing_week=None):
    """Re-play theo ngày để nhận ra lần tái phạm sau thời kỳ FIXED."""
    events = sorted((dict(e) for e in history if e['date'] <= str(today)), key=lambda e: (e['date'], e.get('id', 0)))
    past, reopened, fails = [], 0, 0
    status = 'NEW'
    for event in events:
        if event['result'] == 'fail':
            if _fixed(past, date.fromisoformat(event['date']), cfg):
                reopened += 1
                status = 'REOPENED'
            elif status != 'REOPENED':
                status = 'ACTIVE' if fails + 1 >= cfg['active_after_fails'] else 'NEW'
            fails += 1
        past.append(event)
    if _fixed(past, today, cfg):
        status = 'FIXED'
    elif practicing_week == str(week_start(today)) and status in {'NEW', 'ACTIVE', 'REOPENED'}:
        status = 'PRACTICING'
    return status, reopened

def lifecycle(history, today, cfg, practicing_week=None):
    return lifecycle_details(history, today, cfg, practicing_week)[0]

def priority(history, status, today, cfg):
    failures = [e for e in history if e['result'] == 'fail' and e['date'] <= str(today)]
    recent30 = [e for e in failures if e['date'] > str(today - timedelta(days=30))]
    recent7 = [e for e in failures if e['date'] > str(today - timedelta(days=7))]
    p = cfg['priority']
    return (len(recent30) * p['w_fail_30d'] + len(recent7) * p['w_fail_7d']
            + (p['bonus_reopened'] if status == 'REOPENED' else 0)
            + (p['bonus_severity2'] if any(e['severity'] == 2 for e in recent30) else 0)
            - (p['penalty_clean_14d'] if not any(e['date'] > str(today-timedelta(days=14)) for e in failures) else 0))

class Grammar(Module):
    skill = 'grammar'

    def ingest(self, records):
        for record in records:
            tag, data, common = record['tag'], record['data'], record['common']
            if tag == 'EXERCISE':
                insert(self.db, 'exercises', {**common, **data})
                if data['module'] == 'grammar' and data['correct']/data['total'] >= self.cfg['grammar']['fixed_min_exercise_accuracy']:
                    for item in self._matches(data['code_or_topic']):
                        self._pass(item, 'exercise', common, ':' + str(item['id']))
                continue
            if tag == 'PASS':
                matches = self._matches(data['code_or_wrong'])
                if not matches:
                    raise ValueError('PASS chưa khớp mục lỗi đã lưu; nhập ERR trước hoặc sửa code_or_wrong.')
                if len(matches) > 1:
                    raise ValueError('PASS khớp nhiều mục. Dùng mã cụ thể hoặc cụm wrong duy nhất để tránh tính đúng nhầm.')
                self._pass(matches[0], data['source'], common)
                continue
            key = data['code'] if data['area'] in CODE_AREAS else normalize(data['wrong'])
            self.db.execute('''INSERT INTO error_items(area,key,code,display_wrong,display_correct,status,fail_count_total,first_seen,last_fail,level_first_seen)
                VALUES(?,?,?,?,?,'NEW',0,?,?,?) ON CONFLICT(area,key) DO UPDATE SET
                code=excluded.code,display_wrong=excluded.display_wrong,display_correct=excluded.display_correct''',
                (data['area'],key,data['code'],data['wrong'],data['correct'],common['date'],common['date'],common['level']))
            item_id = self.db.execute('SELECT id FROM error_items WHERE area=? AND key=?', (data['area'],key)).fetchone()[0]
            insert(self.db, 'errors', {**common, **data, 'item_id': item_id, 'result': 'fail'})

    def _matches(self, key, day=None):
        return [dict(r) for r in self.db.execute('''SELECT * FROM error_items WHERE (key=? OR key=?)
            AND EXISTS (SELECT 1 FROM errors WHERE item_id=error_items.id AND result='fail' AND date<=?)''',
            (key.upper(), normalize(key), str(self.today if day is None else day)))]

    def _pass(self, item, source, common, suffix=''):
        insert(self.db, 'errors', self._pass_record(item,source,common,suffix))

    def _pass_record(self, item, source, common, suffix=''):
        return {**common, 'line_hash': common['line_hash']+suffix, 'item_id':item['id'],
            'area':item['area'],'code':item['code'],'wrong':item['display_wrong'],'correct':item['display_correct'],
            'sentence':'','severity':1,'source':source,'result':'pass'}

    def _reconcile_exercises(self):
        for exercise in rows(self.db,'exercises'):
            if exercise['module'] != 'grammar':
                continue
            common = {k:exercise[k] for k in ('date','level','line_hash')}
            expected = {}
            if exercise['correct']/exercise['total'] >= self.cfg['grammar']['fixed_min_exercise_accuracy']:
                for item in self._matches(exercise['code_or_topic'],exercise['date']):
                    record = self._pass_record(item,'exercise',common,':'+str(item['id']))
                    expected[record['line_hash']] = record
            # Only hashes owned by this exercise are derived; standalone PASS stays intact.
            existing = {r['line_hash']:dict(r) for r in self.db.execute(
                "SELECT * FROM errors WHERE result='pass' AND source='exercise' AND line_hash LIKE ?",
                (exercise['line_hash']+':%',))}
            for digest, old in existing.items():
                if digest not in expected:
                    self.db.execute('DELETE FROM errors WHERE id=?',(old['id'],))
            for digest, record in expected.items():
                old = existing.get(digest)
                if old is None:
                    insert(self.db,'errors',record)
                elif any(old[k] != v for k,v in record.items()):
                    self.db.execute('UPDATE errors SET '+','.join(k+'=?' for k in record)+' WHERE id=?',
                                    tuple(record.values())+(old['id'],))

    def refresh(self):
        self._reconcile_exercises()
        for item in self.items():
            history = self.history(item['id'])
            status, reopened = lifecycle_details(history,self.today,self.cfg['grammar'],item['practicing_week'])
            fails = [e for e in history if e['result']=='fail']
            passes = [e for e in history if e['result']=='pass']
            if not fails:
                continue
            self.db.execute('''UPDATE error_items SET status=?,reopened_count=?,fail_count_total=?,first_seen=?,last_fail=?,last_pass=? WHERE id=?''',
                (status,reopened,len(fails),min(e['date'] for e in fails),max(e['date'] for e in fails),
                 max((e['date'] for e in passes),default=None),item['id']))
            self.db.execute('INSERT OR IGNORE INTO error_status_history(item_id,date,status) VALUES(?,?,?)',
                            (item['id'],str(self.today),status))

    def items(self):
        return [dict(r) for r in self.db.execute('''SELECT * FROM error_items WHERE EXISTS
            (SELECT 1 FROM errors WHERE item_id=error_items.id AND result='fail' AND date<=?)''',(str(self.today),))]

    def history(self, item_id):
        return [dict(r) for r in self.db.execute('SELECT * FROM errors WHERE item_id=? AND date<=? ORDER BY date,id',(item_id,str(self.today)))]

    def rankings(self):
        result = {'grammar':[], 'vocabulary':[]}
        for item in self.items():
            history = self.history(item['id'])
            state = lifecycle(history,self.today,self.cfg['grammar'])
            if state == 'FIXED':
                continue
            item['status'] = lifecycle(history,self.today,self.cfg['grammar'],item['practicing_week'])
            item['priority'] = priority(history,state,self.today,self.cfg['grammar'])
            item['fails_30d'] = sum(e['result']=='fail' and e['date']>str(self.today-timedelta(days=30)) for e in history)
            result['grammar' if item['area'] in CODE_AREAS else 'vocabulary'].append(item)
        for group in result:
            result[group].sort(key=lambda item: (-item['priority'],item['first_seen'],item['key']))
        return result

    def plan_items(self):
        ranked = self.rankings()
        return {'grammar':ranked['grammar'][:self.cfg['grammar']['weekly_top_n']],
                'vocabulary':ranked['vocabulary'][:self.cfg['limits']['vocab_error_top']]}

    def state(self):
        self.refresh()
        ranked = self.plan_items()
        body = 'Unresolved errors carry across levels.\n'
        for group, title in [('grammar','Grammar priorities'),('vocabulary','Lexical error priorities')]:
            body += f'## {title}\n'
            for item in ranked[group]:
                body += f'- {short(item["key"])} → {short(item["display_correct"])}: {item["status"]}, {item["fails_30d"]} fails/30d, priority={item["priority"]}.\n'
            if not ranked[group]:
                body += 'No unresolved errors.\n'
        return self.document(body)

    def eligibility(self):
        cfg = self.cfg['grammar']['promote']
        checks = []
        for offset in reversed(range(cfg['consecutive_weeks'])):
            end = self.today if offset==0 else week_start(self.today)-timedelta(days=7*(offset-1)+1)
            start = week_start(end)
            active = sum(lifecycle(self.history(i['id']),end,self.cfg['grammar']) in {'ACTIVE','REOPENED'}
                         for i in self.items() if i['area'] in CODE_AREAS and i['first_seen']<=str(end))
            exercises = [e for e in rows(self.db,'exercises',end,self.level) if e['module']=='grammar' and str(start)<=e['date']]
            accuracy = mean([e['correct']/e['total'] for e in exercises])
            passed = active<=cfg['max_active_items'] and accuracy is not None and accuracy>=cfg['min_exercise_accuracy']
            checks.append(condition(str(start),passed,f'{active} mục ACTIVE/REOPENED ≤ {cfg["max_active_items"]}; bài tập {fmt(accuracy,2)} ≥ {cfg["min_exercise_accuracy"]}'))
        return checks
