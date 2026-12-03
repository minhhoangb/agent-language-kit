from datetime import date
import pytest


@pytest.fixture
def tracker(tmp_path):
    from english_tracker.config import initialize
    from english_tracker.db import connect
    cfg = initialize(tmp_path)
    db = connect(cfg)
    yield cfg, db, date(2026, 11, 28)
    db.close()


def feed(tracker, text, today=None):
    from pathlib import Path
    from english_tracker.inbox import ingest
    cfg, db, default_today = tracker
    (Path(cfg['root']) / 'inbox.txt').write_text(text, encoding='utf-8')
    return ingest(cfg, db, today or default_today)
