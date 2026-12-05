"""Giao diện dòng lệnh tiếng Việt; nghiệp vụ nằm trong package."""
import argparse
from contextlib import closing, nullcontext
import importlib.util
import sqlite3
import sys
import tempfile
import time
import warnings
from pathlib import Path
from .config import initialize, load_config, refresh_config
from .coordination import coordinated, project_lock, ProjectBusy
from .db import connect
from .utils import SKILLS, LEVELS, atomic_write, local_today


def doctor(cfg):
    problems = []
    for name in ('yaml', 'openpyxl'):
        if importlib.util.find_spec(name) is None:
            problems.append('Thiếu ' + name + ': chạy python -m pip install -r requirements.txt')
    root = Path(cfg['root'])
    for directory in ('data', 'data/backups', 'data/inbox_archive', 'reference/rubrics', 'prompts', 'progress'):
        if not (root / directory).is_dir(): problems.append('Thiếu thư mục ' + directory + ': chạy init')
    for skill in SKILLS:
        for level in LEVELS:
            if not (root / skill.title() / level).is_dir(): problems.append(f'Thiếu {skill}/{level}: chạy init')
    for filename in ('inbox.txt', 'reference/error_codes.md'):
        if not (root / filename).is_file(): problems.append('Thiếu ' + filename + ': chạy init')
    try:
        for folder in (root, root/'data', root/'progress'):
            with tempfile.TemporaryFile(dir=folder): pass
        with closing(connect(cfg)) as db:
            if db.execute('PRAGMA quick_check').fetchone()[0] != 'ok': problems.append('DB hỏng: khôi phục từ data/backups')
        local_today(cfg)
    except (OSError, ValueError, sqlite3.Error) as exc:
        problems.append(str(exc))
    print('\n'.join(problems) if problems else 'Mọi kiểm tra đều ổn: cấu hình, DB, thư viện và quyền ghi.')
    return 1 if problems else 0


def write_states(cfg, db, today, skill):
    from .modules import available_modules, refresh_modules
    with db: refresh_modules(cfg, db, today)
    modules = available_modules(cfg, db, today)
    for name in modules if skill == 'all' else [skill]:
        text = modules[name].state()
        if len(text.split()) >= cfg['system']['state_word_limit']:
            raise ValueError(f'State {name} quá dài; giảm giới hạn danh sách trong config.yaml.')
        atomic_write(Path(cfg['root']) / name.title() / cfg['levels'][name] / 'state.md', text)
        print(text)


@coordinated
def run_ingest(cfg, db, today):
    from .inbox import ingest
    from .backup import backup
    from .export_excel import export_all
    from .levels import recover_pending
    refresh_config(cfg)
    with closing(connect(cfg)) if db is None else nullcontext(db) as active_db:
        recover_pending(cfg, active_db)
        backup(cfg, active_db, today)
        result = ingest(cfg, active_db, today)
        print('Đã thêm: ' + (', '.join(f'{k}: {v}' for k, v in result['added'].items()) or '0'))
        print(f'Dòng lỗi: {result["errors"]}; đã có, bỏ qua: {result["duplicates"]}')
        if result['errors']: print('Sửa dòng còn lại trong inbox.txt; xem data/inbox_errors.txt để biết lý do.')
        for message in result['messages'] + export_all(cfg, active_db): print(message)
        return result


def file_signature(path):
    info = path.stat()
    return info.st_mtime_ns, info.st_size


def watch(cfg, db=None, clock=time.monotonic, sleep=time.sleep):
    path = Path(cfg['root']) / 'inbox.txt'
    observed = None; processed = None; changed = clock()
    print('Đang theo dõi inbox.txt; lưu file rồi chờ đủ thời gian ổn định. Nhấn Ctrl+C để thoát.')
    try:
        while True:
            signature = file_signature(path)
            now = clock()
            if signature != observed: observed, changed = signature, now
            if signature != processed and now - changed >= cfg['system']['watch_quiet_seconds']:
                try:
                    result = run_ingest(cfg, db, local_today(cfg))
                except ProjectBusy as exc:
                    print(str(exc))
                else:
                    processed = result['inbox_signature']
                    if processed is not None: observed = processed
            sleep(cfg['system']['watch_poll_seconds'])
    except KeyboardInterrupt:
        print('\nĐã dừng theo dõi; dữ liệu được giữ nguyên.')
    return 0


def status(cfg, db, today):
    from .modules import available_modules, refresh_modules
    with db: refresh_modules(cfg, db, today)
    modules = available_modules(cfg, db, today)
    print('Mức từng kỹ năng: ' + ', '.join(f'{s.title()} {cfg["levels"][s]}' for s in SKILLS))
    days = modules['writing'].metrics(modules['writing'].sessions())['streak']
    print(f'Chuỗi ngày Writing: {days} ngày')
    counts = {r[0]:r[1] for r in db.execute('SELECT status,COUNT(*) FROM error_items GROUP BY status')}
    print('Mục lỗi: ' + ', '.join(f'{s}={counts.get(s,0)}' for s in ('NEW','ACTIVE','PRACTICING','FIXED','REOPENED')))
    due = modules['vocabulary'].plan_items()['due']
    print('Từ đến hạn: ' + ', '.join(f'{mode}={sum(w["due_"+mode]<=today.isoformat() for w in due)}' for mode in ('recognize','use')))
    return 0


