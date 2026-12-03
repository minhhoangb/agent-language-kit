"""Chờ inbox yên ít nhất 3 giây trước khi xử lý."""
import time
from .config import load_config
from .utils import safe_path

class Debounce:
    def __init__(self,seconds):
        self.seconds=seconds
        self.signature=None
        self.changed_at=None

    def ready(self,signature,now):
        if signature!=self.signature:
            self.signature=signature
            self.changed_at=now
            return False
        if self.changed_at is not None and now-self.changed_at>=self.seconds:
            self.changed_at=None
            return True
        return False

def watch(root,callback):
    cfg=load_config(root)
    tracker=Debounce(cfg['watch']['settle_seconds'])
    print('Đang theo dõi inbox.txt. Lưu file, chờ 3 giây; Ctrl+C để dừng.')
    try:
        while True:
            path=safe_path(cfg,'inbox.txt')
            if path.exists():
                stat=path.stat()
                if tracker.ready((stat.st_mtime_ns,stat.st_size),time.monotonic()):
                    callback()
                    # Lấy lại dấu file sau khi ingest rút nội dung, tránh lặp tự kích hoạt.
                    stat=path.stat()
                    tracker.signature=(stat.st_mtime_ns,stat.st_size)
                    tracker.changed_at=None
            time.sleep(cfg['watch']['poll_seconds'])
    except KeyboardInterrupt:
        print('\nĐã dừng theo dõi. Dữ liệu đã lưu được giữ nguyên.')
