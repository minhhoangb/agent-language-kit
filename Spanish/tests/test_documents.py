from pathlib import Path

def test_prompts_rubrics_and_exact_spanish_content(app):
    from lang_tracker.config import TEMPLATES
    cfg,db=app
    root=cfg['_root']
    for skill in ('writing','grammar','vocabulary','reading','listening','speaking','common_rules'):
        text=(root/f'prompts/{skill}.md').read_text(encoding='utf-8')
        assert 'Vietnamese' in text and 'es-419' in text
        assert 'English intermediary' in text
        assert '```' in text and '3–5' in text
    spanish=(root/'reference/rubrics/writing_spanish.md').read_text(encoding='utf-8')
    assert spanish==(TEMPLATES/'writing_spanish.md').read_text(encoding='utf-8')
    rubric=(root/'reference/rubrics/writing.md').read_text(encoding='utf-8')
    assert 'Bảng mã lỗi' in (root/'reference/error_codes_vi.md').read_text(encoding='utf-8')
    for dim in ('grammar','vocabulary','naturalness','clarity','logic','cohesion'):
        assert dim in rubric
    writing=(root/'prompts/writing.md').read_text(encoding='utf-8')
    assert spanish in writing and 'ISSUE |' in writing and 'WRITE |' in writing

def test_ai_states_english_and_human_output_vietnamese(app):
    from datetime import date
    from lang_tracker.modules import MODULES
    from lang_tracker.reports import make_plan,make_report,status
    cfg,db=app
    for module in MODULES.values():
        text=module(db,cfg,date(2026,11,28)).state()
        assert 'Date:' in text and 'Variety:' in text
        assert len(text.split())<350
        for phrase in ('chưa có','Ngày:','Biến thể:','phút','Trọng tâm','Vấn đề','ngày'):
            assert phrase not in text
    db.commit()
    path,human=make_plan(db,cfg,date(2026,11,28))
    ai=path.with_name(path.stem+'-ai.md').read_text(encoding='utf-8')
    assert 'Kế hoạch tuần' in human and 'Weekly plan' in ai
    assert 'Vietnamese' in ai and 'phút' not in ai
    assert 'Chuỗi ngày viết' in status(db,cfg,date(2026,11,28))
    assert 'Báo cáo' in make_report(db,cfg,'2026-11',date(2026,11,28))[1]

def test_translation_preserves_existing_issue_and_meaning(app):
    from datetime import date
    from lang_tracker.inbox import ingest
    from lang_tracker.modules.writing import Writing
    from lang_tracker.modules.vocabulary import Vocabulary
    cfg,db=app
    p=cfg['_root']/'inbox.txt'
    p.write_text('''@date 2026-11-01
WRITE | 30 | 3 | 10 | clarity=2 | clarity | same
ISSUE | clarity | ý chưa rõ | open
VOCAB | la mano | noun | bàn tay | Mi mano. | A1 | other | la mano (f)
@date 2026-11-02
WRITE | 30 | 3 | 11 | clarity=2 | clarity | same
ISSUE | clarity | ý chưa rõ | open
''',encoding='utf-8')
    ingest(cfg,db,date(2026,11,2))
    assert 'ý chưa rõ' in Writing(db,cfg,date(2026,11,2)).state()
    assert 'bàn tay' in Vocabulary(db,cfg,date(2026,11,2)).state()
    assert db.execute('SELECT text FROM writing_issues').fetchone()[0]=='ý chưa rõ'

def test_error_codes_exact_and_init_preserves_custom_prompts(app):
    from lang_tracker.config import TEMPLATES
    from lang_tracker.cli import initialize
    cfg,db=app
    root=cfg['_root']
    assert (root/'reference/error_codes.md').read_text(encoding='utf-8')==(TEMPLATES/'error_codes.md').read_text(encoding='utf-8')
    p=root/'prompts/writing.md'
    p.write_text('Nội dung do tôi sửa.',encoding='utf-8')
    initialize(root)
    assert p.read_text(encoding='utf-8')=='Nội dung do tôi sửa.'

def test_english_code_header_is_not_parsed_as_a_code(app):
    from lang_tracker.inbox import error_codes
    cfg,db=app
    codes=error_codes(cfg)
    assert len(codes)==49
    assert codes['G-SER-ESTAR']=='grammar'
    assert 'G-TENSE-PRESENT' not in codes

def test_speaking_fallback_stays_english_after_all_topics_repeated(app):
    from datetime import date
    from lang_tracker.inbox import ingest
    from lang_tracker.modules.speaking import Speaking
    cfg,db=app
    p=cfg['_root']/'inbox.txt'
    p.write_text('@date 2026-11-01\nSPEAK | Mi familia | 5 | 3 | 3 | 3\n@date 2026-11-02\nSPEAK | Mi familia | 6 | 3 | 3 | 3',encoding='utf-8')
    ingest(cfg,db,date(2026,11,2))
    text=Speaking(db,cfg,date(2026,11,2)).state()
    assert 'chủ đề tự chọn' not in text
    assert 'learner-selected topic' in text
