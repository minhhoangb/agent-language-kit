from contextlib import closing
from datetime import date


def test_ai_materials_and_states_are_english_human_output_is_vietnamese(tmp_path):
    from lang_tracker.cli import initialize
    from lang_tracker.config import load_config
    from lang_tracker.db import connect
    from lang_tracker.modules import classes
    from lang_tracker.reports import plan,report,status
    root=tmp_path/'Germany'
    initialize(root)
    for skill in ('writing','grammar','vocabulary','reading','listening','speaking'):
        prompt=(root/'prompts'/f'{skill}.md').read_text(encoding='utf-8')
        assert 'Vietnamese' in prompt and 'de-DE' in prompt
        assert 'Người học' not in prompt and 'Trợ lý' not in prompt
    cfg=load_config(root)
    today=date(2026,11,28)
    with closing(connect(root)) as con:
        for cls in classes().values():
            state=cls(con,cfg,today).save_state()
            assert len(state.split())<350
            assert 'chưa' not in state and 'buổi' not in state and 'ngày' not in state
        human=plan(con,cfg,today)
        ai=(root/'progress/plan-2026-W48-ai.md').read_text(encoding='utf-8')
        assert 'Kế hoạch tuần' in human and '3 câu' in human
        assert 'Weekly plan' in ai and '3 sentences' in ai and '60 min/day' in ai
        assert 'Mức:' in status(con,cfg,today)
        assert 'Báo cáo' in report(con,cfg,today,'2026-11')


def test_english_state_preserves_original_learner_content(tmp_path):
    from lang_tracker.cli import initialize
    from lang_tracker.inbox import ingest
    from lang_tracker.config import load_config
    from lang_tracker.db import connect
    from lang_tracker.modules import classes
    root=tmp_path/'Germany'
    initialize(root)
    (root/'inbox.txt').write_text('VOCAB | der Tisch | noun | cái bàn | Der Tisch ist groß. | A1 | reading | der Tisch, pl. Tische\nISSUE | logic | Ý cần có ví dụ | open\n',encoding='utf-8')
    ingest(root,date(2026,11,27))
    with closing(connect(root)) as con:
        cfg=load_config(root)
        text=classes()['vocabulary'](con,cfg,date(2026,11,28)).save_state()
        assert 'Due:' in text and 'cái bàn' in text and 'der Tisch' in text
        text=classes()['writing'](con,cfg,date(2026,11,28)).save_state()
        assert 'Open issues:' in text and 'Ý cần có ví dụ' in text
        assert con.execute('select text from writing_issues').fetchone()[0]=='Ý cần có ví dụ'
