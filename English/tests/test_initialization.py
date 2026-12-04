from contextlib import closing
from copy import deepcopy
from pathlib import Path
import shutil
import sqlite3

import pytest
import yaml

from english_tracker.cli import main
from english_tracker.config import DEFAULTS, initialize, load_config
from english_tracker.db import SCHEMA


def snapshot(root):
    return {
        str(path.relative_to(root)): (path.read_bytes(), path.stat().st_mtime_ns)
        if path.is_file() else None
        for path in root.rglob('*')
    }


@pytest.mark.parametrize('entry', ['api', 'cli'])
def test_copied_root_rejected_before_opening_original_db(tmp_path, monkeypatch, capsys, entry):
    original = tmp_path / 'original'
    (original / 'data/backups').mkdir(parents=True)
    settings = deepcopy(DEFAULTS)
    settings['root'] = str(original)
    (original / 'config.yaml').write_text(yaml.safe_dump(settings), encoding='utf-8')
    (original / 'inbox.txt').write_text('# temporary learner content\n', encoding='utf-8')
    (original / 'data/backups/marker.txt').write_text('preserve backup', encoding='utf-8')
    with closing(sqlite3.connect(original / 'data/english.db')) as db:
        db.executescript(SCHEMA + """
            INSERT INTO meta VALUES('fixture', 'preserve original dataset');
            PRAGMA user_version=1;
        """)
    copied = tmp_path / 'copied'
    shutil.copytree(original, copied)
    original_before, copied_before = snapshot(original), snapshot(copied)
    opened = []
    real_connect = sqlite3.connect

    def record_connect(*args, **kwargs):
        opened.append(args[0])
        return real_connect(*args, **kwargs)

    monkeypatch.setattr(sqlite3, 'connect', record_connect)
    if entry == 'api':
        try:
            initialize(copied)
        except ValueError as exc:
            message = str(exc)
        else:
            message = ''
        result = bool(message)
    else:
        result = main(['--config', str(copied / 'config.yaml'), 'init', '--root', str(copied)])
        message = capsys.readouterr().err

    assert snapshot(original) == original_before, 'Initialization changed the original dataset'
    assert opened == [], 'Unsafe initialization must not open any database'
    assert snapshot(copied) == copied_before, 'Reject before creating missing files'
    assert result == 1
    assert str(original) in message and str(copied) in message
    assert 'config.yaml' in message and 'root' in message


@pytest.mark.parametrize('root_setting', ['absolute', 'relative'])
def test_first_and_repeated_safe_initialization(tmp_path, monkeypatch, root_setting):
    root = tmp_path / 'English copy'
    cfg = initialize(root)
    assert Path(cfg['root']) == root
    assert (root / 'data/english.db').is_file()
    with closing(sqlite3.connect(root / 'data/english.db')) as db:
        assert db.execute('PRAGMA user_version').fetchone()[0] == 2
        db.execute("INSERT INTO meta VALUES('fixture', 'keep me')")
        db.commit()
    path = root / 'config.yaml'
    settings = yaml.safe_load(path.read_text(encoding='utf-8'))
    settings['root'] = '.' if root_setting == 'relative' else str(root / '..' / root.name)
    settings['levels']['writing'] = 'B1'
    path.write_text(yaml.safe_dump(settings), encoding='utf-8')
    (root / 'Writing/B1/notes.md').write_text('custom notes', encoding='utf-8')
    before = snapshot(root)
    monkeypatch.chdir(tmp_path)
    cfg = initialize(root)
    assert Path(cfg['root']).resolve() == root
    assert cfg['levels']['writing'] == 'B1'
    assert snapshot(root) == before


@pytest.mark.parametrize('relative_root', [False, True])
def test_external_config_selects_dataset_without_root_override(tmp_path, monkeypatch, relative_root):
    root = tmp_path / 'dataset'
    cfg = initialize(root)
    config = tmp_path / 'settings/profile.yaml'
    config.parent.mkdir()
    settings = yaml.safe_load(Path(cfg['_path']).read_text(encoding='utf-8'))
    settings['root'] = '../dataset' if relative_root else str(root)
    config.write_text(yaml.safe_dump(settings), encoding='utf-8')
    before = snapshot(tmp_path)
    monkeypatch.chdir(tmp_path)
    assert Path(load_config(config)['root']) == root
    assert main(['--config', str(config), 'init']) == 0
    assert snapshot(tmp_path) == before


def test_explicit_root_overrides_config_selection_for_init(tmp_path):
    root = tmp_path / 'selected'
    unused_config = tmp_path / 'unused/config.yaml'
    assert main(['--config', str(unused_config), 'init', '--root', str(root)]) == 0
    assert Path(load_config(root / 'config.yaml')['root']) == root
    assert not unused_config.parent.exists()


def test_missing_config_initializes_its_parent_and_can_repeat(tmp_path):
    config = tmp_path / 'new profile/config.yaml'
    for _ in range(2):
        assert main(['--config', str(config), 'init']) == 0
        assert Path(load_config(config)['root']) == config.parent
        assert (config.parent / 'data/english.db').is_file()
