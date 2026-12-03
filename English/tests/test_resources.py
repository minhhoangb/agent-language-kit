from pathlib import Path


def test_prompts_and_rubric_installed_without_overwrite(tmp_path):
    from english_tracker.config import initialize
    initialize(tmp_path)
    for name in ('common_rules','grammar','writing','vocabulary','reading','listening','speaking'):
        p = tmp_path/'prompts'/f'{name}.md'
        assert p.exists()
        assert '```' in p.read_text(encoding='utf-8')
    rubric = tmp_path/'reference/rubrics/writing.md'
    assert all(d in rubric.read_text(encoding='utf-8') for d in ('grammar','vocabulary','naturalness','clarity','logic','cohesion'))
    (tmp_path/'prompts/writing.md').write_text('tự sửa',encoding='utf-8')
    initialize(tmp_path)
    assert (tmp_path/'prompts/writing.md').read_text(encoding='utf-8') == 'tự sửa'
