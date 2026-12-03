from pathlib import Path
from datetime import date
from types import SimpleNamespace
import importlib
import pytest
import yaml
import os
from test_directory_launcher import copied_app, run_bat

SKILLS = ('grammar','vocabulary','reading','writing','listening','speaking')
TODAY = date(2026,11,28)
RUBRICS = ['writing.md','writing_german.md']


@pytest.fixture
def bundle_app(tmp_path):

    from lang_tracker.cli import initialize
    from lang_tracker.config import load_config
    from lang_tracker.db import connect
    from lang_tracker.inbox import ingest
    initialize(tmp_path)
    cfg = load_config(tmp_path)
    db = connect(tmp_path)
    def feed(text):
        (tmp_path/'inbox.txt').write_text(text,encoding='utf-8')
        return ingest(tmp_path,TODAY)
    def build(skill):
        module = importlib.import_module('lang_tracker.context')
        app.module = module
        return module.create_context(cfg,db,TODAY,skill)
    app = SimpleNamespace(root=tmp_path,cfg=cfg,db=db,build=build,feed=feed)
    yield app
    db.close()


@pytest.mark.parametrize('skill', SKILLS)
def test_context_is_one_file_with_fresh_state_and_required_materials(bundle_app, skill):
    app = bundle_app
    path = app.build(skill)
    assert path == app.root/'progress'/f'context-{skill}.md'
    text = path.read_text(encoding='utf-8')
    state = app.root/skill.title()/app.cfg['levels'][skill]/'state.md'
    assert state.is_file() and state.read_text(encoding='utf-8').strip() in text
    assert (app.root/f'prompts/{skill}.md').read_text(encoding='utf-8').strip() in text
    assert '2026-11-28' in text and app.cfg['timezone'] in text
    assert (app.root/'reference/error_codes.md').read_text(encoding='utf-8').strip() in text
    if skill == 'writing':
        for name in RUBRICS:
            assert (app.root/'reference/rubrics'/name).read_text(encoding='utf-8').strip() in text
    assert app.db.execute('SELECT COUNT(*) FROM inbox_records').fetchone()[0] == 0


def test_context_uses_current_level_date_and_settings_instead_of_stale_files(bundle_app):
    app = bundle_app
    app.cfg['levels']['writing'] = 'B1'
    app.cfg['writing']['good_score'] = 4
    config = app.root/'config.yaml'
    settings = yaml.safe_load(config.read_text(encoding='utf-8'))
    settings['levels']['writing'] = 'B1'
    settings['writing']['good_score'] = 4
    config.write_text(yaml.safe_dump(settings,allow_unicode=True),encoding='utf-8')
    (app.root/'Writing/B1/state.md').write_text('STALE STATE FROM 1900',encoding='utf-8')
    other = app.root/'Speaking/C1/state.md'
    other.write_text('OTHER SKILL MUST STAY',encoding='utf-8')
    app.feed('@date 2026-11-27\nISSUE | logic | Keep supporting examples | open')
    text = app.build('writing').read_text(encoding='utf-8')
    assert 'B1' in text and '2026-11-28' in text and '"good_score": 4' in text
    assert 'W-001' in text and 'STALE STATE FROM 1900' not in text
    assert 'OTHER SKILL MUST STAY' not in text and other.read_text(encoding='utf-8') == 'OTHER SKILL MUST STAY'


def test_context_preserves_custom_sources_and_avoids_duplicate_embedded_documents(bundle_app):
    app = bundle_app
    common = '# Custom common\nCUSTOM COMMON RULE – tiếng Việt'
    codes = (app.root/'reference/error_codes.md').read_text(encoding='utf-8')
    rubrics = [(app.root/'reference/rubrics'/name).read_text(encoding='utf-8') for name in RUBRICS]
    prompt = '\n'.join(['# Custom writing prompt', 'CUSTOM PROMPT – Straße, canción', common, codes, *rubrics])
    (app.root/'prompts/common_rules.md').write_text(common,encoding='utf-8')
    target = app.root/'prompts/writing.md'
    target.write_text(prompt,encoding='utf-8')
    text = app.build('writing').read_text(encoding='utf-8')
    assert prompt.strip() in text
    assert text.count(common.strip()) == 1
    assert text.count(codes.strip()) == 1
    for rubric in rubrics:
        assert text.count(rubric.strip()) == 1
    assert target.read_text(encoding='utf-8') == prompt


def test_missing_required_reference_keeps_previous_bundle_and_state(bundle_app):
    app = bundle_app
    output = app.build('writing')
    before = output.read_bytes()
    state = app.root/'Writing'/app.cfg['levels']['writing']/'state.md'
    before_state = state.read_bytes()
    (app.root/'reference/rubrics/writing.md').unlink()
    with pytest.raises(ValueError, match='writing.md'):
        app.build('writing')
    assert output.read_bytes() == before and state.read_bytes() == before_state


def test_user_authored_output_is_not_overwritten(bundle_app):
    app = bundle_app
    path = app.root/'progress/context-writing.md'
    path.write_text('MY OWN NOTES',encoding='utf-8')
    with pytest.raises(ValueError):
        app.build('writing')
    assert path.read_text(encoding='utf-8') == 'MY OWN NOTES'


def test_failed_atomic_context_write_preserves_previous_complete_file(bundle_app, monkeypatch):
    app = bundle_app
    path = app.build('writing')
    before = path.read_bytes()
    original = app.module.atomic_write
    def fail_output(target, text):
        if Path(target).name == 'context-writing.md':
            raise OSError('simulated output failure')
        return original(target,text)
    monkeypatch.setattr(app.module,'atomic_write',fail_output)
    with pytest.raises(OSError, match='simulated output failure'):
        app.build('writing')
    assert path.read_bytes() == before


