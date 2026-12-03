"""Bài đọc: độ khó, tốc độ và bốn loại câu hỏi."""
from .base import Module
from ..db import insert
from ..inbox import reading_scores
from ..utils import mean, fmt_ai, compact

KINDS = ('main', 'detail', 'infer', 'context')
LABELS = dict(main='ý chính', detail='chi tiết', infer='suy luận', context='từ trong ngữ cảnh')


def accuracy(row):
    total = sum(row[k + '_total'] for k in KINDS)
    return sum(row[k + '_ok'] for k in KINDS) / total if total else None


class TrackerModule(Module):
    name = 'reading'

    def ingest(self, rows):
        for row in rows:
            if row['tag'] != 'READ': continue
            f = row['fields']; unknown = [w.strip() for w in f[5].split(',') if w.strip()]
            if len(unknown) > int(f[2]): raise ValueError('Số từ lạ lớn hơn số từ bài đọc')
            values = dict(date=row['date'], level=self.level, text_level=f[1], title=f[0], words=int(f[2]), minutes=float(f[3]), unknown_count=len(unknown), unknown_words=f[5], wpm=int(f[2]) / float(f[3]), unknown_ratio=len(unknown) / int(f[2]), line_hash=row['line_hash'])
            for key, (ok, total) in reading_scores(f[4]).items():
                values[key + '_ok'] = ok; values[key + '_total'] = total
            insert(self.db, 'reading_log', values)

    def logs(self):
        return [dict(r) for r in self.db.execute('SELECT * FROM reading_log WHERE level=? AND date<=? ORDER BY date DESC,id DESC', (self.level, self.today.isoformat()))]

    def accuracies(self):
        logs = self.logs()[:self.cfg['reading']['recent_texts']]
        return {k: sum(r[k + '_ok'] for r in logs) / sum(r[k + '_total'] for r in logs) if sum(r[k + '_total'] for r in logs) else None for k in KINDS}

    def plan_items(self):
        accuracies = self.accuracies()
        measured = [k for k in KINDS if accuracies[k] is not None]
        target = min(measured, key=lambda k: accuracies[k]) if measured else 'main'
        return dict(target=target, count=self.cfg['reading']['weekly_texts'])

    def state(self):
        logs = self.logs(); recent = logs[:self.cfg['reading']['recent_texts']]
        ratio = mean([r['unknown_ratio'] for r in recent]); low, high = self.cfg['reading']['ok_unknown_word_ratio']
        fit = 'n/a' if ratio is None else 'too easy' if ratio < low else 'too hard' if ratio > high else 'appropriate'
        return '\n'.join([f'# Reading {self.level}', *[f'- {r["date"]} {compact(r["title"], 45)} ({r["text_level"]}): {accuracy(r):.0%}, {r["wpm"]:.0f} wpm' for r in logs[:3]],
            f'Accuracy, last {self.cfg["reading"]["recent_texts"]}: ' + ', '.join(k + '=' + (f'{v:.0%}' if v is not None else 'unscored') for k,v in self.accuracies().items()),
            f'Mean wpm={fmt_ai(mean([r["wpm"] for r in recent]))}; unknown words={fmt_ai(ratio * 100 if ratio is not None else None)}%: {fit}.',
            'Next target: ' + self.plan_items()['target'] + ' (main=main idea, detail=details, infer=inference, context=word meaning).',
            'Add unknown words only through VOCAB with Vietnamese meanings.']) + '\n'

    def eligibility(self):
        c = self.cfg['reading']; n = c['promote_consecutive_texts']; logs = self.logs()[:n]
        early = len(logs) == n and all(r['unknown_ratio'] < c['easy_unknown_ratio'] and accuracy(r) == 1 for r in logs)
        return [(f'{n} bài liên tiếp đạt độ chính xác và độ khó', len(logs) == n and all(accuracy(r) >= c['promote_min_accuracy'] and r['unknown_ratio'] <= c['ok_unknown_word_ratio'][1] for r in logs), f'{len(logs)}/{n} bài; ' + ', '.join(f'{accuracy(r):.0%}/từ lạ {r["unknown_ratio"]:.0%}' for r in logs)),
                ('Gợi ý lên sớm (tham khảo)', True, 'Có: các bài quá dễ và đúng 100%' if early else 'Chưa cần lên sớm')]
