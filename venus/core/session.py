"""Connection/session coordinator with honest tunnel state."""
from __future__ import annotations
from PySide6.QtCore import QObject, Signal
from venus.core.tunnel import PROVIDERS

class SessionManager(QObject):
    changed = Signal(dict)
    def __init__(self, settings, monitor, history) -> None:
        super().__init__()
        self.settings, self.monitor, self.history = settings, monitor, history
        self.provider = None
        self.state = {"connected": False, "secure": False, "provider": "Monitor only", "message": "Not connected"}
        self._make_provider()

    def _make_provider(self) -> None:
        key = self.settings.get("tunnel_provider", "monitor")
        cls = PROVIDERS.get(key, PROVIDERS["monitor"])
        self.provider = cls()
        self.state["provider"] = self.provider.name

    def connect(self) -> dict:
        self._make_provider()
        result = self.provider.connect(self.settings.get("wireguard_config", ""))
        self.state = {"connected": bool(result.ok), "secure": bool(result.ok and result.active),
                      "provider": self.provider.name, "message": result.message}
        self.history.add_event(result.message, "info" if result.ok else "warning")
        self.changed.emit(dict(self.state))
        return dict(self.state)

    def disconnect(self) -> dict:
        result = self.provider.disconnect()
        self.state = {"connected": False, "secure": False, "provider": self.provider.name, "message": result.message}
        self.history.add_event(result.message, "info" if result.ok else "warning")
        self.changed.emit(dict(self.state))
        return dict(self.state)
