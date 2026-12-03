from contextlib import closing
from datetime import date
import pytest
import yaml


@pytest.mark.parametrize('snippet',['root: 123\n','root: null\n'])
def test_invalid_root_type_is_explained_in_vietnamese(tmp_path,snippet):
    from lang_tracker.cli import initialize
    from lang_tracker.config import load_config
    root=tmp_path/'Germany'
    initialize(root)
    (root/'config.yaml').write_text(snippet,encoding='utf-8')
    with pytest.raises(ValueError,match='root'):
        load_config(root)


def test_invalid_config_sequences_and_zero_windows_fall_back(tmp_path):
    from lang_tracker.cli import initialize
    from lang_tracker.config import load_config
    root=tmp_path/'Germany'
    initialize(root)
    cfg=load_config(root)
    cfg['reading']['ok_unknown_word_ratio']=[.5,2]
    cfg['writing']['promote_window_sessions']=0
    cfg['vocabulary']['leitner_intervals_days']=[1,2,3,4,.5]
    cfg['system']['watch_poll_seconds']=0
    (root/'config.yaml').write_text(yaml.safe_dump(cfg),encoding='utf-8')
    cfg=load_config(root)
    assert cfg['reading']['ok_unknown_word_ratio']==[.02,.05]
    assert cfg['writing']['promote_window_sessions']==5
    assert cfg['vocabulary']['leitner_intervals_days']==[1,3,7,14,30]
    assert cfg['system']['watch_poll_seconds']==1


def test_weekly_grammar_uses_complete_previous_weeks(tmp_path):
    from lang_tracker.cli import initialize
    from lang_tracker.inbox import ingest
    from lang_tracker.config import load_config
    from lang_tracker.db import connect
    from lang_tracker.modules.grammar import Grammar
    root=tmp_path/'Germany'
    initialize(root)
    # Today is Monday. Last two weeks have exercises on Sunday, which still count.
    (root/'inbox.txt').write_text('''@date 2026-11-15
EXERCISE | grammar | G-CASE-DAT | 9 | 10
@date 2026-11-22
EXERCISE | grammar | G-CASE-DAT | 9 | 10
@date 2026-11-23
EXERCISE | grammar | G-CASE-DAT | 9 | 10
''',encoding='utf-8')
    ingest(root,date(2026,11,23))
    with closing(connect(root)) as con:
        assert all(ok for _,ok,_ in Grammar(con,load_config(root),date(2026,11,23)).eligibility())


def test_large_custom_strings_cannot_overflow_state(tmp_path):
    from lang_tracker.cli import initialize
    from lang_tracker.inbox import ingest
    from lang_tracker.config import load_config
    from lang_tracker.db import connect
    from lang_tracker.modules import classes
    root=tmp_path/'Germany'
    initialize(root)
    word=' '.join(['từ']*100)
    (root/'inbox.txt').write_text('\n'.join(f'ERR | vocab | V-WRONGWORD | {word} {i} | richtig | Satz {i} | 1' for i in range(8)),encoding='utf-8')
    ingest(root,date(2026,11,28))
    with closing(connect(root)) as con:
        text=classes()['grammar'](con,load_config(root),date(2026,11,28)).save_state()
        assert len(text.split())<350
