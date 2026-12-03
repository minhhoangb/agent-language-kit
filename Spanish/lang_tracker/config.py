"""Đọc cấu hình, bổ sung mặc định và chặn đường dẫn ngoài dự án."""
import copy
from pathlib import Path
import yaml
from .utils import SKILLS, DIMENSIONS, safe_path, today_for

TEMPLATES = Path(__file__).parent / 'templates'
DEFAULTS = yaml.safe_load((TEMPLATES / 'config.yaml').read_text(encoding='utf-8'))
DEFAULTS.update({
    'backup_keep': 14,
    'watch': {'settle_seconds': 3, 'poll_seconds': 1},
    'limits': {'state_words': 349, 'text_preview_chars': 65, 'state_recent': 3,
               'recent_window': 5, 'state_items': 5, 'vocab_due': 5, 'vocab_error_top': 5,
               'report_words': 650, 'plan_words': 650},
})
DEFAULTS['grammar']['fixed_pass_spacing_days'] = 7
DEFAULTS['listening']['remind_after_days'] = 3

def default_config(root):
    result = copy.deepcopy(DEFAULTS)
    result['root'] = str(Path(root).resolve())
    return result

def load_config(root, warn=print):
    emit=warn
    warnings=[]
    def warn(message):
        warnings.append(message)
        emit(message)
    root = Path(root).resolve()
    cfg = {'_root': root}
    path = safe_path(cfg, 'config.yaml')
    try:
        raw = yaml.safe_load(path.read_text(encoding='utf-8-sig')) or {}
    except FileNotFoundError:
        raw = {}
        launcher = Path(__file__).resolve().parents[1] / 'run.bat'
        warn(f'Chưa có config.yaml tại {root}; đang dùng mặc định. Kiểm tra thư mục dự án bằng: & "{launcher}" --help')
    except yaml.YAMLError as exc:
        raise ValueError(f'config.yaml sai cú pháp YAML: {exc}. Sửa file rồi chạy lại; chưa ghi dữ liệu.')
    if not isinstance(raw, dict):
        raise ValueError('config.yaml phải là danh sách khóa: giá trị.')
    expected_root = Path(raw.get('root', root)) if isinstance(raw.get('root', str(root)), str) else root
    if expected_root.resolve() != root:
        raise ValueError('root trong config.yaml nằm ngoài thư mục dự án. Đặt root trùng thư mục chứa tracker.py.')
    def merge(default, given, prefix=''):
        out = dict(given) if isinstance(given, dict) else {}
        for key, value in default.items():
            label = prefix + key
            if key not in out:
                warn(f'Cảnh báo: thiếu {label}; dùng mặc định {value}.')
                out[key] = copy.deepcopy(value)
            elif isinstance(value, dict):
                out[key] = merge(value, out[key], label + '.')
            else:
                actual = out[key]
                valid = isinstance(actual, type(value)) and not isinstance(actual, bool)
                if isinstance(value, (int, float)):
                    valid = isinstance(actual, (int, float)) and not isinstance(actual, bool) and 0 <= actual < float('inf')
                    if value > 0 and prefix!='grammar.priority.' and key!='max_active_items':
                        valid = valid and actual > 0
                    if isinstance(value, int):
                        valid = valid and isinstance(actual, int)
                if isinstance(value, list):
                    valid = actual == value if key in {'dimensions', 'level_scale', 'score_scale'} else (
                        isinstance(actual, list) and len(actual) == len(value)
                        and all(isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v < float('inf') for v in actual))
                if prefix == 'levels.':
                    valid = actual in DEFAULTS['level_scale']
                if key in {'language', 'week_starts_on'}:
                    valid = actual == value
                if key == 'variety':
                    valid = isinstance(actual, str) and actual in {'es-419', 'es-ES'}
                if not valid:
                    warn(f'Cảnh báo: {label} không hợp lệ; dùng mặc định {value}.')
                    out[key] = copy.deepcopy(value)
        return out
    cfg.update(merge(default_config(root), raw))
    cfg['_root'] = root
    display_max = DEFAULTS['limits']['vocab_due']
    if cfg['limits']['vocab_due'] > display_max:
        warn(f'Cảnh báo: limits.vocab_due tối đa {display_max}; giảm phần hiển thị, giữ nguyên kho từ và lịch ôn.')
        cfg['limits']['vocab_due'] = display_max
    def bounded(path,low,high):
        parts=path.split('.')
        actual,default=cfg,DEFAULTS
        for part in parts[:-1]:
            actual,default=actual[part],default[part]
        key=parts[-1]
        if not low<=actual[key]<=high:
            warn(f'Cảnh báo: {path} phải trong {low}..{high}; dùng mặc định {default[key]}.')
            actual[key]=copy.deepcopy(default[key])
    for path,low,high in [
        ('grammar.promote.min_exercise_accuracy',0,1),('writing.good_score',1,4),
        ('writing.promote_min_score',1,4),('speaking.promote_min_score',1,4),
        ('listening.promote_main_idea_min',0,100),('limits.state_words',1,349),
        ('watch.settle_seconds',3,float('inf')),('limits.plan_words',1,650),('limits.report_words',1,650),
    ]:
        bounded(path,low,high)
    intervals=cfg['vocabulary']['leitner_intervals_days']
    if any(not isinstance(v,int) or isinstance(v,bool) or v<1 for v in intervals):
        warn('Cảnh báo: vocabulary.leitner_intervals_days cần 5 số ngày nguyên dương; dùng mặc định.')
        cfg['vocabulary']['leitner_intervals_days']=copy.deepcopy(DEFAULTS['vocabulary']['leitner_intervals_days'])
    # Các ngưỡng tỉ lệ dùng khoảng 0..1, không phải phần trăm.
    for group, key in [('grammar', 'fixed_min_exercise_accuracy'), ('reading', 'promote_min_accuracy'),
                       ('reading', 'easy_unknown_ratio')]:
        if not 0 <= cfg[group][key] <= 1:
            warn(f'Cảnh báo: {group}.{key} phải trong 0..1; dùng mặc định.')
            cfg[group][key] = DEFAULTS[group][key]
    bounds = cfg['reading']['ok_unknown_word_ratio']
    if not 0 <= bounds[0] <= bounds[1] <= 1:
        warn('Cảnh báo: reading.ok_unknown_word_ratio sai; dùng mặc định.')
        cfg['reading']['ok_unknown_word_ratio'] = copy.deepcopy(DEFAULTS['reading']['ok_unknown_word_ratio'])
    try:
        today_for(cfg)
    except (ValueError, KeyError):
        warn('Cảnh báo: timezone không hợp lệ; dùng Asia/Ho_Chi_Minh.')
        cfg['timezone'] = DEFAULTS['timezone']
    cfg['_warnings']=warnings
    return cfg

def config_text(cfg):
    return yaml.safe_dump({k: v for k, v in cfg.items() if not k.startswith('_')}, allow_unicode=True, sort_keys=False)
