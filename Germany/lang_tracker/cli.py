"""Các lệnh dành cho người học, không cần biết lập trình."""
import argparse
from contextlib import closing
from pathlib import Path
import sqlite3
import sys
import time
import yaml
from .config import defaults, load_config, RESOURCES, SKILLS
from .db import connect
from .utils import inside, atomic_write, today_in_zone, project_lock


class VietnameseParser(argparse.ArgumentParser):
    """Hướng dẫn và lỗi sử dụng bằng tiếng Việt."""
    def __init__(self,*args,**kwargs):
        kwargs['add_help']=False
        super().__init__(*args,**kwargs)
        self._positionals.title='Tham số và lệnh'
        self._optionals.title='Tùy chọn'
        self.add_argument('-h','--help',action='help',help='Xem hướng dẫn rồi thoát')

    def format_help(self):
        return super().format_help().replace('usage:','Cách dùng:')

    def error(self,message):
        self.print_help(sys.stderr)
        self.exit(2,'\nLỗi: tham số hoặc lệnh chưa đúng. Kiểm tra tên kỹ năng và lựa chọn trong hướng dẫn.\n')


def initialize(root):
    root = Path(root).resolve()
    root.mkdir(parents=True, exist_ok=True)
    cfg = defaults(root)
    for folder in ['data/inbox_archive','data/backups','reference/rubrics','prompts','progress']:
        inside(root,folder).mkdir(parents=True, exist_ok=True)
    for skill in SKILLS:
        for level in cfg['level_scale']:
            inside(root,skill.title(),level).mkdir(parents=True,exist_ok=True)
    initial = {'config.yaml':yaml.safe_dump(cfg,allow_unicode=True,sort_keys=False), 'inbox.txt':''}
    from .materials import initial_materials
    initial.update(initial_materials())
    for resource,dest in [('error_codes.md','reference/error_codes.md'),('writing_german.md','reference/rubrics/writing_german.md')]:
        initial[dest] = (RESOURCES / resource).read_text(encoding='utf-8-sig')
    for dest,text in initial.items():
        path = inside(root,dest)
        if not path.exists():
            atomic_write(path,text)
    with closing(connect(root)):
        pass
    print(f'Đã chuẩn bị thư mục {root}. File có sẵn được giữ nguyên.')


def doctor(root):
    cfg = load_config(root)
    issues = []
    for name in ['yaml','openpyxl']:
        try:
            __import__(name)
        except ImportError:
            issues.append(f'Thiếu {name}: chạy python -m pip install -r requirements.txt')
    with closing(connect(root)) as con:
        print('DB: '+con.execute('PRAGMA quick_check').fetchone()[0])
    for skill in SKILLS:
        for level in cfg['level_scale']:
            if not inside(root,skill.title(),level).is_dir():
                issues.append(f'Thiếu {skill.title()}/{level}: chạy init')
    probe = inside(root,'data','.doctor.tmp')
    try:
        atomic_write(probe,'kiểm tra ä ö ü ß tiếng Việt')
    finally:
        probe.unlink(missing_ok=True)
    print('\n'.join(issues) if issues else 'Cấu hình, thư viện, thư mục và quyền ghi: tốt.')
    return 1 if issues else 0


def watch(get_stamp,ingest_action,quiet=3,poll=1,sleep=time.sleep,clock=time.monotonic):
    """Chờ file yên đủ lâu; kiểm thử không phải chờ thời gian thật."""
    last=get_stamp()
    changed=None
    print('Đang theo dõi inbox; lưu file để nhập. Ctrl+C để thoát.')
    try:
        while True:
            now=clock()
            stamp=get_stamp()
            if stamp!=last:
                last,changed=stamp,now
            if changed is not None and now-changed>=quiet:
                triggering_stamp=stamp
                ingest_action()
                after=get_stamp()
                last=after
                # Cả việc ingest tự dọn file cũng có thể đổi stamp; lượt kiểm tra rỗng là an toàn.
                changed=clock() if after!=triggering_stamp else None
            sleep(poll)
    except KeyboardInterrupt:
        print('Đã dừng theo dõi. Dữ liệu vẫn được giữ.')


