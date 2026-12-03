"""AI đọc tiếng Anh; hướng dẫn và thông báo cho người dùng giữ tiếng Việt."""
from pathlib import Path
import pytest


@pytest.mark.parametrize('skill,label', [
    ('grammar', 'Grammar priorities:'), ('writing', 'Recent sessions:'),
    ('vocabulary', 'Due today:'), ('reading', 'Next target:'),
    ('listening', 'Listening minutes'), ('speaking', 'Speaking minutes'),
])
def test_generated_states_use_english(tracker, skill, label):
    from english_tracker.modules import available_modules
    cfg, db, today = tracker
    text = available_modules(cfg, db, today)[skill].state()
    assert label in text
    assert len(text.split()) < 350
    assert not any(word in text for word in ('chưa có', 'phút', 'ngày', 'Trọng tâm', 'Ngữ pháp'))


def test_ai_templates_use_english_but_request_vietnamese_teaching(tracker):
    cfg, db, today = tracker
    root = Path(cfg['root'])
    for prompt in (root/'prompts').glob('*.md'):
        text = prompt.read_text(encoding='utf-8')
        assert 'Vietnamese' in text
        assert '```text' in text
        assert 'Bạn là' not in text
    assert 'Sentence fragments' in (root/'reference/rubrics/writing.md').read_text(encoding='utf-8')
    assert 'Missing a/an/the' in (root/'reference/error_codes.md').read_text(encoding='utf-8')


def test_plan_has_separate_english_copy_for_ai(tracker):
    from english_tracker.reports import weekly_plan
    cfg, db, today = tracker
    human = weekly_plan(cfg, db, today)
    assert '# Kế hoạch tuần' in human
    copies = list((Path(cfg['root'])/'progress').glob('plan-*-ai.md'))
    assert len(copies) == 1
    text = copies[0].read_text(encoding='utf-8')
    assert '# Weekly plan' in text
    assert 'Vietnamese' in text
    assert len(text.split()) < 350


def test_vietnamese_study_data_is_not_translated(tracker):
    from conftest import feed
    from english_tracker.modules import available_modules
    cfg, db, today = tracker
    feed(tracker, '@date 2026-11-21\nVOCAB | rain | noun | mưa | It rains. | A2\n')
    text = available_modules(cfg, db, today)['vocabulary'].state()
    assert 'Due today:' in text
    assert 'mưa' in text
    assert db.execute('SELECT meaning_vi FROM vocab_bank').fetchone()[0] == 'mưa'
