"""Đọc: độ chính xác từng dạng câu hỏi và mức từ lạ."""
from .base import Module
from ..db import insert
from ..utils import mean, number, short

KINDS = ('main','detail','infer','context')


def accuracy(row):
    total = sum(row[k+'_total'] for k in KINDS)
    return sum(row[k+'_ok'] for k in KINDS)/total if total else 0


class Reading(Module):
    skill = 'reading'

    def ingest(self,rows):
        for row in rows:
            insert(self.con,'reading_log',row)

    def metrics(self):
        recent = self.rows('reading_log')[:self.config['analysis']['recent_sessions']]
        scores = {}
        for kind in KINDS:
            total = sum(r[kind+'_total'] for r in recent)
            scores[kind] = sum(r[kind+'_ok'] for r in recent)/total if total else None
        return dict(accuracy=scores,wpm=mean([r['wpm'] for r in recent]),unknown_ratio=mean([r['unknown_ratio'] for r in recent]))

    def plan_items(self):
        scores = self.metrics()['accuracy']
        tested = [k for k in KINDS if scores[k] is not None]
        return dict(focus=min(tested,key=lambda k:scores[k]) if tested else 'main',texts=self.config['reading']['weekly_texts'])

    def state(self):
        from ..utils import ai_number as number
        metrics = self.metrics()
        ratio = metrics['unknown_ratio']
        lo,hi = self.config['reading']['ok_unknown_word_ratio']
        fit = 'insufficient data' if ratio is None else 'too easy' if ratio<lo else 'too hard' if ratio>hi else 'suitable'
        lines = ['Recent texts:']
        lines += [f'- {r["date"]}: {short(r["title"],8)} ({r["text_level"]}); accuracy {accuracy(r):.0%}, {r["wpm"]:.0f}wpm, unknown {r["unknown_ratio"]:.1%}' for r in self.rows('reading_log')[:self.config['analysis']['recent_display']]]
        lines += [f'Accuracy/{self.config["analysis"]["recent_sessions"]} texts: '+', '.join(k+':'+('n/a' if v is None else f'{v:.0%}') for k,v in metrics['accuracy'].items()),
                  f'Mean speed {number(metrics["wpm"])}wpm; unknown {"n/a" if ratio is None else f"{ratio:.1%}"} ({fit}); suitable range {lo:.0%}–{hi:.0%}.',
                  'Next question focus: '+self.plan_items()['focus']+'.',
                  'Add unknown words only through VOCAB with a Vietnamese meaning.']
        recent=self.rows('reading_log')[:self.config['reading']['promote_consecutive_texts']]
        if len(recent)==self.config['reading']['promote_consecutive_texts'] and all(accuracy(r)==1 and r['unknown_ratio']<self.config['reading']['easy_unknown_ratio'] for r in recent):
            lines.append('Consider an early level test; recent texts are too easy.')
        return '\n'.join(lines)

    def eligibility(self):
        cfg=self.config['reading']
        recent=self.rows('reading_log')[:cfg['promote_consecutive_texts']]
        return [('Số bài liên tiếp',len(recent)==cfg['promote_consecutive_texts'],f'{len(recent)}/{cfg["promote_consecutive_texts"]}'),
                ('Đúng và vừa sức',bool(recent) and all(accuracy(r)>=cfg['promote_min_accuracy'] and r['unknown_ratio']<=cfg['ok_unknown_word_ratio'][1] and r['text_level']==self.level for r in recent),
                 '; '.join(f'{accuracy(r):.0%}/lạ {r["unknown_ratio"]:.1%}' for r in recent) or 'chưa có bài')]