def main(argv=None):
    for stream in (sys.stdout,sys.stderr):
        if hasattr(stream,'reconfigure'):
            stream.reconfigure(encoding='utf-8')
    parser = VietnameseParser(description='Theo dõi học tiếng Đức, dữ liệu riêng trong Germany.')
    subs = parser.add_subparsers(dest='command',required=True)
    for name,helptext in [('init','Tạo cấu trúc còn thiếu, giữ file có sẵn'),('doctor','Kiểm tra cài đặt'),('ingest','Nhận kết quả từ inbox.txt'),
                          ('status','Xem tổng quan sáu kỹ năng'),('plan','Tạo kế hoạch tuần ngắn'),
                          ('export','Xuất lại Excel mọi mức có dữ liệu'),('backup','Sao lưu DB nhất quán'),('watch','Tự nhập inbox khi file ngừng thay đổi ít nhất 3 giây')]:
        subs.add_parser(name,help=helptext,description=helptext)
    state_parser = subs.add_parser('state',help='Tạo bộ nhớ ngắn cho AI',description='Tạo state.md ở mức hiện tại, đồng thời in để sao chép.')
    state_parser.add_argument('skill',choices=list(SKILLS)+['all'],help='Kỹ năng cần xem')
    context_parser = subs.add_parser('context', help='Tạo một file context theo kỹ năng', description='Làm mới state và ghép prompt/tham chiếu cần thiết vào một file.')
    context_parser.add_argument('skill', choices=SKILLS, help='Kỹ năng cần đóng gói')
    report_parser=subs.add_parser('report',help='Báo cáo tháng, so với tháng trước',description='Tạo báo cáo tháng dưới một trang.')
    report_parser.add_argument('month',help='Tháng dạng YYYY-MM')
    check_parser=subs.add_parser('check-level',help='Xem từng điều kiện làm bài kiểm tra lên cấp',description='Chỉ kiểm tra số liệu, không tự lên cấp.')
    check_parser.add_argument('skill',choices=SKILLS,help='Kỹ năng')
    for command in ('promote','demote'):
        sub=subs.add_parser(command,help='Lên một mức' if command=='promote' else 'Hạ một mức',description='Đổi mức sau khi xác nhận y/n; giữ lịch sử và lỗi cũ.')
        sub.add_argument('skill',choices=SKILLS,help='Kỹ năng')
        if command=='promote':
            sub.add_argument('--test-passed',action='store_true',help='Xác nhận đã qua bài kiểm tra')
    args = parser.parse_args(argv)
    root = Path(__file__).resolve().parent.parent
    try:
        from .levels import recover_level_change
        recover_level_change(root)
        if args.command == 'init':
            initialize(root)
        elif args.command == 'doctor':
            return doctor(root)
        elif args.command == 'context':
            from .context import create_context
            cfg = load_config(root)
            with project_lock(root), closing(connect(root)) as con:
                print('Đã tạo context: ' + str(create_context(cfg, con, today_in_zone(cfg), args.skill)))
        elif args.command == 'ingest':
            from .inbox import ingest
            cfg = load_config(root)
            ingest(root,today_in_zone(cfg))
        elif args.command == 'state':
            from .modules import refresh,classes
            cfg = load_config(root)
            today = today_in_zone(cfg)
            registry = classes()
            with project_lock(root),closing(connect(root)) as con:
                with con:
                    refresh(con,cfg,today)
                for skill in registry if args.skill=='all' else [args.skill]:
                    print(registry[skill](con,cfg,today).save_state())
        else:
            from .modules import refresh,classes
            from .levels import change_level
            from .reports import plan,report,status
            from .backup import backup
            from .export_excel import export_all
            cfg=load_config(root)
            today=today_in_zone(cfg)
            if args.command in ('promote','demote'):
                if args.command=='promote' and not args.test_passed:
                    raise ValueError('Cần --test-passed: chỉ dùng khi bạn đã qua bài kiểm tra.')
                answer=input(f'Bạn chắc muốn đổi mức {args.skill}? (y/n): ').strip().lower()
                change_level(root,args.skill,today,direction=1 if args.command=='promote' else -1,
                             test_passed=getattr(args,'test_passed',False),confirmed=answer=='y')
            elif args.command=='watch':
                from .inbox import ingest
                path=inside(root,'inbox.txt')
                stamp=lambda:(path.stat().st_mtime_ns,path.stat().st_size) if path.exists() else None
                def action():
                    try:
                        ingest(root,today_in_zone(load_config(root)))
                    except (OSError,ValueError,sqlite3.DatabaseError) as exc:
                        print(f'Chưa nhập được: {exc}. Inbox còn nguyên phần chưa xử lý.')
                watch(stamp,action,cfg['system']['watch_quiet_seconds'],cfg['system']['watch_poll_seconds'])
            elif args.command=='backup':
                with project_lock(root):
                    print('Đã sao lưu: '+str(backup(root,cfg,today)))
            elif args.command=='export':
                with project_lock(root):
                    print(f'Đã xuất {len(export_all(root,cfg))} file Excel.')
            else:
                with project_lock(root),closing(connect(root)) as con:
                    with con:
                        refresh(con,cfg,today)
                    if args.command=='status':
                        print(status(con,cfg,today))
                    elif args.command=='plan':
                        print(plan(con,cfg,today))
                    elif args.command=='report':
                        print(report(con,cfg,today,args.month))
                    elif args.command=='check-level':
                        results=classes()[args.skill](con,cfg,today).eligibility()
                        for label,ok,details in results:
                            print(('ĐẠT' if ok else 'CHƯA ĐẠT')+f' · {label}: {details}')
                        print('Đủ điều kiện làm bài kiểm tra.' if all(ok for _,ok,_ in results) else 'Chưa đủ điều kiện; đây là gợi ý, không tự đổi mức.')
        return 0
    except sqlite3.DatabaseError as exc:
        print(f'Không thể ghi/mở DB: {exc}. Inbox được giữ nếu chưa xử lý xong. Nếu DB hỏng, khôi phục từ data/backups/.')
    except (ValueError,OSError,UnicodeError,EOFError) as exc:
        print(f'Không thể hoàn tất: {exc}')
    return 1
