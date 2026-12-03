"""Giao diện chung; cách tính điểm do từng kỹ năng tự quyết định."""
from abc import ABC, abstractmethod
from ..utils import inside, atomic_write


class Module(ABC):
    skill = ''

    def __init__(self, con, config, today):
        self.con, self.config, self.today = con, config, today
        self.level = config['levels'][self.skill]

    def rows(self, table, level_only=True):
        sql = f'SELECT * FROM {table} WHERE date<=?'
        params = [self.today.isoformat()]
        if level_only:
            sql += ' AND level=?'
            params.append(self.level)
        return [dict(r) for r in self.con.execute(sql+' ORDER BY date DESC,id DESC',params)]

    @abstractmethod
    def ingest(self, rows):
        """Ghi dữ liệu trong transaction do bên gọi sở hữu."""

    @abstractmethod
    def state(self):
        """Văn bản ngắn dưới 350 từ."""

    @abstractmethod
    def plan_items(self):
        """Gợi ý theo logic riêng của kỹ năng."""

    @abstractmethod
    def eligibility(self):
        """Danh sách (tên điều kiện, đạt hay chưa, số liệu)."""

    def save_state(self):
        text = f'# {self.skill.title()} {self.level} · {self.config["variety"]}\n' + self.state().strip()+'\n'
        if len(text.split()) > self.config['system']['state_max_words']:
            # Cấu hình danh sách quá dài vẫn phải tạo được bộ nhớ ngắn cho người học.
            limit=self.config['system']['state_max_words']
            text=' '.join(text.split()[:max(0,limit-1)])+' …\n'
        path = inside(self.config['root'],self.skill.title(),self.level,'state.md')
        atomic_write(path,text)
        return text