def parser_for_cli():
    parser = argparse.ArgumentParser(description='Theo dõi học tiếng Anh, lưu dữ liệu tại máy.', epilog='Ví dụ: python tracker.py state writing')
    parser.add_argument('--config', type=Path, help='Đường dẫn config.yaml (đặt trước tên lệnh; mặc định tại thư mục chương trình)')
    sub = parser.add_subparsers(dest='command', required=True, title='Các lệnh')
    init = sub.add_parser('init', help='Tạo cấu trúc còn thiếu', description='Khởi tạo, không ghi đè file đang có.')
    init.add_argument('--root', type=Path, default=None, help='Thư mục gốc; mặc định thư mục chương trình, hoặc root trong --config được chỉ định rõ')
    for command, text in [('doctor','Kiểm tra cài đặt'), ('ingest','Nhập kết quả từ inbox.txt'), ('watch','Tự nhập khi inbox thay đổi'), ('status','Xem tổng quan tiến bộ'), ('plan','Sinh kế hoạch tuần'), ('export','Xuất lại Excel'), ('backup','Sao lưu DB')]:
        sub.add_parser(command, help=text, description=text)
    state = sub.add_parser('state', help='Tạo trạng thái ngắn cho AI', description='Tạo state.md tại mức hiện tại.')
    state.add_argument('skill', choices=[*SKILLS,'all'], help='Kỹ năng hoặc all')
    context = sub.add_parser('context', help='Tạo một file context theo kỹ năng', description='Làm mới state và ghép prompt/tham chiếu cần thiết vào một file.')
    context.add_argument('skill', choices=SKILLS, help='Kỹ năng cần đóng gói')
    report = sub.add_parser('report', help='Báo cáo tháng', description='So tháng này với tháng trước.')
    report.add_argument('month', help='Tháng YYYY-MM, ví dụ 2026-11')
    report.add_argument('--level', choices=LEVELS, help='Chỉ tính dữ liệu của mức này')
    for name in ('check-level','promote','demote'):
        cmd = sub.add_parser(name, help={'check-level':'Kiểm tra điều kiện lên cấp','promote':'Lên một cấp sau bài kiểm tra','demote':'Hạ một cấp nếu quá sức'}[name], description='Mỗi kỹ năng có mức và điều kiện riêng; đổi cấp cần xác nhận y/n.')
        cmd.add_argument('skill', choices=SKILLS, help='Tên kỹ năng')
        if name == 'promote': cmd.add_argument('--test-passed', action='store_true', help='Xác nhận bạn đã qua bài kiểm tra')
    return parser


def main(argv=None):
    args = parser_for_cli().parse_args(argv)
    config = args.config or Path(__file__).resolve().parents[1] / 'config.yaml'
    try:
        if args.command == 'init':
            root = args.root
            if root is None:
                root = load_config(config)['root'] if args.config is not None and config.exists() else config.parent
            cfg = initialize(root)
            print('Đã khởi tạo tại ' + cfg['root']); return 0
        with warnings.catch_warnings(record=True) as notices:
            warnings.simplefilter('always'); cfg = load_config(config)
        for warning in notices: print('Cảnh báo: ' + str(warning.message))
        if args.command == 'watch': return watch(cfg)
        if args.command in ('promote', 'demote'):
            # Open/migrate under the lock, then let change_level release it for y/n.
            with project_lock(cfg['root']):
                refresh_config(cfg)
                db = connect(cfg)
            with closing(db):
                from .levels import change_level
                change_level(cfg, db, local_today(cfg), args.skill, args.command == 'promote', getattr(args, 'test_passed', False), input)
            return 0
        return execute(cfg, args, notices)
    except ProjectBusy as exc:
        print(str(exc), file=sys.stderr); return 1
    except sqlite3.Error as exc:
        print(f'Không mở/ghi được DB: {exc}. Giữ inbox; kiểm tra data/backups để khôi phục.', file=sys.stderr); return 1
    except (ValueError, OSError, UnicodeError, EOFError) as exc:
        print(f'Chưa hoàn tất: {exc}. Dòng inbox chưa dọn sẽ được nhận lại an toàn.', file=sys.stderr); return 1
    except KeyboardInterrupt:
        print('\nĐã dừng; dòng chưa xử lý vẫn nằm trong inbox.'); return 0


@coordinated
def execute(cfg, args, notices):
    refresh_config(cfg)
    if args.command == 'doctor': return max(doctor(cfg), int(bool(notices)))
    today = local_today(cfg)
    with closing(connect(cfg)) as db:
        from .levels import recover_pending, change_level
        recover_pending(cfg, db)
        if args.command == 'context':
            from .context import create_context
            print('Đã tạo context: ' + str(create_context(cfg, db, today, args.skill)))
            return 0
        if args.command == 'ingest': run_ingest(cfg, db, today); return 0
        if args.command == 'status': return status(cfg, db, today)
        if args.command == 'state': write_states(cfg, db, today, args.skill); return 0
        if args.command == 'backup':
            from .backup import backup
            print('Đã sao lưu: ' + str(backup(cfg, db, today, force=True))); return 0
        if args.command == 'export':
            from .export_excel import export_all
            print('\n'.join(export_all(cfg, db)) or 'Chưa có dữ liệu để xuất.'); return 0
        if args.command in ('plan','report'):
            from .reports import weekly_plan, monthly_report
            with db: print(weekly_plan(cfg, db, today) if args.command=='plan' else monthly_report(cfg, db, today, args.month, args.level))
            return 0
        from .modules import available_modules, refresh_modules
        with db: refresh_modules(cfg, db, today)
        if args.command == 'check-level':
            if cfg['levels'][args.skill] == 'C1': print('Đã đạt C1, mức cao nhất được theo dõi.'); return 0
            checks = available_modules(cfg, db, today)[args.skill].eligibility()
            for name, passed, detail in checks: print(f'{"Đạt" if passed else "Chưa đạt"}: {name}: {detail}')
            print('Đủ điều kiện làm bài kiểm tra.' if all(c[1] for c in checks) else 'Tiếp tục luyện các điều kiện chưa đạt.')
            return 0
