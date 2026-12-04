"""Nonblocking project OS lock; nested calls in one thread share ownership."""
from contextlib import contextmanager
import errno
from functools import wraps
import os
from pathlib import Path
import threading

if os.name == 'nt':
    import msvcrt
else:
    import fcntl


class ProjectBusy(OSError):
    def __init__(self):
        super().__init__('Một lệnh khác đang xử lý dự án này. Hãy thử lại khi lệnh đó hoàn tất.')


_local = threading.local()


@contextmanager
def project_lock(root):
    root = Path(root).resolve()
    key = (os.getpid(), os.path.normcase(str(root)))
    held = getattr(_local, 'held', None)
    if held is None:
        held = _local.held = set()
    if key in held:
        yield
        return
    folder = root / 'data'
    folder.mkdir(parents=True, exist_ok=True)
    # Never unlink/replace the lock file: contenders must lock the same inode.
    with (folder / '.tracker.lock').open('a+b') as handle:
        try:
            if os.name == 'nt':
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            if exc.errno in (errno.EACCES, errno.EAGAIN, errno.EDEADLK):
                raise ProjectBusy() from None
            raise
        held.add(key)
        try:
            yield
        finally:
            held.remove(key)
            if os.name == 'nt':
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def coordinated(function):
    @wraps(function)
    def locked(cfg, *args, **kwargs):
        with project_lock(cfg['root']):
            return function(cfg, *args, **kwargs)
    return locked
