"""Kho từ và hai lịch Leitner độc lập; tách khỏi bảng lỗi từ vựng."""
from datetime import date, timedelta
import json
from .base import Module
from ..db import insert
from ..utils import LEVELS, normalize, compact, week_start


class TrackerModule(Module):
    name = 'vocabulary'

    def ingest(self, rows):
        for row in rows:
            f = row['fields']; day = row['date']
            if row['tag'] == 'VOCAB':
                word = normalize(f[0])
                exists = self.db.execute('SELECT * FROM vocab_bank WHERE word=?', (word,)).fetchone()
                if exists:
                    # Giữ lịch ôn; nội dung gốc và các lần nhập vẫn nằm trong sổ inbox.
                    self.db.execute('UPDATE vocab_bank SET pos=?,meaning_vi=?,example=?,word_level=?,origin=? WHERE id=?', (f[1], f[2], f[3], f[4], f[5], exists['id']))
                else:
                    due = (date.fromisoformat(day) + timedelta(days=self.cfg['vocabulary']['leitner_intervals_days'][0])).isoformat()
                    insert(self.db, 'vocab_bank', dict(date=day, level=self.level, word=word, pos=f[1], meaning_vi=f[2], example=f[3], word_level=f[4], origin=f[5], added_date=day, box_recognize=1, box_use=1, due_recognize=due, due_use=due, line_hash=row['line_hash']))
            elif row['tag'] == 'VTEST':
                word = self.db.execute('SELECT * FROM vocab_bank WHERE word=? AND added_date<=?', (normalize(f[0]), day)).fetchone()
                if not word: raise ValueError('Từ chưa có ở ngày này; thêm VOCAB trước: ' + f[0])
                insert(self.db, 'vocab_reviews', dict(date=day, level=self.level, word_id=word['id'], mode=f[1], result=f[2], line_hash=row['line_hash']))

    def snapshot(self, word, end, update=False):
        intervals = self.cfg['vocabulary']['leitner_intervals_days']
        state = dict(box_recognize=1, box_use=1, due_recognize=(date.fromisoformat(word['added_date']) + timedelta(days=intervals[0])).isoformat(), passes_total=0, fails_total=0, last_review=None)
        state['due_use'] = state['due_recognize']
        events = [dict(r) for r in self.db.execute('SELECT r.*,i.id AS sequence FROM vocab_reviews r LEFT JOIN inbox_records i ON i.line_hash=r.line_hash WHERE word_id=? AND r.date<=?', (word['id'], end.isoformat()))]
        resets = self.db.execute("SELECT e.*,i.id AS sequence FROM errors e LEFT JOIN inbox_records i ON i.line_hash=e.line_hash WHERE e.area IN ('vocab','collocation') AND result='fail' AND e.date BETWEEN ? AND ?", (word['added_date'], end.isoformat())).fetchall()
        events += [dict(r, mode='use', result='reset') for r in resets if normalize(r['correct']) == word['word']]
        events.sort(key=lambda r: (r['date'], r['sequence'] or 10**12))
        for e in events:
            key = 'box_' + e['mode']; due = 'due_' + e['mode']
            state[key] = min(len(intervals), state[key] + 1) if e['result'] == 'pass' else 1
            days = 0 if e['result'] == 'reset' else intervals[state[key] - 1]
            state[due] = (date.fromisoformat(e['date']) + timedelta(days=days)).isoformat()
            if e['result'] != 'reset':
                state['last_review'] = e['date']
                state['passes_total' if e['result'] == 'pass' else 'fails_total'] += 1
                if update:
                    self.db.execute('UPDATE vocab_reviews SET box_after=?,due_after=? WHERE id=?', (state[key], state[due], e['id']))
        return state

    def refresh(self):
        for word in self.db.execute('SELECT * FROM vocab_bank').fetchall():
            state = self.snapshot(word, self.today, update=True)
            self.db.execute('UPDATE vocab_bank SET ' + ','.join(k + '=?' for k in state) + ' WHERE id=?', (*state.values(), word['id']))

    def usable(self, end):
        # Mức từ có thể được sửa sau này; dùng mô tả đúng tại mốc đang xét.
        historical_levels = {}
        for record in self.db.execute("SELECT payload FROM inbox_records WHERE tag='VOCAB' AND date<=? ORDER BY date,id", (end.isoformat(),)):
            fields = json.loads(record['payload'])
            historical_levels[normalize(fields[0])] = fields[4]
        return sum(self.snapshot(w, end)['box_use'] >= self.cfg['vocabulary']['usable_box'] for w in self.db.execute('SELECT * FROM vocab_bank WHERE added_date<=?', (end.isoformat(),)) if LEVELS.index(historical_levels.get(w['word'], w['word_level'])) <= LEVELS.index(self.level))

    def plan_items(self):
        start = week_start(self.today, self.cfg).isoformat()
        words = [dict(w) for w in self.db.execute('SELECT * FROM vocab_bank WHERE added_date<=? ORDER BY added_date,id', (self.today.isoformat(),)) if LEVELS.index(w['word_level']) <= LEVELS.index(self.level)]
        old = [w for w in words if w['added_date'] < start]
        new = [w for w in words if w['added_date'] >= start][:self.cfg['vocabulary']['weekly_new_words_max']]
        due = [w for w in old + new if min(w['due_recognize'], w['due_use']) <= self.today.isoformat()]
        due.sort(key=lambda w: (min(w['due_recognize'], w['due_use']), -w['fails_total'], w['word']))
        return dict(due=due, new=new, usable=self.usable(self.today))

    def state(self):
        items = self.plan_items(); due = items['due']; limit = self.cfg['vocabulary']['state_due_limit']
        counts = {mode: sum(w['due_' + mode] <= self.today.isoformat() for w in due) for mode in ('recognize', 'use')}
        target = self.cfg['vocabulary']['promote_targets'].get(self.level, 'C1 maximum')
        forgotten = self.db.execute('SELECT word,fails_total FROM vocab_bank WHERE added_date<=? AND fails_total>0 ORDER BY fails_total DESC LIMIT 5', (self.today.isoformat(),)).fetchall()
        boxes = []
        for mode in ('recognize', 'use'):
            boxes.append(mode + ': ' + ','.join(f'{box}={self.db.execute("SELECT COUNT(*) FROM vocab_bank WHERE box_" + mode + "=? AND added_date<=?", (box, self.today.isoformat())).fetchone()[0]}' for box in range(1, 6)))
        return '\n'.join([f'# Vocabulary {self.level}', f'Due today: recognize={counts["recognize"]}, use={counts["use"]} (level/new-word limits applied).',
            'Review (Vietnamese meanings): ' + ('; '.join(compact(w['word'], 25) + ': ' + compact(w['meaning_vi'], 25) for w in due[:limit]) or 'none'),
            'Most forgotten: ' + (', '.join(compact(w['word'], 25) + f' ({w["fails_total"]})' for w in forgotten) or 'none'),
            *boxes, f'Usable (use box ≥ {self.cfg["vocabulary"]["usable_box"]}): {items["usable"]}/{target}.', f'New words/week: {len(items["new"])}/{self.cfg["vocabulary"]["weekly_new_words_max"]}.']) + '\n'

    def eligibility(self):
        config = self.cfg['vocabulary']; target = config['promote_targets'].get(self.level)
        end = week_start(self.today, self.cfg) - timedelta(days=1)
        result = []
        for i in range(config['consecutive_weeks']):
            day = end - timedelta(weeks=i); usable = self.usable(day)
            result.append((f'Từ dùng được đến {day}', target is not None and usable >= target, f'{usable}/{target if target is not None else "C1 tối đa"}'))
        return result