def checkpoint(skill, sid='pending-01', task=''):
    return (f'language / variety / {skill} / {sid} / 2026-11-27\n'
            'status: awaiting_answer\nExact pending question: Write one supporting reason.\n'
            + (f'task_path: {task}\n' if task else ''))


def test_matching_checkpoint_and_long_saved_task_fit_in_the_same_file(bundle_app):
    app = bundle_app
    task = app.root/'progress/tasks/long-task.md'
    task.parent.mkdir()
    task.write_text('LONG TASK – write a reason about la canción / die Straße.',encoding='utf-8')
    session = app.root/'progress/session.md'
    session.write_text(checkpoint('writing',task='progress/tasks/long-task.md'),encoding='utf-8')
    before = session.read_bytes()
    text = app.build('writing').read_text(encoding='utf-8')
    assert 'pending-01' in text and 'Exact pending question' in text
    assert task.read_text(encoding='utf-8') in text
    assert session.read_bytes() == before


def test_other_skill_checkpoint_is_preserved_and_not_mixed_into_bundle(bundle_app):
    app = bundle_app
    session = app.root/'progress/session.md'
    session.write_text(checkpoint('speaking')+'PRIVATE SPEAKING ANSWER',encoding='utf-8')
    before = session.read_bytes()
    text = app.build('writing').read_text(encoding='utf-8')
    assert 'PRIVATE SPEAKING ANSWER' not in text and 'pending-01' not in text
    assert session.read_bytes() == before


def test_unique_preserved_pending_skill_checkpoint_is_resumed(bundle_app):
    app = bundle_app
    (app.root/'progress/session.md').write_text(checkpoint('speaking'),encoding='utf-8')
    folder = app.root/'progress/sessions'
    folder.mkdir()
    (folder/'writing-pending.md').write_text(checkpoint('writing',sid='writing-preserved'),encoding='utf-8')
    text = app.build('writing').read_text(encoding='utf-8')
    assert 'writing-preserved' in text and 'pending-01' not in text


def test_ambiguous_preserved_checkpoints_fail_without_merging_answers(bundle_app):
    app = bundle_app
    folder = app.root/'progress/sessions'
    folder.mkdir()
    for index in (1,2):
        (folder/f'writing-{index}.md').write_text(checkpoint('writing',sid=f'session-{index}'),encoding='utf-8')
    with pytest.raises(ValueError):
        app.build('writing')
    assert not (app.root/'progress/context-writing.md').exists()


def test_task_path_cannot_escape_the_project(bundle_app):
    app = bundle_app
    outside = app.root.parent/'outside-task.md'
    outside.write_text('OUTSIDE DATA',encoding='utf-8')
    (app.root/'progress/session.md').write_text(checkpoint('writing',task='../outside-task.md'),encoding='utf-8')
    with pytest.raises(ValueError):
        app.build('writing')
    assert not (app.root/'progress/context-writing.md').exists()


def test_missing_saved_task_does_not_publish_incomplete_context(bundle_app):
    app = bundle_app
    (app.root/'progress/session.md').write_text(checkpoint('writing',task='progress/tasks/missing.md'),encoding='utf-8')
    with pytest.raises(ValueError):
        app.build('writing')
    assert not (app.root/'progress/context-writing.md').exists()


def test_invalid_skill_does_not_create_any_context(bundle_app):
    app = bundle_app
    with pytest.raises(ValueError):
        app.build('../other')
    assert not list((app.root/'progress').glob('context-*.md'))


def test_empty_required_rubric_does_not_replace_previous_context(bundle_app):
    app = bundle_app
    path = app.build('writing')
    before = path.read_bytes()
    (app.root/'reference/rubrics/writing.md').write_text('  \n',encoding='utf-8')
    with pytest.raises(ValueError, match='writing.md'):
        app.build('writing')
    assert path.read_bytes() == before


def test_unknown_pending_status_is_not_silently_dropped(bundle_app):
    app = bundle_app
    folder = app.root/'progress/sessions'
    folder.mkdir()
    text = checkpoint('writing').replace('awaiting_answer','unknown_status')
    (folder/'unfinished.md').write_text(text,encoding='utf-8')
    with pytest.raises(ValueError):
        app.build('writing')
    assert not (app.root/'progress/context-writing.md').exists()


def test_completed_checkpoint_does_not_require_an_old_task_again(bundle_app):
    app = bundle_app
    text = checkpoint('writing',task='progress/tasks/deleted-old-task.md').replace('awaiting_answer','saved')
    session = app.root/'progress/session.md'
    session.write_text(text,encoding='utf-8')
    bundle = app.build('writing').read_text(encoding='utf-8')
    assert 'pending-01' not in bundle and 'deleted-old-task.md' not in bundle
    assert session.read_text(encoding='utf-8') == text


@pytest.mark.skipif(os.name != 'nt', reason='Windows launcher integration')
def test_context_command_creates_all_skill_files_from_unrelated_cwd(copied_app, tmp_path):
    outside = tmp_path/'outside'
    outside.mkdir()
    for skill in SKILLS:
        result = run_bat(copied_app/'run.bat', f'context {skill}', outside)
        assert result.returncode == 0, result.stdout + result.stderr
        assert 'Đã tạo context:' in result.stdout
        assert (copied_app/f'progress/context-{skill}.md').is_file()
    assert not (outside/'data').exists()
