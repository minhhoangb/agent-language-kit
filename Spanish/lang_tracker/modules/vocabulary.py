"""Kho từ độc lập với lỗi từ vựng; hai lịch Leitner nhận ra/tự dùng."""
import json
from datetime import date, timedelta
from collections import Counter
from .base import Module, condition
from ..db import insert, rows
from ..utils import normalize, safe_path, week_start, short

class Vocabulary(Module):
    skill='vocabulary'

    def ingest(self, records):
        for record in records:
            data,common=record['data'],record['common']
            key=normalize(data['word'])
            if record['tag']=='VOCAB':
                existing=self.db.execute('SELECT * FROM vocab_bank WHERE word=?',(key,)).fetchone()
                if existing:
                    word_id=existing['id']
                else:
                    due=str(date.fromisoformat(common['date'])+timedelta(days=self.cfg['vocabulary']['leitner_intervals_days'][0]))
                    word_id=insert(self.db,'vocab_bank',{**common,**data,'word':key,'added_date':common['date'],
                        'due_recognize':due,'due_use':due})
                insert(self.db,'vocab_updates',{**common,'word_id':word_id,'payload':json.dumps(data,ensure_ascii=False)})
            else:
                word=self.db.execute('SELECT * FROM vocab_bank WHERE word=?',(key,)).fetchone()
                if not word or word['added_date']>common['date']:
                    raise ValueError('VTEST: từ chưa có trong kho vào ngày này. Nhập VOCAB trước.')
                insert(self.db,'vocab_reviews',{**common,'word_id':word['id'],'mode':data['mode'],'result':data['result']})

    def words(self, today=None):
        today=today or self.today
        return [dict(r) for r in self.db.execute('SELECT * FROM vocab_bank WHERE added_date<=? ORDER BY added_date,id',(str(today),))]

    def history(self, word):
        events=[]
        for table in ('vocab_reviews','vocab_resets'):
            events.extend(dict(r) for r in self.db.execute(f'SELECT *, ? AS kind FROM {table} WHERE word_id=?',
                                                         ('reset' if table=='vocab_resets' else 'review',word['id'])))
        order={r['line_hash']:r['id'] for r in self.db.execute('SELECT id,line_hash FROM inbox_records')}
        return sorted(events,key=lambda e:(e['date'],order.get(e['line_hash'],0),e['id']))

    def snapshot(self, word, today):
        intervals=self.cfg['vocabulary']['leitner_intervals_days']
        due=str(date.fromisoformat(word['added_date'])+timedelta(days=intervals[0]))
        state={'box_recognize':1,'box_use':1,'due_recognize':due,'due_use':due,'passes_total':0,'fails_total':0,'last_review':None}
        for event in self.history(word):
            if event['date']>str(today):
                break
            if event['kind']=='reset':
                state['box_use']=1
                state['due_use']=event['date']
                continue
            mode,result=event['mode'],event['result']
            box=min(len(intervals),state['box_'+mode]+1) if result=='pass' else 1
            state['box_'+mode]=box
            state['due_'+mode]=str(date.fromisoformat(event['date'])+timedelta(days=intervals[box-1]))
            state['passes_total' if result=='pass' else 'fails_total']+=1
            state['last_review']=event['date']
        return state

    def refresh(self):
        words={w['word']:w for w in [dict(r) for r in self.db.execute('SELECT * FROM vocab_bank')]}
        for error in self.db.execute("SELECT * FROM errors WHERE area IN ('vocab','collocation') AND result='fail'"):
            word=words.get(normalize(error['correct']))
            if word and error['date']>=word['added_date']:
                self.db.execute('INSERT OR IGNORE INTO vocab_resets(date,level,line_hash,word_id) VALUES(?,?,?,?)',
                    (error['date'],error['level'],error['line_hash'],word['id']))
        for word in words.values():
            updates=[dict(r) for r in self.db.execute('SELECT * FROM vocab_updates WHERE word_id=? ORDER BY date,id',(word['id'],))]
            if updates:
                first=updates[0]
                self.db.execute('UPDATE vocab_bank SET added_date=?,date=?,level=? WHERE id=?',
                                (first['date'],first['date'],first['level'],word['id']))
                word['added_date']=first['date']
                data=json.loads(updates[-1]['payload'])
                fields=('pos','meaning_vi','example','word_level','origin','grammar_info')
                self.db.execute('UPDATE vocab_bank SET '+','.join(k+'=?' for k in fields)+' WHERE id=?',
                                [data[k] for k in fields]+[word['id']])
            state=self.snapshot(word,self.today)
            self.db.execute('UPDATE vocab_bank SET '+','.join(k+'=?' for k in state)+' WHERE id=?',list(state.values())+[word['id']])

    def allowed(self, word):
        return self.cfg['level_scale'].index(word['word_level'])<=self.cfg['level_scale'].index(self.level)

    def plan_items(self):
        words=[w for w in self.words() if self.allowed(w)]
        due=[w for w in words if min(w['due_recognize'],w['due_use'])<=str(self.today)]
        new=[w for w in due if w['last_review'] is None]
        practiced=[w for w in due if w['last_review'] is not None]
        start=str(week_start(self.today))
        started=self.db.execute('''SELECT COUNT(*) FROM (SELECT word_id,MIN(date) AS first FROM vocab_reviews GROUP BY word_id) WHERE first BETWEEN ? AND ?''',(start,str(self.today))).fetchone()[0]
        room=max(0,self.cfg['vocabulary']['weekly_new_words_max']-started)
        due=practiced+new[:room]
        due.sort(key=lambda w:(min(w['due_recognize'],w['due_use']),-w['fails_total'],w['word']))
        return {'due':due,'new_room':room,'usable':sum(w['box_use']>=3 for w in words),
                'recognize_due':sum(w['due_recognize']<=str(self.today) for w in words),
                'use_due':sum(w['due_use']<=str(self.today) for w in words)}

    def state(self):
        plan=self.plan_items()
        words=[w for w in self.words() if self.allowed(w)]
        body=f'Due: recognize={plan["recognize_due"]}, use={plan["use_due"]}. New-word slots this week: {plan["new_room"]}.\n'
        body+=f'## Due words (up to {self.cfg["limits"]["vocab_due"]})\n'
        for w in plan['due'][:self.cfg['limits']['vocab_due']]:
            body+=f'- {short(w["word"],25)}: {short(w["meaning_vi"],35)}; R{w["box_recognize"]}/U{w["box_use"]}.\n'
        body+='Most forgotten: '+(', '.join(short(w['word'],25)+f' ({w["fails_total"]})' for w in sorted(words,key=lambda w:-w['fails_total'])[:5] if w['fails_total']) or 'none')+'.\n'
        for mode in ('recognize','use'):
            boxes=Counter(w['box_'+mode] for w in words)
            body+=mode+' boxes: '+', '.join(f'{i}:{boxes[i]}' for i in range(1,6))+'.\n'
        target=self.cfg['vocabulary']['promote_targets'].get(self.level,'C1: highest level')
        body+=f'Usable (use≥3): {plan["usable"]}/{target}. Above-level words are stored but excluded from reviews. Vietnamese glosses are original data.\n'
        return self.document(body)

    def eligibility(self):
        cfg=self.cfg['vocabulary']
        target=cfg['promote_targets'].get(self.level)
        if target is None:
            return [condition('Mức cao nhất',False,'C1 chưa có mức kế tiếp.')]
        checks=[]
        for offset in reversed(range(cfg['consecutive_weeks'])):
            end=self.today if offset==0 else week_start(self.today)-timedelta(days=7*(offset-1)+1)
            start=week_start(end)
            counts=[]
            for delta in range((end-start).days+1):
                day=start+timedelta(days=delta)
                counts.append(sum(self.snapshot(w,day)['box_use']>=3 for w in self.words(day) if self.allowed(w)))
            minimum=min(counts,default=0)
            checks.append(condition(str(start),minimum>=target,f'Ít nhất {minimum}/{target} từ dùng được mỗi ngày của tuần.'))
        return checks
