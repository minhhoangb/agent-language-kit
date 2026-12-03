from datetime import date

def test_grammar_requires_evidence_each_week(app):
    from lang_tracker.inbox import ingest
    from lang_tracker.modules.grammar import Grammar
    cfg,db=app
    p=cfg['_root']/'inbox.txt'
    p.write_text('\n'.join(f'@date 2026-01-{d:02}\nEXERCISE | grammar | G-SER-ESTAR | 9 | 10' for d in (5,12,19)),encoding='utf-8')
    ingest(cfg,db,date(2026,1,20))
    assert all(c['passed'] for c in Grammar(db,cfg,date(2026,1,20)).eligibility())
    assert not all(c['passed'] for c in Grammar(db,cfg,date(2026,2,10)).eligibility())

def test_vocabulary_sustained_weeks_and_reset(app):
    from lang_tracker.inbox import ingest
    from lang_tracker.modules.vocabulary import Vocabulary
    cfg,db=app
    cfg['vocabulary']['promote_targets']['A1']=1
    p=cfg['_root']/'inbox.txt'
    p.write_text('@date 2026-01-01\nVOCAB | la mano | noun | bàn tay | Mi mano. | A1 | other | la mano (f)\n@date 2026-01-02\nVTEST | la mano | use | pass\n@date 2026-01-05\nVTEST | la mano | use | pass',encoding='utf-8')
    ingest(cfg,db,date(2026,1,25))
    assert all(c['passed'] for c in Vocabulary(db,cfg,date(2026,1,25)).eligibility())
    p.write_text('@date 2026-01-15\nERR | vocab | V-WRONGWORD | el mano | la mano | Mi mano. | 1',encoding='utf-8')
    ingest(cfg,db,date(2026,1,25))
    assert not all(c['passed'] for c in Vocabulary(db,cfg,date(2026,1,25)).eligibility())
