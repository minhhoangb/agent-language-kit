"""Kho từ với hai lịch Leitner độc lập."""
from datetime import date, timedelta
from .base import Module
from ..db import insert
from ..utils import short, week_start


def preview(value, words, chars):
    text = short(value, words)
    return text if len(text) <= chars else text[:chars - 1] + '…'


class Vocabulary(Module):
    skill = 'vocabulary'

    def ingest(self, rows):
        for row in rows:
            if 'mode' in row:
                word = self.con.execute('SELECT * FROM vocab_bank WHERE word=?',(row['word'],)).fetchone()
                if not word:
                    raise ValueError('VTEST: chưa có từ trong kho; thêm VOCAB trước.')
                if row['date'] < word['added_date']:
                    raise ValueError('Ngày VTEST trước ngày thêm từ; kiểm tra @date.')
                review = dict(row)
                review.pop('word')
                review['word_id'] = word['id']
                insert(self.con,'vocab_reviews',review)
            else:
                pos = row['pos'].lower()
                if pos in ('noun','n','danh từ','nomen','substantiv'):
                    if not row['grammar_info']:
                        print('Cảnh báo: danh từ thiếu grammar_info (mạo từ và số nhiều): '+row['display_word'])
                    if not row['word'].startswith(('der ','die ','das ')):
                        print('Cảnh báo: danh từ chưa kèm der/die/das: '+row['display_word'])
                existing = self.con.execute('SELECT id FROM vocab_bank WHERE word=?',(row['word'],)).fetchone()
                if existing:
                    fields = ('display_word','pos','meaning_vi','example','word_level','origin','grammar_info')
                    self.con.execute('UPDATE vocab_bank SET '+','.join(k+'=?' for k in fields)+' WHERE id=?',tuple(row[k] for k in fields)+(existing['id'],))
                else:
                    row = dict(row,added_date=row['date'])
                    due = (date.fromisoformat(row['date'])+timedelta(days=self.config['vocabulary']['leitner_intervals_days'][0])).isoformat()
                    insert(self.con,'vocab_bank',row | dict(due_recognize=due,due_use=due))

    def snapshot(self,word,day):
        cfg = self.config['vocabulary']
        due = (date.fromisoformat(word['added_date'])+timedelta(days=cfg['leitner_intervals_days'][0])).isoformat()
        result = dict(box_recognize=1,box_use=1,due_recognize=due,due_use=due,passes_total=0,fails_total=0,last_review=None)
        reviews = self.con.execute('SELECT * FROM vocab_reviews WHERE word_id=? AND date<=? ORDER BY date,id',(word['id'],day.isoformat()))
        for review in reviews:
            mode = review['mode']
            box = min(len(cfg['leitner_intervals_days']),result['box_'+mode]+1) if review['result']=='pass' else 1
            result['box_'+mode] = box
            # Liên thông lỗi Writing đến hạn ngay hôm sai, VTEST fail đến hạn ngày kế.
            reset = review['line_hash'].endswith(':writing-reset')
            result['due_'+mode] = (date.fromisoformat(review['date'])+timedelta(days=0 if reset else cfg['leitner_intervals_days'][box-1])).isoformat()
            result['passes_total' if review['result']=='pass' else 'fails_total'] += 1
            result['last_review'] = review['date']
        return result

    def refresh(self):
        for word in self.rows('vocab_bank',False):
            snap = self.snapshot(word,self.today)
            self.con.execute('UPDATE vocab_bank SET '+','.join(k+'=?' for k in snap)+' WHERE id=?',tuple(snap.values())+(word['id'],))

    def plan_items(self):
        cfg = self.config['vocabulary']
        scale = self.config['level_scale']
        words = [w for w in self.rows('vocab_bank',False) if scale.index(w['word_level']) <= scale.index(self.level)]
        words.sort(key=lambda w:(min(w['due_recognize'],w['due_use']),-w['fails_total'],w['word']))
        start = week_start(self.today).isoformat()
        old, new = [w for w in words if w['added_date']<start], [w for w in words if w['added_date']>=start]
        # Giới hạn chọn từ mới của tuần, không từ chối việc lưu từ vào kho.
        chosen = old + sorted(new,key=lambda w:(w['added_date'],w['id']))[:cfg['weekly_new_words_max']]
        due = {mode:[w for w in chosen if w['due_'+mode] <= self.today.isoformat()] for mode in ('recognize','use')}
        return dict(due=due,usable=sum(w['box_use']>=cfg['usable_box'] for w in words),
                    boxes={mode:[sum(w['box_'+mode]==box for w in words) for box in range(1,6)] for mode in ('recognize','use')},
                    forgotten=sorted(words,key=lambda w:-w['fails_total'])[:cfg['forgotten_top_n']])

    def state(self):
        plan = self.plan_items()
        cfg = self.config['vocabulary']
        lines = [f'Due: recognize {len(plan["due"]["recognize"])}; use {len(plan["due"]["use"])}.']
        union = {w['id']:w for mode in plan['due'].values() for w in mode}
        lines += [f'- {preview(w["display_word"],3,25)}: {preview(w["meaning_vi"],4,35)}' for w in list(union.values())[:cfg['due_top_n']]]
        lines += ['Most forgotten: '+('; '.join(preview(w['display_word'],3,25)+f'({w["fails_total"]})' for w in plan['forgotten'] if w['fails_total']) or 'none'),
                  'Boxes 1→5: '+'; '.join(mode+':'+','.join(map(str,counts)) for mode,counts in plan['boxes'].items()),
                  f'Usable: {plan["usable"]}/{cfg["promote_targets"].get(self.level,"C1: highest level")}.',
                  f'Max {cfg["weekly_new_words_max"]} new words/week. Learn nouns with gender and plural.']
        return '\n'.join(lines)

    def eligibility(self):
        cfg = self.config['vocabulary']
        target = cfg['promote_targets'].get(self.level)
        if target is None:
            return [('Mức kế tiếp',False,'Đang ở C1')]
        result = []
        for offset in range(cfg['consecutive_weeks']):
            end = self.today-timedelta(days=offset*7)
            words = [w for w in self.rows('vocab_bank',False) if w['added_date']<=end.isoformat() and self.config['level_scale'].index(w['word_level'])<=self.config['level_scale'].index(self.level)]
            count = sum(self.snapshot(w,end)['box_use']>=cfg['usable_box'] for w in words)
            result.append((f'Từ dùng được đến {end}',count>=target,f'{count}/{target}'))
        return result
