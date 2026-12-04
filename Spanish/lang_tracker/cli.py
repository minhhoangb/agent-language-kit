"""Các lệnh thân thiện bằng tiếng Việt."""
import argparse
import sqlite3
import sys
from pathlib import Path
from .config import TEMPLATES, default_config, load_config, config_text
from .db import connect
from .utils import SKILLS, atomic_write, safe_path, today_for, run_lock

class VietnameseParser(argparse.ArgumentParser):
    def __init__(self,*args,**kwargs):
        kwargs['add_help']=False
        super().__init__(*args,**kwargs)
        self.add_argument('-h','--help',action='help',help='Hiện hướng dẫn và thoát')
        self._positionals.title='Tham số'
        self._optionals.title='Tùy chọn'

    def format_usage(self):
        return super().format_usage().replace('usage:','Cách dùng:',1)

    def format_help(self):
        return super().format_help().replace('usage:','Cách dùng:',1)

    def error(self,message):
        self.print_usage(sys.stderr)
        self.exit(2,f'Tham số chưa đúng: {message}\nDùng --help để xem hướng dẫn.\n')

def initialize(root):
    root = Path(root).resolve()
    cfg = default_config(root)
    cfg['_root'] = root
    for folder in ('data/inbox_archive', 'data/backups', 'reference/rubrics', 'prompts', 'progress'):
        safe_path(cfg, folder).mkdir(parents=True, exist_ok=True)
    for skill in SKILLS:
        for level in cfg['level_scale']:
            safe_path(cfg, skill.title(), level).mkdir(parents=True, exist_ok=True)
    files = {'config.yaml': config_text(cfg), 'inbox.txt': '',
             'reference/error_codes.md': (TEMPLATES / 'error_codes.md').read_text(encoding='utf-8'),
             'reference/rubrics/writing_spanish.md': (TEMPLATES / 'writing_spanish.md').read_text(encoding='utf-8')}
    from .templates import initial_documents
    files.update(initial_documents(load_config(root,warn=lambda _:None) if safe_path(cfg,'config.yaml').exists() else cfg))
    for relative, text in files.items():
        target = safe_path(cfg, relative)
        if not target.exists():
            atomic_write(target, text)
    db = connect(load_config(root))
    db.close()
    print(f'Đã bổ sung thư mục/file còn thiếu tại {root}. Giữ nguyên file có sẵn.')

def doctor(cfg, db):
    problems = []
    if cfg.get('_warnings'):
        problems.append('Cấu hình đang dùng một số giá trị mặc định; xem cảnh báo ở trên và sửa config.yaml khi cần.')
    for name in ('yaml', 'openpyxl'):
        try:
            __import__(name)
        except ImportError:
            problems.append('Thiếu thư viện: ' + name + '; chạy python -m pip install -r requirements.txt')
    for skill in SKILLS:
        for level in cfg['level_scale']:
            if not safe_path(cfg, skill.title(), level).is_dir():
                problems.append(f'Thiếu {skill.title()}/{level}; chạy init.')
    try:
        probe = safe_path(cfg, 'data/.doctor-write.tmp')
        atomic_write(probe, 'kiểm tra ñ')
        probe.unlink()
    except OSError:
        problems.append('Không ghi được thư mục data; kiểm tra quyền thư mục.')
    if db.execute('PRAGMA quick_check').fetchone()[0] != 'ok':
        problems.append('DB hỏng; khôi phục bản sao từ data/backups.')
    for problem in problems:
        print(problem)
    if not problems:
        print('Kiểm tra đạt: cấu hình, thư viện, DB, thư mục và quyền ghi.')
    return problems

