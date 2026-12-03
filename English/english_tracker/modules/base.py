"""Giao diện hạ tầng; không gộp công thức chấm/ưu tiên kỹ năng."""
from abc import ABC, abstractmethod


class Module(ABC):
    name = ''

    def __init__(self, cfg, db, today):
        self.cfg, self.db, self.today = cfg, db, today
        self.level = cfg['levels'][self.name]

    @abstractmethod
    def ingest(self, rows):
        """Nhận bản ghi đã kiểm tra trong transaction của inbox."""

    @abstractmethod
    def state(self):
        """Sinh trạng thái ngắn bằng tiếng Anh dành cho AI."""

    @abstractmethod
    def plan_items(self):
        """Gợi ý bài học theo logic riêng của kỹ năng."""

    @abstractmethod
    def eligibility(self):
        """Trả danh sách (điều kiện, đạt hay chưa, số liệu)."""

    def refresh(self):
        """Module có dữ liệu tổng hợp sẽ tính lại ở đây."""
