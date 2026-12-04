"""Shared application service container."""
from dataclasses import dataclass
@dataclass
class AppContext:
    settings: object
    history: object
    monitor: object
    netservice: object
    session: object
    window: object = None