def main(root, *, _watch_result=False):
    parser = VietnameseParser(description='Theo dõi học tiếng Tây Ban Nha — lưu dữ liệu ngoại tuyến.')
    commands = parser.add_subparsers(dest='command', required=True, title='Lệnh')
    for name, help_text in [('init', 'Tạo thư mục và cấu hình, giữ nguyên file có sẵn'),
                            ('doctor', 'Kiểm tra cài đặt và dữ liệu'), ('ingest', 'Nhận kết quả trong inbox.txt'),
                            ('status','Xem tổng quan học tập'),('plan','Tạo kế hoạch tuần'),
                            ('export','Xuất Excel để xem/lọc'),('backup','Sao lưu DB'),
                            ('watch','Tự xử lý inbox sau khi lưu ổn định')]:
        commands.add_parser(name, help=help_text, description=help_text)
    state=commands.add_parser('state',help='Tạo bộ nhớ ngắn cho AI',description='Sinh state.md ở mức hiện tại; all là tất cả kỹ năng.')
    state.add_argument('skill',choices=(*SKILLS,'all'),help='Kỹ năng hoặc all')
    context = commands.add_parser('context', help='Tạo một file context theo kỹ năng', description='Làm mới state và ghép prompt/tham chiếu cần thiết vào một file.')
    context.add_argument('skill', choices=SKILLS, help='Kỹ năng cần đóng gói')
    report=commands.add_parser('report',help='Báo cáo tháng',description='So sánh một tháng với tháng trước.')
    report.add_argument('month',help='Tháng dạng YYYY-MM')
    report.add_argument('--level',choices=('A1','A2','B1','B2','C1'),help='Chỉ tổng hợp dữ liệu được ghi ở mức này')
    check=commands.add_parser('check-level',help='Kiểm tra điều kiện làm bài kiểm tra',description='In từng điều kiện, không tự lên cấp.')
    check.add_argument('skill',choices=SKILLS,help='Kỹ năng cần kiểm tra')
    for name,description in [('promote','Lên một mức sau khi qua bài kiểm tra'),('demote','Giảm một mức nếu thấy quá sức')]:
        change=commands.add_parser(name,help=description,description=description+'; luôn hỏi y/n.')
        change.add_argument('skill',choices=SKILLS,help='Kỹ năng cần đổi mức')
        if name=='promote':
            change.add_argument('--test-passed',action='store_true',help='Xác nhận đã qua bài kiểm tra (bắt buộc)')
    args = parser.parse_args()
    try:
        if args.command == 'init':
            cfg=default_config(root)
            cfg['_root']=Path(root).resolve()
            with run_lock(cfg):
                initialize(root)
            return 0
        cfg = load_config(root)
        if not safe_path(cfg, 'data/tracker.db').exists():
            raise ValueError('Chưa khởi tạo. Chạy python tracker.py init trước.')
        if args.command=='watch':
            from .watch import watch
            def receive():
                previous=sys.argv
                try:
                    sys.argv=[previous[0],'ingest']
                    result=main(root, _watch_result=True)
                    return result['inbox_snapshot'] if isinstance(result,dict) else None
                finally:
                    sys.argv=previous
            watch(root,receive)
            return 0
        with run_lock(cfg):
            db = connect(cfg)
            try:
                from .levels import recover_level_change
                if recover_level_change(db,cfg):
                    cfg=load_config(root)
                today=today_for(cfg)
                if args.command == 'doctor':
                    return 1 if doctor(cfg, db) else 0
                if args.command == 'context':
                    from .context import create_context
                    print('Đã tạo context: ' + str(create_context(cfg, db, today, args.skill)))
                    return 0
                from .modules import MODULES
                from .modules.grammar import Grammar
                from .modules.vocabulary import Vocabulary
                with db:
                    Grammar(db,cfg,today).refresh()
                    Vocabulary(db,cfg,today).refresh()
                if args.command=='ingest':
                    from .inbox import ingest
                    from .backup import backup
                    from .export_excel import export_all
                    backup(db,cfg,today,automatic=True)
                    result=ingest(cfg,db,today)
                    export_all(db,cfg)
                    return result if _watch_result else (1 if result['errors'] else 0)
                if args.command=='state':
                    for skill in SKILLS if args.skill=='all' else (args.skill,):
                        path,text=MODULES[skill](db,cfg,today).write_state()
                        print(text)
                        print(f'Đã lưu: {path}')
                    db.commit()
                elif args.command=='status':
                    from .reports import status
                    print(status(db,cfg,today))
                elif args.command in {'plan','report'}:
                    from .reports import make_plan,make_report
                    path,text=make_plan(db,cfg,today) if args.command=='plan' else make_report(db,cfg,args.month,today,level=args.level)
                    print(text)
                    print(f'Đã lưu: {path}')
                    if args.command=='plan':
                        print(f'Bản tiếng Anh để dán cho AI: {path.with_name(path.stem+"-ai.md")}')
                elif args.command=='check-level':
                    from .levels import check_level
                    check_level(db,cfg,args.skill,today)
                elif args.command in {'promote','demote'}:
                    from .levels import change_level
                    change_level(db,cfg,args.skill,today,direction=1 if args.command=='promote' else -1,
                                 test_passed=getattr(args,'test_passed',False))
                elif args.command=='export':
                    from .export_excel import export_all
                    print(f'Đã xuất {len(export_all(db,cfg))} file Excel.')
                elif args.command=='backup':
                    from .backup import backup
                    print(f'Đã sao lưu: {backup(db,cfg,today)}')
                return 0
            finally:
                db.close()
    except sqlite3.Error as exc:
        print(f'Không mở/ghi được DB: {exc}. Dừng để bảo vệ dữ liệu. Xem data/backups/ để khôi phục; giữ bản DB hiện tại trước khi thay.')
        return 1
    except (OSError, ValueError) as exc:
        print(f'Không hoàn thành: {exc}. Dữ liệu inbox được giữ nếu chưa xử lý xong.')
        return 1
    except (EOFError,KeyboardInterrupt):
        print('\nĐã hủy lệnh theo yêu cầu, dữ liệu đã lưu được giữ nguyên.')
        return 1
