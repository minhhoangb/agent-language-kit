from datetime import date

def test_eight_sessions_focus_state_and_metrics(app):
    from lang_tracker.inbox import ingest
    from lang_tracker.modules.writing import Writing
    cfg, db = app
    lines=[]
    for day in range(1,9):
        lines += [f'@date 2026-11-{day:02}',
                  'WRITE | 100 | 5 | 20 | grammar=3,vocabulary=3,naturalness=2,clarity=2,logic=1,cohesion=2 | vocabulary | same']
        if day >= 7:
            lines += ['ISSUE | clarity | ý chưa rõ | open',
                      f'ERR | grammar | G-SER-ESTAR | soy {day} | estoy {day} | Estoy aquí. | 1']
    p=cfg['_root']/'inbox.txt'
    p.write_text('\n'.join(lines),encoding='utf-8')
    assert not ingest(cfg,db,date(2026,11,8))['errors']
    module=Writing(db,cfg,date(2026,11,8))
    plan=module.plan_items()
    assert plan['focus'][0]['kind']=='issue'
    assert plan['focus'][1]['kind']=='error'
    assert plan['focus'][2]['dimension']=='logic'
    assert set(plan['reduce']) == {'grammar','vocabulary'}
    assert all(f.get('dimension') not in plan['reduce'] for f in plan['focus'])
    text=module.state()
    assert len(text.split()) < 350
    assert 'es-419' in text and 'ý chưa rõ' in text
    assert module.metrics()['streak']==8
    assert module.metrics()['sentence_length']==20
    assert db.execute('select errors_count from writing_sessions order by date desc limit 1').fetchone()[0]==1
    assert db.execute('select times_seen from writing_issues').fetchone()[0]==2
    assert not all(c['passed'] for c in module.eligibility())

def test_late_error_recounts_and_resolved_issue(app):
    from lang_tracker.inbox import ingest
    from lang_tracker.modules.writing import Writing
    cfg,db=app
    p=cfg['_root']/'inbox.txt'
    p.write_text('@date 2026-01-01\nWRITE | 50 | 5 | 10 | clarity=3 | clarity | better\nISSUE | clarity | Ý dài | open',encoding='utf-8')
    ingest(cfg,db,date(2026,1,1))
    p.write_text('@date 2026-01-01\nERR | grammar | G-SER-ESTAR | soy | estoy | Estoy. | 1\n@date 2026-01-02\nISSUE | clarity | ý dài | resolved',encoding='utf-8')
    ingest(cfg,db,date(2026,1,2))
    assert db.execute('select errors_count from writing_sessions').fetchone()[0]==1
    assert Writing(db,cfg,date(2026,1,2)).plan_items()['issues']==[]

def test_good_dimensions_excluded_even_if_long_unpracticed(app):
    from lang_tracker.inbox import ingest
    from lang_tracker.modules.writing import Writing
    cfg,db=app
    p=cfg['_root']/'inbox.txt'
    p.write_text('\n'.join(f'@date 2026-01-0{i}\nWRITE | 30 | 3 | 10 | grammar=3,logic=2 | logic | same' for i in range(1,4)),encoding='utf-8')
    ingest(cfg,db,date(2026,1,3))
    m=Writing(db,cfg,date(2026,1,3))
    assert 'grammar' in m.plan_items()['reduce']
    assert all(f.get('dimension')!='grammar' for f in m.plan_items()['focus'])

def test_writing_weekly_errors_with_independent_grammar_level(app):
    from lang_tracker.inbox import ingest
    from lang_tracker.modules.writing import Writing
    cfg,db=app
    cfg['levels']['writing']='A2'
    p=cfg['_root']/'inbox.txt'
    p.write_text('@date 2026-11-02\nERR | grammar | G-SER-ESTAR | soy | estoy | Estoy aquí. | 1\nWRITE | 100 | 10 | 15 | clarity=3 | clarity | same',encoding='utf-8')
    ingest(cfg,db,date(2026,11,2))
    assert Writing(db,cfg,date(2026,11,2)).metrics()['rate_this_week']==1
