"""Giao diện chung, không dùng chung công thức chấm điểm."""
from abc import ABC, abstractmethod
from ..utils import atomic_write, safe_path

def condition(label, passed, detail):
    return {'label': label, 'passed': bool(passed), 'detail': detail}

class Module(ABC):
    skill = ''

    def __init__(self, db, cfg, today):
        self.db, self.cfg, self.today = db, cfg, today
        self.level = cfg['levels'][self.skill]

    @abstractmethod
    def ingest(self, rows):
        """Nhận sự kiện đã kiểm tra, trong transaction của inbox."""

    @abstractmethod
    def state(self):
        """Văn bản ngắn cho AI, không tự sinh nội dung bài học."""

    @abstractmethod
    def plan_items(self):
        """Các ưu tiên riêng của kỹ năng."""

    @abstractmethod
    def eligibility(self):
        """Điều kiện kèm số liệu chứng minh."""

    def document(self, body):
        text = f'# {self.skill.title()} — {self.level}\nDate: {self.today} | Variety: {self.cfg["variety"]}\n' + body
        limit = self.cfg['limits']['state_words']
        if len(text.split()) > limit:
            text = ' '.join(text.split()[:limit - 1]) + '\n[Truncated]\n'
        return text.rstrip() + '\n'

    def write_state(self):
        text = self.state()
        path = safe_path(self.cfg, self.skill.title(), self.level, 'state.md')
        atomic_write(path, text)
        return path, text
