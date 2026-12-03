"""Đổi mức có xác nhận; nhật ký phục hồi nếu dừng giữa DB và config."""
from contextlib import closing
import json
import uuid
import yaml
from .config import load_config,SKILLS
from .db import connect,insert
from .modules import classes
from .utils import inside,atomic_write,project_lock


def recover_level_change(root):
    journal=inside(root,'data','pending-level.json')
    if not journal.exists():
        return
    with project_lock(root),closing(connect(root)) as con:
        pending=json.loads(journal.read_text(encoding='utf-8'))
        committed=con.execute('SELECT value FROM meta WHERE key="level_change_token"').fetchone()
        if committed and committed[0]==pending['token']:
            atomic_write(inside(root,'config.yaml'),pending['config'])
            print('Đã hoàn tất lần đổi mức bị gián đoạn trước đó.')
        journal.unlink()


def change_level(root,skill,today,direction=1,test_passed=False,confirmed=False):
    if skill not in SKILLS:
        raise ValueError('Kỹ năng không hợp lệ.')
    if direction==1 and not test_passed:
        raise ValueError('Lên cấp cần --test-passed để xác nhận đã qua bài kiểm tra.')
    if not confirmed:
        print('Chưa xác nhận; không thay đổi mức.')
        return False
    recover_level_change(root)
    with project_lock(root),closing(connect(root)) as con:
        cfg=load_config(root)
        old=cfg['levels'][skill]
        index=cfg['level_scale'].index(old)+direction
        if not 0<=index<len(cfg['level_scale']):
            raise ValueError('Không còn mức kế tiếp theo hướng này (A1..C1).')
        new=cfg['level_scale'][index]
        raw=yaml.safe_load(inside(root,'config.yaml').read_text(encoding='utf-8-sig'))
        raw.setdefault('levels',{})[skill]=new
        token=uuid.uuid4().hex
        text=yaml.safe_dump(raw,allow_unicode=True,sort_keys=False)
        journal=inside(root,'data','pending-level.json')
        atomic_write(journal,json.dumps(dict(token=token,config=text),ensure_ascii=False))
        with con:
            insert(con,'level_history',dict(skill=skill,from_level=old,to_level=new,date=today.isoformat(),
                    note='Người học xác nhận đã qua kiểm tra' if direction==1 else 'Người học thấy quá sức, chọn hạ mức'))
            con.execute('INSERT OR REPLACE INTO meta(key,value) VALUES ("level_change_token",?)',(token,))
        atomic_write(inside(root,'config.yaml'),text)
        journal.unlink()
        cfg['levels'][skill]=new
        classes()[skill](con,cfg,today).save_state()
        history=con.execute('SELECT date,skill,from_level,to_level,note FROM level_history ORDER BY id').fetchall()
        atomic_write(inside(root,'progress','level-history.md'),'# Lịch sử mức\n'+''.join(' · '.join(r)+'\n' for r in history))
        print(f'Đã đổi {skill}: {old} → {new}. Lịch sử và các mục lỗi cũ vẫn được giữ.')
        return True
