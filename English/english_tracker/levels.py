"""Đổi cấp do người dùng xác nhận; phục hồi khi DB/config ghi gián đoạn."""
import json
from pathlib import Path
import yaml
from .utils import LEVELS, atomic_write
from .coordination import coordinated, project_lock
from .config import refresh_config


@coordinated
def recover_pending(cfg, db):
    pending = db.execute("SELECT value FROM meta WHERE key='pending_level'").fetchone()
    if not pending: return False
    change = json.loads(pending[0])
    # Ý định đã commit cùng lịch sử; chạy lại hoàn tất file còn thiếu.
    from .config import load_config
    fresh = load_config(change['path'])
    raw = yaml.safe_load(Path(change['path']).read_text(encoding='utf-8-sig'))
    if not isinstance(raw.get('levels'), dict): raw['levels'] = fresh['levels']
    raw['levels'][change['skill']] = change['to']
    atomic_write(change['path'], yaml.safe_dump(raw, allow_unicode=True, sort_keys=False))
    cfg.update(load_config(change['path']))
    from .modules import available_modules
    from datetime import date
    module = available_modules(cfg, db, date.fromisoformat(change['date']))[change['skill']]
    module.refresh()
    atomic_write(Path(cfg['root']) / change['skill'].title() / change['to'] / 'state.md', module.state())
    write_history(cfg, db)
    with db:
        db.execute("DELETE FROM meta WHERE key='pending_level'")
    return True


@coordinated
def write_history(cfg, db):
    history = '\n'.join(f'- {r["date"]}: {r["skill"]} {r["from_level"]} → {r["to_level"]}: {r["note"]}' for r in db.execute('SELECT * FROM level_history ORDER BY id'))
    atomic_write(Path(cfg['root']) / 'progress/level-history.md', '# Lịch sử mức\n' + history + '\n')


def change_level(cfg, db, today, skill, upward, test_passed=False, confirm=input):
    if upward and not test_passed:
        raise ValueError('Lên cấp cần cờ --test-passed để xác nhận đã qua bài kiểm tra.')
    with project_lock(cfg['root']):
        refresh_config(cfg)
        recover_pending(cfg, db)
        previous = cfg['levels'][skill]
        index = LEVELS.index(previous) + (1 if upward else -1)
        if not 0 <= index < len(LEVELS):
            raise ValueError('Đã ở mức ' + ('cao nhất C1.' if upward else 'thấp nhất A1.'))
        target = LEVELS[index]
        from .modules import available_modules
        checks = available_modules(cfg, db, today)[skill].eligibility()
        for name, passed, detail in checks: print(f'{"Đạt" if passed else "Chưa đạt"}: {name}: {detail}')
    # User input must not keep other commands locked out.
    if confirm(f'Đổi {skill} từ {previous} lên/xuống {target}? (y/n): ').strip().lower() != 'y':
        print('Đã hủy, giữ mức hiện tại.'); return False
    with project_lock(cfg['root']):
        refresh_config(cfg)
        recover_pending(cfg, db)
        if cfg['levels'][skill] != previous:
            raise ValueError('Mức kỹ năng đã thay đổi trong lúc chờ xác nhận; chạy lại lệnh để xác nhận mức mới.')
        path = Path(cfg['_path'])
        change = dict(path=str(path), skill=skill, to=target, date=today.isoformat())
        note = 'Người dùng xác nhận đã qua bài kiểm tra' if upward else 'Người dùng thấy quá sức'
        from .backup import backup
        db.commit()
        backup(cfg, db, today)
        with db:
            db.execute('INSERT INTO level_history(skill,from_level,to_level,date,note) VALUES(?,?,?,?,?)', (skill, previous, target, today.isoformat(), note))
            db.execute("INSERT INTO meta(key,value) VALUES('pending_level',?)", (json.dumps(change, ensure_ascii=False),))
        recover_pending(cfg, db)
    print(f'Đã đổi {skill}: {previous} → {target}.')
    return True
