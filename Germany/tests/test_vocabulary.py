from datetime import date


def test_leitner_independent_modes_and_writing_reset(tmp_path,capsys):
    from lang_tracker.cli import initialize
    from lang_tracker.inbox import ingest
    from lang_tracker.db import connect
    root = tmp_path/'Germany'
    initialize(root)
    (root/'inbox.txt').write_text('''@date 2026-11-01
VOCAB | der Tisch | noun | cái bàn | Der Tisch ist groß. | A1 | reading
VTEST | der Tisch | use | pass
@date 2026-11-04
VTEST | der Tisch | use | pass
VTEST | der Tisch | recognize | fail
''',encoding='utf-8')
    result = ingest(root,date(2026,11,4))
    assert not result['errors']
    assert 'Cảnh báo' in capsys.readouterr().out
    con = connect(root)
    word = con.execute('select * from vocab_bank').fetchone()
    assert word['box_use'] == 3 and word['due_use'] == '2026-11-11'
    assert word['box_recognize'] == 1 and word['due_recognize'] == '2026-11-05'
    con.close()
    (root/'inbox.txt').write_text('@date 2026-11-05\nERR | vocab | V-WRONGWORD | die Tisch | der Tisch | Ich kaufe den Tisch. | 1\n',encoding='utf-8')
    ingest(root,date(2026,11,5))
    con = connect(root)
    word = con.execute('select * from vocab_bank').fetchone()
    assert word['box_use']==1 and word['due_use']=='2026-11-05'
    assert word['meaning_vi']=='cái bàn'
    con.close()


def test_nfc_preserves_umlaut_and_sharp_s(tmp_path):
    from lang_tracker.utils import normalize
    assert normalize(' ÜBER ') == normalize('u\u0308ber') == 'über'
    assert normalize('über') != normalize('uber')
    assert normalize('Straße') != normalize('Strasse')
