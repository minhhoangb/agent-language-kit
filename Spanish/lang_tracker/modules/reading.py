"""Bài đọc: điểm theo loại câu hỏi, tốc độ và độ vừa sức."""
from .base import Module, condition
from ..db import insert, rows
from ..utils import mean, fmt, fmt_ai, short

QUESTIONS=('main','detail','infer','context')

class Reading(Module):
    skill='reading'

    def ingest(self, records):
        for record in records:
            data,common=record['data'],record['common']
            values={k:v for k,v in data.items() if k not in {'questions','unknown_words'}}
            for kind in QUESTIONS:
                ok,total=data['questions'].get(kind,(0,0))
                values[kind+'_ok'],values[kind+'_total']=ok,total
            count=len(data['unknown_words'])
            values.update(unknown_count=count,unknown_words=', '.join(data['unknown_words']),
                          wpm=data['words']/data['minutes'],unknown_ratio=count/data['words'])
            insert(self.db,'reading_log',{**common,**values})

    def logs(self):
        return rows(self.db,'reading_log',self.today,self.level)

    def statistics(self, logs=None):
        logs=self.logs()[-self.cfg['limits']['recent_window']:] if logs is None else logs
        accuracy={}
        for kind in QUESTIONS:
            total=sum(r[kind+'_total'] for r in logs)
            accuracy[kind]=sum(r[kind+'_ok'] for r in logs)/total if total else None
        unknown=mean([r['unknown_ratio'] for r in logs])
        low,high=self.cfg['reading']['ok_unknown_word_ratio']
        fit='chưa có dữ liệu' if unknown is None else 'quá dễ' if unknown<low else 'quá khó' if unknown>high else 'vừa sức'
        return {'accuracy':accuracy,'wpm':mean([r['wpm'] for r in logs]),'unknown_ratio':unknown,'fit':fit}

    def plan_items(self):
        accuracy=self.statistics()['accuracy']
        scored=[k for k in QUESTIONS if accuracy[k] is not None]
        question=min(scored,key=lambda k:accuracy[k]) if scored else 'main'
        return {'question':question,'texts':self.cfg['reading']['weekly_texts']}

    def state(self):
        fmt=fmt_ai
        stats=self.statistics()
        body='## Next text\nTarget question type: '+self.plan_items()['question']+'.\n'
        for row in self.logs()[-self.cfg['limits']['state_recent']:]:
            total=sum(row[k+'_total'] for k in QUESTIONS)
            ok=sum(row[k+'_ok'] for k in QUESTIONS)
            body+=f'- {row["date"]}: {short(row["title"],50)} ({row["text_level"]}), correct {ok}/{total}; {fmt(row["wpm"])} wpm.\n'
        body+='Accuracy, last 5: '+', '.join(k+'='+fmt(v,2) for k,v in stats['accuracy'].items())+'.\n'
        fit={'chưa có dữ liệu':'no data','quá dễ':'too easy','quá khó':'too hard','vừa sức':'suitable'}[stats['fit']]
        body+=f'Mean pace={fmt(stats["wpm"])} wpm; unknown ratio={fmt(stats["unknown_ratio"],3)} — {fit}.\n'
        body+='Suggest VOCAB records with Vietnamese meanings and examples; never auto-add unknown words without meanings.\n'
        cfg=self.cfg['reading']
        recent=self.logs()[-cfg['promote_consecutive_texts']:]
        if len(recent)>=cfg['promote_consecutive_texts'] and all(r['unknown_ratio']<cfg['easy_unknown_ratio'] and sum(r[k+'_ok'] for k in QUESTIONS)==sum(r[k+'_total'] for k in QUESTIONS) for r in recent):
            body+='Suggest an early level test: recent texts were too easy with 100% accuracy.\n'
        return self.document(body)

    def eligibility(self):
        cfg=self.cfg['reading']
        window=cfg['promote_consecutive_texts']
        recent=self.logs()[-window:]
        checks=[condition('Số bài liên tiếp',len(recent)>=window,f'{len(recent)}/{window}')]
        for row in recent:
            accuracy=sum(row[k+'_ok'] for k in QUESTIONS)/sum(row[k+'_total'] for k in QUESTIONS)
            checks.append(condition(row['title'],accuracy>=cfg['promote_min_accuracy'] and row['unknown_ratio']<=cfg['ok_unknown_word_ratio'][1],
                f'Đúng {accuracy:.0%} ≥ {cfg["promote_min_accuracy"]:.0%}; từ lạ {row["unknown_ratio"]:.1%} ≤ {cfg["ok_unknown_word_ratio"][1]:.0%}.'))
        return checks
