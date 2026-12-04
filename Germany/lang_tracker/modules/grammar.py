"""Vòng đời và ưu tiên lỗi; không áp công thức này cho kỹ năng khác."""
from datetime import date, timedelta
import hashlib
from .base import Module
from ..db import insert
from ..utils import normalize, inside, week_start, short

CODE_AREAS = {'grammar','punctuation','cohesion','style'}


def lifecycle(events, today, config):
    """Phát lại lịch sử để cả dữ liệu nhập bù cũng cho kết quả nhất quán."""
    cfg = config['grammar']
    history = sorted([dict(e) for e in events if e['date'] <= today.isoformat()],key=lambda e:(e['date'],e.get('id',0)))
    status, reopened, fails, passes, last_fail = 'NEW', 0, [], [], None

    def fixed_at(day):
        if last_fail is None or (day-last_fail).days < cfg['fixed_after_weeks_clean']*7:
            return False
        accepted = []
        for p in passes:
            if p > last_fail and (not accepted or (p-accepted[-1]).days >= cfg['pass_spacing_days']):
                accepted.append(p)
        return len(accepted) >= cfg['fixed_min_passes']

    for e in history:
        day = date.fromisoformat(e['date'])
        if fixed_at(day):
            status = 'FIXED'
        if e['result'] == 'fail':
            was_fixed = status == 'FIXED'
            fails.append(e)
            last_fail, passes = day, []
            if was_fixed:
                reopened += 1
                status = 'REOPENED'
            elif status != 'REOPENED':
                status = 'ACTIVE' if len(fails) >= cfg['active_after_fails'] else 'NEW'
        else:
            passes.append(day)
    if fixed_at(today):
        status = 'FIXED'
    return dict(status=status,reopened_count=reopened,fail_count_total=len(fails),
                last_fail=last_fail.isoformat() if last_fail else None,
                last_pass=max((e['date'] for e in history if e['result']=='pass'),default=None))


def priority(events, status, today, config):
    cfg = config['grammar']
    fails = [e for e in events if e['result']=='fail' and e['date'] <= today.isoformat()]
    recent = lambda days: [e for e in fails if 0 <= (today-date.fromisoformat(e['date'])).days < days]
    weights = cfg['priority']
    return (len(recent(cfg['fail_window_days']))*weights['w_fail_30d']
            +len(recent(cfg['recent_fail_days']))*weights['w_fail_7d']
            +(weights['bonus_reopened'] if status=='REOPENED' else 0)
            +(weights['bonus_severity2'] if any(e['severity']==2 for e in recent(cfg['fail_window_days'])) else 0)
            -(weights['penalty_clean_14d'] if not recent(cfg['clean_penalty_days']) else 0))


