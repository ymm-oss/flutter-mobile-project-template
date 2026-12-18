"""同一マシンで使う、Unix と Windows 共通のプロセス間排他。"""

from contextlib import contextmanager
import errno
import os
import time


@contextmanager
def file_lock(path, *, blocking=True):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+b") as handle:
        if os.name == "nt":
            import msvcrt

            # Windows は EOF より先の範囲もロックできる。ファイルの内容は不要。
            handle.seek(0)
            while True:
                try:
                    msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                    break
                except OSError as exc:
                    if exc.errno not in (errno.EACCES, errno.EAGAIN):
                        raise
                    if not blocking:
                        raise BlockingIOError(exc.errno, str(exc)) from exc
                    time.sleep(0.1)
        else:
            import fcntl

            fcntl.flock(handle, fcntl.LOCK_EX | (0 if blocking else fcntl.LOCK_NB))
        # ファイルを閉じるとロックが解除される。ロックファイル自体は削除しない。
        yield
