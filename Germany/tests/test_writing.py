from datetime import date


def test_eight_sessions_focus_and_state_length(tmp_path):
    from lang_tracker.cli import initialize
    from lang_tracker.inbox import ingest
    from lang_tracker.db import connect
    from lang_tracker.config import load_config
    from lang_tracker.modules.writing import Writing
    root = tmp_path/'Germany'
    initialize(root)
    lines = []
    for day in range(1,9):
        lines += [f'@date 2026-11-{day:02}',
                  'WRITE | 100 | 5 | 20 | grammar=3,vocabulary=3,naturalness=2,clarity=3,logic=2,cohesion=2 | clarity | same']
        if day in (7,8):
            lines += ['ISSUE | logic | Ý chưa được giải thích | open']
        if day in (1,8):
            lines += ['ERR | grammar | G-CASE-DAT | a | b | c | 1']
    (root/'inbox.txt').write_text('\n'.join(lines),encoding='utf-8')
    ingest(root,date(2026,11,8))
    con = connect(root)
    obj = Writing(con,load_config(root),date(2026,11,8))
    plan = obj.plan_items()
    assert plan['priorities'][0]['kind'] == 'issue'
    assert plan['priorities'][0]['dimension'] == 'logic'
    assert plan['priorities'][1]['kind'] == 'old_error'
    assert all(x['dimension'] not in plan['reduce'] for x in plan['priorities'] if x['kind']=='dimension')
    assert obj.metrics()['streak'] == 8
    assert obj.metrics()['average_sentence_length'] == 20
    text = obj.save_state()
    assert len(text.split()) < 350
    assert (root/'Writing/A1/state.md').exists()
    assert con.execute("select errors_count from writing_sessions where date='2026-11-08'").fetchone()[0] == 1
    con.close()


def test_recurring_issue_requires_recent_consecutive_sessions(tmp_path):
    from lang_tracker.cli import initialize
    from lang_tracker.inbox import ingest
    from lang_tracker.db import connect
    from lang_tracker.config import load_config
    from lang_tracker.modules.writing import Writing
    root = tmp_path/'Germany'
    initialize(root)
    text = ''
    for day in range(1,4):
        text += f'@date 2026-11-0{day}\nWRITE | 30 | 3 | 5 | grammar=3,logic=2 | grammar | same\n'
        if day != 2:
            text += 'ISSUE | logic | ý rời | open\n'
    (root/'inbox.txt').write_text(text,encoding='utf-8')
    ingest(root,date(2026,11,3))
    con = connect(root)
    obj = Writing(con,load_config(root),date(2026,11,3))
    assert not any(x['kind']=='issue' for x in obj.plan_items()['priorities'])
    assert not all(ok for _,ok,_ in obj.eligibility())
    con.close()
