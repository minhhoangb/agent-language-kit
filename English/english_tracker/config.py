"""Cấu hình và khởi tạo; không ghi đè nội dung đã có."""
from copy import deepcopy
from pathlib import Path
import warnings
import yaml
from .utils import LEVELS, SKILLS, atomic_write

DEFAULTS = {
    'root': r'D:\Language\English', 'timezone': 'Asia/Ho_Chi_Minh', 'week_starts_on': 'monday',
    'levels': dict(grammar='A2', vocabulary='A2', reading='A2', writing='A2', listening='A1', speaking='A1'),
    'weekly_plan': {'minutes_per_day': 60, 'min_daily_writing_sentences': 3, 'level_weight': 2, 'weakness_weight': 1, 'minimum_minutes_per_skill': 1},
    'grammar': {'active_after_fails': 2, 'fixed_after_weeks_clean': 4, 'fixed_min_exercise_accuracy': .9, 'fixed_min_passes': 2, 'pass_spacing_days': 7,
                'priority': dict(w_fail_30d=2, w_fail_7d=3, bonus_reopened=5, bonus_severity2=2, penalty_clean_14d=3),
                'weekly_top_n': 3, 'vocab_top_n': 5, 'promote': dict(max_active_items=5, min_exercise_accuracy=.8, consecutive_weeks=3)},
    'vocabulary': {'leitner_intervals_days': [1, 3, 7, 14, 30], 'weekly_new_words_max': 10, 'promote_targets': dict(A1=150, A2=300, B1=600, B2=1000), 'consecutive_weeks': 3, 'usable_box': 3, 'state_due_limit': 5},
    'reading': dict(ok_unknown_word_ratio=[.02, .05], promote_min_accuracy=.8, promote_consecutive_texts=3, easy_unknown_ratio=.02, weekly_texts=2, recent_texts=5),
    'writing': {'dimensions': ['grammar', 'vocabulary', 'naturalness', 'clarity', 'logic', 'cohesion'], 'score_scale': [1, 4], 'good_score': 3, 'good_streak_sessions': 3, 'recurring_issue_sessions': 2, 'promote_min_score': 3, 'promote_window_sessions': 5, 'errors_per_100_words_max': dict(A1=12, A2=9, B1=6, B2=4), 'recent_sessions': 5, 'state_issues_limit': 5, 'sentence_exercise_minutes': 10, 'paragraph_exercise_minutes': 25},
    'listening': dict(promote_main_idea_min=70, promote_consecutive_sessions=3, remind_after_days=3),
    'speaking': dict(promote_min_score=3, promote_window_sessions=4),
    'system': dict(backup_keep=14, watch_quiet_seconds=3, watch_poll_seconds=1, state_word_limit=350, max_report_words=650),
}


def _merge(default, given, prefix=''):
    result = deepcopy(given) if isinstance(given, dict) else {}
    for key, value in default.items():
        name = prefix + key
        if key not in result:
            warnings.warn(f'Thiếu {name}; dùng mặc định.', stacklevel=2)
            result[key] = deepcopy(value)
        elif isinstance(value, dict):
            result[key] = _merge(value, result[key], name + '.')
        else:
            item = result[key]
            valid = isinstance(item, type(value)) if not isinstance(value, (int, float)) else isinstance(item, (int, float)) and not isinstance(item, bool)
            if isinstance(value, (int, float)):
                valid = valid and item >= 0 and item != float('inf') and item == item
                if isinstance(value, int):
                    valid = valid and isinstance(item, int)
                if value > 0:
                    valid = valid and item > 0
            if not valid:
                warnings.warn(f'{name} sai kiểu/giá trị; dùng mặc định.', stacklevel=2)
                result[key] = deepcopy(value)
    return result