class Grammar(Module):
    skill = 'grammar'

    def ingest(self, rows):
        for row in rows:
            if 'module' in row:
                insert(self.con,'exercises',row)
                cfg = self.config['grammar']
                if row['module']=='grammar' and row['correct']/row['total'] >= cfg['fixed_min_exercise_accuracy']:
                    self._pass(row,row['code_or_topic'],'exercise',allow_missing=True)
            elif 'target' in row:
                self._pass(row,row['target'],row['source'])
            else:
                insert(self.con,'errors',row)

    def _pass(self, row, target, source, allow_missing=False):
        record = self._pass_record(row,target,source,allow_missing)
        if record:
            insert(self.con,'errors',record)

    def _pass_record(self, row, target, source, allow_missing=False):
        matches = self.con.execute('SELECT * FROM errors WHERE result="fail" AND date<=? AND (code=? OR key=? OR lower(wrong)=?) ORDER BY date DESC,id DESC',
                                   (row['date'],target.upper(),normalize(target),normalize(target))).fetchall()
        distinct = {(m['area'],m['key']):dict(m) for m in matches}
        if not distinct:
            if allow_missing:
                return
            raise ValueError('PASS chưa có mục lỗi tương ứng trước ngày này; kiểm tra mã/cụm sai.')
        if len(distinct) != 1:
            raise ValueError('PASS khớp nhiều mục lỗi; hãy dùng cụm sai cụ thể.')
        item = next(iter(distinct.values()))
        record = {k:item[k] for k in ('area','key','code','wrong','correct','sentence','severity')}
        record.update({k:row[k] for k in ('date','level','line_hash')})
        record.update(result='pass',source=source)
        if allow_missing:
            record['line_hash'] = hashlib.sha256((row['line_hash']+'pass').encode()).hexdigest()
        return record

    def _reconcile_exercises(self):
        for exercise in self.con.execute('SELECT * FROM exercises WHERE module="grammar" ORDER BY date,id').fetchall():
            digest = hashlib.sha256((exercise['line_hash']+'pass').encode()).hexdigest()
            record = None
            if exercise['correct']/exercise['total'] >= self.config['grammar']['fixed_min_exercise_accuracy']:
                try:
                    record = self._pass_record(exercise,exercise['code_or_topic'],'exercise',allow_missing=True)
                except ValueError:
                    # Backdated failures can make a previously unique target ambiguous.
                    pass
            old = self.con.execute('SELECT * FROM errors WHERE line_hash=?',(digest,)).fetchone()
            if record is None:
                if old:
                    self.con.execute('DELETE FROM errors WHERE id=?',(old['id'],))
            elif not old:
                insert(self.con,'errors',record)
            elif any(old[k] != v for k,v in record.items()):
                self.con.execute('UPDATE errors SET '+','.join(k+'=?' for k in record)+' WHERE id=?',
                                 tuple(record.values())+(old['id'],))

    def refresh(self):
        self._reconcile_exercises()
        groups = {}
        for event in self.rows('errors',False)[::-1]:
            groups.setdefault((event['area'],event['key']),[]).append(event)
        for (area,key),events in groups.items():
            fails = [e for e in events if e['result']=='fail']
            if not fails:
                continue
            first,last = fails[0],fails[-1]
            result = lifecycle(events,self.today,self.config)
            old = self.con.execute('SELECT * FROM error_items WHERE area=? AND key=?',(area,key)).fetchone()
            if old and old['practicing_week'] == week_start(self.today).isoformat() and result['status'] in ('ACTIVE','REOPENED'):
                result['status'] = 'PRACTICING'
            values = dict(area=area,key=key,code=last['code'],display_wrong=last['wrong'],display_correct=last['correct'],
                          first_seen=first['date'],date=first['date'],level=first['level'],level_first_seen=first['level'],**result)
            if old:
                self.con.execute('UPDATE error_items SET '+','.join(k+'=?' for k in values)+' WHERE id=?',tuple(values.values())+(old['id'],))
                item_id = old['id']
            else:
                item_id = insert(self.con,'error_items',values)
            if not old or old['status'] != result['status']:
                insert(self.con,'error_state_history',dict(date=self.today.isoformat(),item_id=item_id,status=result['status']))

    def rankings(self):
        output = {'grammar':[],'vocabulary':[]}
        for item in self.con.execute('SELECT * FROM error_items'):
            item = dict(item)
            events = [dict(e) for e in self.con.execute('SELECT * FROM errors WHERE area=? AND key=?',(item['area'],item['key']))]
            result = lifecycle(events,self.today,self.config)
            if result['status'] == 'FIXED':
                continue
            item['priority'] = priority(events,result['status'],self.today,self.config)
            item['fails_30d'] = sum(e['result']=='fail' and 0 <= (self.today-date.fromisoformat(e['date'])).days < self.config['grammar']['fail_window_days'] for e in events)
            item['base_status'] = result['status']
            output['grammar' if item['area'] in CODE_AREAS else 'vocabulary'].append(item)
        for items in output.values():
            items.sort(key=lambda x:(-x['priority'],x['key']))
        return output

    def state(self):
        ranked = self.rankings()
        lines = ['Separate priority lists; unresolved errors carry across levels.']
        for key,title,n in [('grammar','Grammar',self.config['grammar']['weekly_top_n']),('vocabulary','Lexical errors',self.config['grammar']['weekly_vocab_top_n'])]:
            lines.append(title+':')
            lines += [f'- {short(x["key"],8)}: {x["fails_30d"]} fails/30d; {x["status"]}; priority {x["priority"]}' for x in ranked[key][:n]] or ['- None.']
        return '\n'.join(lines)

    def plan_items(self):
        ranked = self.rankings()
        return dict(grammar=ranked['grammar'][:self.config['grammar']['weekly_top_n']],
                    vocabulary=ranked['vocabulary'][:self.config['grammar']['weekly_vocab_top_n']])

    def eligibility(self):
        cfg = self.config['grammar']['promote']
        # Mỗi tuần phải có bài tập thật, không suy diễn tuần trống là đã đạt.
        conditions = []
        events = self.rows('errors',False)
        exercises = [x for x in self.rows('exercises') if x['module']=='grammar']
        for offset in range(cfg['consecutive_weeks']):
            end = self.today if offset==0 else week_start(self.today)-timedelta(days=(offset-1)*7+1)
            start = week_start(end)
            active = 0
            for item in self.con.execute('SELECT area,key FROM error_items'):
                history = [e for e in events if e['area']==item['area'] and e['key']==item['key']]
                if lifecycle(history,end,self.config)['status'] in ('ACTIVE','REOPENED'):
                    active += 1
            week = [x for x in exercises if start.isoformat() <= x['date'] <= end.isoformat()]
            accuracy = sum(x['correct'] for x in week)/sum(x['total'] for x in week) if week else 0
            ok = active <= cfg['max_active_items'] and bool(week) and accuracy >= cfg['min_exercise_accuracy']
            conditions.append((f'Tuần {start.isocalendar().week}',ok,f'{active} mục đang lỗi (tối đa {cfg["max_active_items"]}), bài tập {accuracy:.0%} / cần {cfg["min_exercise_accuracy"]:.0%}; {len(week)} bài'))
        return conditions
