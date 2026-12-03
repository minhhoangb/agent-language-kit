import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

@pytest.fixture
def app(tmp_path):
    from lang_tracker.cli import initialize
    from lang_tracker.config import load_config
    from lang_tracker.db import connect
    initialize(tmp_path)
    cfg = load_config(tmp_path)
    db = connect(cfg)
    yield cfg, db
    db.close()