def load_config(path):
    path = Path(path)
    try:
        given = yaml.safe_load(path.read_text(encoding='utf-8-sig'))
    except FileNotFoundError as exc:
        launcher = Path(__file__).resolve().parents[1] / 'run.bat'
        raise ValueError(f'Không tìm thấy tệp cấu hình {path}. Nếu đang ở sai thư mục, hãy chạy: & "{launcher}" --help. Kiểm tra lại đường dẫn --config trước khi nhập dữ liệu.') from exc
    except (OSError, yaml.YAMLError) as exc:
        raise ValueError(f'Không đọc được {path}: {exc}. Sửa config trước khi ghi dữ liệu.') from exc
    if not isinstance(given, dict):
        raise ValueError('config.yaml phải là bảng khóa: giá trị; chưa ghi dữ liệu.')
    cfg = _merge(DEFAULTS, given)
    display_max = DEFAULTS['vocabulary']['state_due_limit']
    if cfg['vocabulary']['state_due_limit'] > display_max:
        warnings.warn(f'vocabulary.state_due_limit tối đa {display_max}; giảm phần hiển thị, giữ nguyên kho từ và lịch ôn.')
        cfg['vocabulary']['state_due_limit'] = display_max
    if not isinstance(given.get('root'), str) or not given['root'].strip():
        raise ValueError('root bị thiếu hoặc sai; cần đường dẫn đúng để tránh ghi nhầm dữ liệu.')
    for skill in SKILLS:
        if cfg['levels'][skill] not in LEVELS:
            warnings.warn(f'levels.{skill} không hợp lệ; dùng {DEFAULTS["levels"][skill]}.')
            cfg['levels'][skill] = DEFAULTS['levels'][skill]
    if cfg['week_starts_on'] not in ('monday', 'sunday'):
        warnings.warn('week_starts_on không hợp lệ; dùng monday.')
        cfg['week_starts_on'] = 'monday'
    intervals = cfg['vocabulary']['leitner_intervals_days']
    if len(intervals) != 5 or any(type(v) is not int or v < 1 for v in intervals):
        warnings.warn('vocabulary.leitner_intervals_days cần 5 số ngày dương; dùng mặc định.')
        cfg['vocabulary']['leitner_intervals_days'] = [1, 3, 7, 14, 30]
    for section, key, expected in [('writing', 'dimensions', DEFAULTS['writing']['dimensions']), ('writing', 'score_scale', [1, 4])]:
        if cfg[section][key] != expected:
            warnings.warn(f'{section}.{key} phải theo rubric đặc tả; dùng mặc định.')
            cfg[section][key] = deepcopy(expected)
    ratio = cfg['reading']['ok_unknown_word_ratio']
    if len(ratio) != 2 or any(type(v) not in (int, float) for v in ratio) or not 0 <= ratio[0] <= ratio[1] <= 1:
        warnings.warn('reading.ok_unknown_word_ratio sai; dùng mặc định.')
        cfg['reading']['ok_unknown_word_ratio'] = [.02, .05]
    for section, key in [('grammar', 'fixed_min_exercise_accuracy'), ('reading', 'promote_min_accuracy')]:
        if cfg[section][key] > 1:
            warnings.warn(f'{section}.{key} phải từ 0 đến 1; dùng mặc định.')
            cfg[section][key] = DEFAULTS[section][key]
    root = Path(cfg['root']).expanduser()
    cfg['root'] = str(root if root.is_absolute() else (path.parent / root).resolve())
    cfg['_path'] = str(path.resolve())
    return cfg


def refresh_config(cfg):
    """Reload only after acquiring the selected root's lock."""
    fresh = load_config(cfg['_path'])
    if Path(fresh['root']).resolve() != Path(cfg['root']).resolve():
        raise ValueError('root trong cấu hình đã thay đổi; chạy lại lệnh để chọn đúng dự án.')
    cfg.update(fresh)


def _initial_config(root):
    config = root / 'config.yaml'
    cfg = load_config(config) if config.exists() else None
    if cfg is not None and Path(cfg['root']).resolve() != root:
        raise ValueError(
            f'root trong {config} trỏ tới {cfg["root"]}, khác thư mục khởi tạo {root}. '
            'Chưa mở DB hay tạo tệp. Nếu khởi tạo bản sao, hãy sửa root trong config.yaml; '
            f'nếu muốn dùng dataset đã cấu hình, chạy --config "{config}" init. '
            'Cấu hình hiện có được giữ nguyên.'
        )
    return cfg


def initialize(root):
    from .coordination import project_lock
    root = Path(root).resolve()
    _initial_config(root)  # Reject a copied config before creating even the lock file.
    with project_lock(root):
        return _initialize(root)


def _initialize(root):
    cfg = _initial_config(root)
    config = root / 'config.yaml'
    root.mkdir(parents=True, exist_ok=True)
    for folder in ('data/inbox_archive', 'data/backups', 'reference/rubrics', 'prompts', 'progress', 'tests'):
        (root / folder).mkdir(parents=True, exist_ok=True)
    for skill in SKILLS:
        for level in LEVELS:
            (root / skill.title() / level).mkdir(parents=True, exist_ok=True)
    if cfg is None:
        cfg = deepcopy(DEFAULTS)
        cfg['root'] = str(root)
        atomic_write(config, yaml.safe_dump(cfg, allow_unicode=True, sort_keys=False))
        cfg = load_config(config)
    if not (root / 'inbox.txt').exists():
        atomic_write(root / 'inbox.txt', '')
    from .resources import install_resources
    install_resources(root)
    from contextlib import closing
    from .db import connect
    with closing(connect(cfg)):
        pass
    return cfg
