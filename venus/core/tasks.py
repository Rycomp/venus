"""Small shared thread-pool setup."""
from PySide6.QtCore import QThreadPool

_pool = None

def init() -> None:
    global _pool
    _pool = QThreadPool.globalInstance()
    _pool.setMaxThreadCount(4)
