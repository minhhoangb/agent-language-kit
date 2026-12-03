"""Single-file study context from this project's current materials and state."""
import json
import re
from pathlib import Path
from .utils import atomic_write
from .utils import SKILLS

MARKER = '<!-- language-tracker:context-v1 -->'
PENDING = {'awaiting_answer', 'awaiting_details', 'pending_save'}


def _path(root, relative):
    relative = Path(relative)
    if relative.is_absolute():
        raise ValueError('Context chỉ dùng đường dẫn tương đối trong dự án.')
    path = (root / relative).resolve()
    if not path.is_relative_to(root):
        raise ValueError('Đường dẫn context nằm ngoài thư mục dự án; đã dừng.')
    return path


def _read(root, relative):
    try:
        text = _path(root, relative).read_text(encoding='utf-8-sig')
    except FileNotFoundError:
        raise ValueError(f'Thiếu file bắt buộc để tạo context: {relative}') from None
    if not text.strip():
        raise ValueError(f'File context bắt buộc đang rỗng: {relative}')
    return text


def _skill(text):
    first = text.splitlines()[0] if text.splitlines() else ''
    fields = [part.strip().lower() for part in first.split('/')]
    if len(fields) >= 3 and fields[2] in SKILLS:
        return fields[2]
    match = re.search(r'^skill:\s*([a-z]+)\s*$', text, re.M | re.I)
    return match[1].lower() if match else None


def _status(text, relative):
    match = re.search(r'^status:\s*([a-z_]+)\s*$', text, re.M | re.I)
    if not match or match[1].lower() not in PENDING | {'saved'}:
        raise ValueError(f'Trạng thái checkpoint không hợp lệ: {relative}; đã giữ nguyên.')
    return match[1].lower()


def _checkpoint(root, skill, output):
    selected = None
    primary = _path(root, 'progress/session.md')
    if primary.exists():
        text = _read(root, 'progress/session.md')
        named_skill = _skill(text)
        if named_skill not in SKILLS:
            raise ValueError('Checkpoint progress/session.md chưa ghi rõ skill; giữ nguyên để đối chiếu.')
        if named_skill == skill and _status(text, 'progress/session.md') in PENDING:
            selected = ('progress/session.md', text)
    if selected is None:
        matches = []
        folder = _path(root, 'progress/sessions')
        if folder.exists():
            for path in sorted(folder.glob('*.md')):
                relative = path.relative_to(root)
                text = _read(root, relative)
                if _skill(text) == skill and _status(text, relative) in PENDING:
                    matches.append((relative.as_posix(), text))
        if len(matches) > 1:
            raise ValueError('Có nhiều checkpoint chưa xong cho kỹ năng này; chưa ghép để tránh trộn buổi học.')
        selected = matches[0] if matches else None
    if selected is None:
        return []
    relative, text = selected
    result = [(str(relative), text)]
    task = re.search(r'^task_path:\s*(.+)$', text, re.M)
    if task:
        task_relative = task[1].strip().strip('`')
        task_path = _path(root, task_relative)
        if task_path == output or task_path.suffix.lower() not in ('.md', '.txt'):
            raise ValueError('task_path phải trỏ tới bài tập Markdown/text trong dự án, không phải file context đang tạo.')
        result.append((task_relative, _read(root, task_relative)))
    return result


def _append(parts, title, text):
    body = text.strip()
    if body and not any(body in existing for _, existing in parts):
        parts.append((title, body))


def create_context(cfg, db, today, skill):
    if skill not in SKILLS:
        raise ValueError('Kỹ năng context không hợp lệ.')
    root = Path(cfg['root']).resolve()
    output = _path(root, f'progress/context-{skill}.md')
    if output.exists() and not output.read_text(encoding='utf-8-sig').startswith(MARKER):
        raise ValueError(f'File {output.name} đã có nội dung riêng; đã giữ nguyên, chưa tạo context.')
    required = [f'prompts/{skill}.md', 'prompts/common_rules.md', 'reference/error_codes.md']
    if skill == 'writing':
        required += ['reference/rubrics/writing.md']
    # Validate every required source before refreshing state or publishing a new package.
    materials = {relative: _read(root, relative) for relative in required}
    checkpoints = _checkpoint(root, skill, output)
    state = _fresh_state(cfg, db, today, skill)
    parts = [('Current state', state), (f'prompts/{skill}.md', materials[f'prompts/{skill}.md'])]
    rules = materials['prompts/common_rules.md']
    codes = materials['reference/error_codes.md']
    # Installed German common rules include the full code table; keep it once.
    rules = rules.replace(codes.strip(), '').strip()
    comparison = rules.removeprefix('# Shared tutoring rules\n').strip()
    if not any(comparison in body for _, body in parts):
        _append(parts, 'prompts/common_rules.md', rules)
    for relative in required[2:]:
        _append(parts, relative, materials[relative])
    for relative, text in checkpoints:
        _append(parts, relative, text)
    header = (
        f'{MARKER}\n# {skill.title()} context\n'
        f'Generated on: {today} | Timezone: {cfg["timezone"]}\n'
        f'Language: English | Variety: {cfg.get("variety", "not configured; accept valid variants")}\n'
        f'Current skill: {skill} | Level: {cfg["levels"][skill]}\n\n'
        'Teach and explain in Vietnamese. Current config/state and reference files govern cached prompt defaults.\n'
        'This is context, not a completed lesson. Use the actual session date; regenerate for another day.\n'
        'Resume only the included checkpoint; follow its status and never repeat saved imports or merge answers.\n\n'
        '## Selected skill settings\n```json\n'
        + json.dumps(cfg[skill], ensure_ascii=False, indent=2)
        + '\n```\n\n')
    content = header + '\n\n'.join(f'## {title}\n\n{body.strip()}' for title, body in parts) + '\n'
    atomic_write(output, content)
    return output

def _fresh_state(cfg, db, today, skill):
    from .modules import available_modules, refresh_modules
    with db:
        refresh_modules(cfg, db, today)
    text = available_modules(cfg, db, today)[skill].state()
    if len(text.split()) >= cfg['system']['state_word_limit']:
        raise ValueError('State quá dài; chưa tạo context.')
    root = Path(cfg['root']).resolve()
    atomic_write(_path(root, f'{skill.title()}/{cfg["levels"][skill]}/state.md'), text)
    return text
