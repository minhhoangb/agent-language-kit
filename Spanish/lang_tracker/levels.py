"""Đổi mức có xác nhận và phục hồi khi DB/config chưa kịp ghi cùng nhau."""
import json
import uuid
import yaml
from .config import config_text
from .db import insert
from .utils import SKILLS, safe_path, atomic_write

def recover_level_change(db,cfg):
    pending=safe_path(cfg,'data/level_change_pending.json')
    if not pending.exists():
        return False
    data=json.loads(pending.read_text(encoding='utf-8'))
    marker=db.execute('SELECT value FROM meta WHERE key=?',('level_change:'+data['token'],)).fetchone()
    config=safe_path(cfg,'config.yaml')
    if marker:
        current=config.read_text(encoding='utf-8')
        if current not in (data['old'],data['new']):
            raise ValueError('Có lần đổi mức dang dở và config đã sửa tay. Giữ data/level_change_pending.json; đối chiếu old/new trước khi sửa config.')
        atomic_write(config,data['new'])
        print('Đã phục hồi lần đổi mức dang dở; lịch sử DB và config khớp nhau.')
    pending.unlink()
    return bool(marker)

def change_level(db,cfg,skill,today,direction=1,test_passed=False,confirm=input):
    if skill not in SKILLS:
        raise ValueError('Kỹ năng không hợp lệ.')
    if direction==1 and not test_passed:
        raise ValueError('Lên cấp cần --test-passed để xác nhận đã qua bài kiểm tra.')
    scale=cfg['level_scale']
    old=cfg['levels'][skill]
    index=scale.index(old)+direction
    if not 0<=index<len(scale):
        raise ValueError('Đã ở giới hạn mức; không thể đổi tiếp.')
    new=scale[index]
    if confirm(f'Đổi {skill} từ {old} sang {new}? (y/n): ').strip().lower()!='y':
        print('Đã hủy, giữ nguyên mức.')
        return False
    from .backup import backup
    backup(db,cfg,today)
    config=safe_path(cfg,'config.yaml')
    old_text=config.read_text(encoding='utf-8')
    raw=yaml.safe_load(old_text) or {}
    raw['levels']=dict(cfg['levels'])
    raw['levels'][skill]=new
    new_text=config_text(raw)
    token=uuid.uuid4().hex
    pending=safe_path(cfg,'data/level_change_pending.json')
    atomic_write(pending,json.dumps({'token':token,'old':old_text,'new':new_text},ensure_ascii=False))
    with db:
        insert(db,'level_history',{'skill':skill,'from_level':old,'to_level':new,'date':str(today),
            'note':'Người dùng xác nhận đã qua bài kiểm tra.' if direction==1 else 'Người dùng thấy quá sức, xin giảm mức.'})
        db.execute('INSERT INTO meta(key,value) VALUES(?,?)',('level_change:'+token,new))
    recover_level_change(db,cfg)
    cfg['levels'][skill]=new
    safe_path(cfg,skill.title(),new).mkdir(parents=True,exist_ok=True)
    from .modules import MODULES
    MODULES[skill](db,cfg,today).write_state()
    with db:
        pass
    print(f'Đã đổi {skill}: {old} → {new}. Các lỗi chưa sửa vẫn được mang theo.')
    return True

def check_level(db,cfg,skill,today):
    from .modules import MODULES
    checks=MODULES[skill](db,cfg,today).eligibility()
    if cfg['levels'][skill]==cfg['level_scale'][-1]:
        print('Đang ở C1; chưa có mức kế tiếp trong công cụ.')
        return False
    for item in checks:
        print(f'{"ĐẠT" if item["passed"] else "CHƯA ĐẠT"} — {item["label"]}: {item["detail"]}')
    eligible=bool(checks) and all(item['passed'] for item in checks)
    print('Đủ điều kiện làm bài kiểm tra; chưa tự lên cấp.' if eligible else 'Tiếp tục luyện; số liệu chưa đủ điều kiện làm bài kiểm tra.')
    return eligible
