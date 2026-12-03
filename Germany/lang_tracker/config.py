"""Đọc cấu hình với mặc định và cảnh báo dễ hiểu."""
from copy import deepcopy
from pathlib import Path
import math
import yaml
from .utils import inside

SKILLS = ('grammar', 'vocabulary', 'reading', 'writing', 'listening', 'speaking')
LEVELS = ['A1', 'A2', 'B1', 'B2', 'C1']
RESOURCES = Path(__file__).parent / 'resources'


def defaults(root):
    config = yaml.safe_load((RESOURCES / 'defaults.yaml').read_text(encoding='utf-8-sig'))
    config['root'] = str(Path(root).resolve())
    config.update({
        'system': {'backup_keep': 14, 'watch_quiet_seconds': 3, 'watch_poll_seconds': 1,
                   'state_max_words': 349, 'report_max_words': 600},
        'analysis': {'recent_sessions': 5, 'recent_display': 3, 'week_days': 7,
                     'month_days': 28, 'listening_warning_days': 3},
    })
    config['grammar'].update({'pass_spacing_days': 7, 'fail_window_days': 30,
                             'recent_fail_days': 7, 'clean_penalty_days': 14,
                             'weekly_vocab_top_n': 5})
    config['writing'].update({'issues_top_n': 5, 'old_errors_top_n': 5,
                              'exercise_short_minutes': 10, 'exercise_medium_minutes': 25})
    config['vocabulary'].update({'due_top_n': 5, 'forgotten_top_n': 5, 'usable_box': 3})
    config['weekly_plan'].update({'listening_min_minutes': 10, 'speaking_min_minutes': 5,
                                  'writing_min_minutes': 5, 'allocation_level_weight': 2,
                                  'allocation_score_weight': 1})
    return config


def load_config(root):
    root = Path(root).resolve()
    template = defaults(root)
    path = inside(root, 'config.yaml')
    if not path.exists():
        launcher = Path(__file__).resolve().parents[1] / 'run.bat'
        raise ValueError(f'Không tìm thấy config.yaml tại {root}. Kiểm tra thư mục dự án đầy đủ rồi chạy: & "{launcher}" --help')
    try:
        user = yaml.safe_load(path.read_text(encoding='utf-8-sig')) or {}
    except yaml.YAMLError as exc:
        raise ValueError('config.yaml sai thụt dòng/cú pháp. Giữ file lại và sửa theo config mẫu trong spec.') from exc
    if not isinstance(user, dict):
        raise ValueError('config.yaml phải gồm các khóa cấu hình, không phải một danh sách.')
    root_value=user.get('root',str(root))
    if not isinstance(root_value,str) or not root_value.strip():
        raise ValueError('config.root phải là đường dẫn chữ đến thư mục gốc Germany.')
    raw_root = Path(root_value)
    actual = raw_root.resolve() if raw_root.is_absolute() else (root / raw_root).resolve()
    if actual != root:
        raise ValueError('config.root phải trùng thư mục gốc chứa tracker.py; không chuyển sang dự án khác.')

    def merge(base, incoming, prefix=''):
        out = deepcopy(base)
        for key, value in base.items():
            label = prefix + key
            if key not in incoming:
                print(f'Cảnh báo: thiếu {label}; dùng mặc định {value}.')
            elif isinstance(value, dict):
                if isinstance(incoming[key], dict):
                    out[key] = merge(value, incoming[key], label + '.')
                else:
                    print(f'Cảnh báo: {label} phải là nhóm cấu hình; dùng mặc định.')
            elif isinstance(value, (int, float)) and not isinstance(value, bool):
                v = incoming[key]
                valid = isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and v >= 0
                if isinstance(value, int):
                    valid = valid and isinstance(v, int)
                if 'accuracy' in key or 'ratio' in key:
                    valid = valid and v <= 1
                positive = ('weeks','sessions','days','passes','fails','seconds','max_words','minutes_per_day','usable_box')
                if any(part in key for part in positive):
                    valid = valid and v > 0
                if 'score' in key and key!='allocation_score_weight':
                    valid = valid and 1<=v<=4
                if key.endswith('_pct') or key=='promote_main_idea_min':
                    valid = valid and v<=100
                if valid:
                    out[key] = v
                else:
                    print(f'Cảnh báo: {label} sai kiểu/khoảng; dùng mặc định {value}.')
            elif isinstance(incoming[key], type(value)):
                out[key] = incoming[key]
            else:
                print(f'Cảnh báo: {label} sai kiểu; dùng mặc định.')
        return out

    cfg = merge(template, user)
    for key in ('due_top_n', 'forgotten_top_n'):
        display_max = template['vocabulary'][key]
        if cfg['vocabulary'][key] > display_max:
            print(f'Cảnh báo: vocabulary.{key} tối đa {display_max}; giảm phần hiển thị, giữ nguyên kho từ và lịch ôn.')
            cfg['vocabulary'][key] = display_max
    for skill in SKILLS:
        if cfg['levels'][skill] not in LEVELS:
            print(f'Cảnh báo: levels.{skill} không hợp lệ; dùng A1.')
            cfg['levels'][skill] = 'A1'
    if cfg['level_scale'] != LEVELS:
        print('Cảnh báo: level_scale phải là A1..C1; dùng mặc định.')
        cfg['level_scale'] = LEVELS.copy()
    for group, key in [('vocabulary', 'leitner_intervals_days'), ('reading', 'ok_unknown_word_ratio')]:
        values = cfg[group][key]
        expected = len(template[group][key])
        invalid = len(values)!=expected or any(type(v) not in (int,float) or not math.isfinite(v) for v in values)
        if not invalid:
            invalid = values!=sorted(values)
            if group=='vocabulary':
                invalid = invalid or any(type(v) is not int or v<=0 for v in values)
            else:
                invalid = invalid or any(not 0<=v<=1 for v in values)
        if invalid:
            print(f'Cảnh báo: {group}.{key} không hợp lệ; dùng mặc định.')
            cfg[group][key] = template[group][key]
    if cfg['writing']['dimensions'] != template['writing']['dimensions']:
        print('Cảnh báo: giữ đúng 6 chiều Writing trong spec.')
        cfg['writing']['dimensions'] = template['writing']['dimensions']
    if cfg['writing']['score_scale'] != [1,4]:
        print('Cảnh báo: writing.score_scale phải là [1, 4]; dùng mặc định.')
        cfg['writing']['score_scale']=[1,4]
    if not 1<=cfg['vocabulary']['usable_box']<=len(cfg['vocabulary']['leitner_intervals_days']):
        print('Cảnh báo: vocabulary.usable_box phải trong 1..5; dùng 3.')
        cfg['vocabulary']['usable_box']=3
    cfg['system']['state_max_words']=min(349,cfg['system']['state_max_words'])
    cfg['system']['report_max_words']=min(600,cfg['system']['report_max_words'])
    cfg['root'] = str(root)
    if cfg['language'] != 'german' or cfg['variety'] != 'de-DE':
        raise ValueError('Dự án Germany yêu cầu language: german và variety: de-DE.')
    if cfg['week_starts_on'] != 'monday':
        raise ValueError('week_starts_on phải là monday để khớp tuần ISO.')
    return cfg
