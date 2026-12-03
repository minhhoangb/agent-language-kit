import pytest


def test_defaults_missing_keys_and_root_safety(tmp_path):
    from lang_tracker.cli import initialize
    from lang_tracker.config import load_config
    root = tmp_path / 'Germany'
    initialize(root)
    cfg = load_config(root)
    assert cfg['language'] == 'german'
    assert set(cfg['levels'].values()) == {'A1'}
    assert cfg['grammar']['fixed_after_weeks_clean'] == 4
    assert cfg['writing']['errors_per_100_words_max'] == {'A1':15,'A2':12,'B1':8,'B2':5}
    assert cfg['vocabulary']['promote_targets'] == {'A1':150,'A2':350,'B1':700,'B2':1200}
    (root / 'config.yaml').write_text('levels:\n  writing: B1\n', encoding='utf-8')
    cfg = load_config(root)
    assert cfg['levels']['writing'] == 'B1' and cfg['levels']['grammar'] == 'A1'
    (root / 'config.yaml').write_text('root: ../English\n', encoding='utf-8')
    with pytest.raises(ValueError, match='gốc'):
        load_config(root)
