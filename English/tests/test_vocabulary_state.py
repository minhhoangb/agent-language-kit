from datetime import date, timedelta
from types import SimpleNamespace
import json
import re
import pytest
import yaml

TODAY = date(2026, 11, 28)
PROJECT = 'English'
VOCAB = 'VOCAB | {word} | verb | {meaning} | A sample. | A1 | other'


@pytest.fixture
def vocab_app(tmp_path):

    from english_tracker.config import initialize, load_config
    from english_tracker.db import connect
    from english_tracker.inbox import ingest
    from english_tracker.cli import write_states
    from english_tracker.modules.vocabulary import TrackerModule
    cfg = initialize(tmp_path)
    db = connect(cfg)
    def send(text, today):
        (tmp_path/'inbox.txt').write_text(text, encoding='utf-8')
        return ingest(cfg, db, today)
    def raw_state(today):
        return TrackerModule(cfg, db, today).state()
    def render(today):
        write_states(cfg, db, today, 'vocabulary')
        return (tmp_path/'Vocabulary'/cfg['levels']['vocabulary']/'state.md').read_text(encoding='utf-8')
    def due_count(today):
        return len(TrackerModule(cfg, db, today).plan_items()['due'])
    def configure(limit):
        path=tmp_path/'config.yaml'
        data=yaml.safe_load(path.read_text(encoding='utf-8'))
        data['vocabulary']['state_due_limit']=limit
        path.write_text(yaml.safe_dump(data,allow_unicode=True),encoding='utf-8')
        if limit > 5:
            with pytest.warns(UserWarning, match='tối đa 5'):
                cfg.update(load_config(path))
        else:
            cfg.update(load_config(path))
    yield SimpleNamespace(cfg=cfg, db=db, root=tmp_path, send=send, render=render,
                          raw_state=raw_state, due_count=due_count, configure=configure)
    db.close()


def populate(app, count=12, word_factory=None, meaning='nghĩa ngắn'):
    day = date(2026, 11, 1)
    lines = [f'@date {day}']
    for index in range(count):
        word = word_factory(index) if word_factory else f'item{index:04}'
        lines += [VOCAB.format(word=word, meaning=meaning),
                  f'VTEST | {word} | recognize | fail',
                  f'VTEST | {word} | use | fail']
    assert not app.send('\n'.join(lines), TODAY)['errors']


def review_section(text):
    if 'Review (Vietnamese meanings):' in text:
        return next(line for line in text.splitlines() if line.startswith('Review ('))
    return '\n'.join(line for line in text.splitlines() if line.startswith('- '))


def forgotten_section(text):
    return next(line for line in text.splitlines() if line.startswith('Most forgotten:'))


def test_default_state_limits_lists_but_preserves_queue_counts_and_data(vocab_app):
    app = vocab_app
    populate(app)
    before = list(map(tuple, app.db.execute('SELECT * FROM vocab_bank ORDER BY id')))
    text = app.render(TODAY)
    assert len(re.findall(r'item[0-9]{4}', review_section(text))) == 5
    assert len(re.findall(r'item[0-9]{4}', forgotten_section(text))) == 5
    assert app.due_count(TODAY) == 12
    assert app.db.execute('SELECT COUNT(*) FROM vocab_bank').fetchone()[0] == 12
    assert '12' in text and len(text.split()) < 350
    assert list(map(tuple, app.db.execute('SELECT * FROM vocab_bank ORDER BY id'))) == before


@pytest.mark.parametrize('requested, expected', [(2, 2), (15, 5), (1000, 5)])
def test_smaller_limits_work_and_legacy_or_large_limits_are_clamped(vocab_app, requested, expected):
    app = vocab_app
    app.configure(requested)
    populate(app)
    text = app.render(TODAY)
    assert len(re.findall(r'item[0-9]{4}', review_section(text))) == expected
    assert len(re.findall(r'item[0-9]{4}', forgotten_section(text))) <= 5
    assert app.due_count(TODAY) == 12


def test_long_unicode_words_and_meanings_have_bounded_previews(vocab_app):
    app = vocab_app
    meaning = 'nghĩa ' * 1000
    populate(app, word_factory=lambda i: f'item{i:04}' + 'üñ' * 1000, meaning=meaning)
    text = app.raw_state(TODAY)
    assert len(text) < 2000
    assert len(text.split()) < 350
    assert 'Usable' in text
    assert 'üñ' in text
    stored = app.db.execute('SELECT word,meaning_vi FROM vocab_bank ORDER BY id LIMIT 1').fetchone()
    assert len(stored['word']) > 2000 and len(stored['meaning_vi']) > 4000


@pytest.mark.parametrize('days, expected_words, expected_due', [(30, 10, 10), (180, 52, 52), (365, 106, 104)])
def test_state_stays_bounded_at_history_horizons(vocab_app, days, expected_words, expected_due):
    app = vocab_app
    start = TODAY - timedelta(days=days-1)
    lines = []
    index = 0
    for offset in range(0, days, 7):
        day = start + timedelta(days=offset)
        lines.append(f'@date {day}')
        for _ in range(2):
            word = f'item{index:04}'
            lines += [VOCAB.format(word=word, meaning='nghĩa ngắn'),
                      f'VTEST | {word} | recognize | fail',
                      f'VTEST | {word} | use | fail']
            index += 1
    result = app.send('\n'.join(lines), TODAY)
    assert not result['errors'] and result['duplicates'] == 0
    assert app.db.execute('SELECT COUNT(*) FROM vocab_bank').fetchone()[0] == expected_words
    text = app.render(TODAY)
    assert len(re.findall(r'item[0-9]{4}', review_section(text))) == 5
    assert len(re.findall(r'item[0-9]{4}', forgotten_section(text))) == 5
    assert len(text.split()) < 180 and len(text) < 1200
    assert app.due_count(TODAY) == expected_due
    assert str(expected_words) in text
    assert app.db.execute('SELECT COUNT(*) FROM vocab_reviews').fetchone()[0] == expected_words*2
    record = dict(project=PROJECT, days=days, bank=expected_words, due=app.due_count(TODAY),
                  shown_due=5, shown_forgotten=5, words=len(text.split()),
                  chars=len(text), estimated_tokens=(len(text)+3)//4,
                  errors=0, duplicates=0)
    path = app.root / f'measurement-{days}.json'
    path.write_text(json.dumps(record, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print('VOCAB_STATE_MEASUREMENT ' + json.dumps(record, ensure_ascii=False))
