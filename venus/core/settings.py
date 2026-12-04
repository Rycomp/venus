"""Persistent user settings."""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any
from venus.constants import APP_DIR

DEFAULTS: dict[str, Any] = {
    "theme": "light",
    "monitor_interval": 2,
    "latency_target": "1.1.1.1",
    "minimize_to_tray": False,
    "tunnel_provider": "monitor",
    "wireguard_config": "",
    "start_on_connect": False,
}

class Settings:
    def __init__(self) -> None:
        self.path = APP_DIR / "settings.json"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.data = dict(DEFAULTS)
        try:
            loaded = json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                self.data.update({k: v for k, v in loaded.items() if k in DEFAULTS})
        except (OSError, ValueError):
            pass

    def get(self, key: str, default: Any = None) -> Any:
        return self.data.get(key, DEFAULTS.get(key, default))

    def set(self, key: str, value: Any) -> None:
        if key not in DEFAULTS:
            raise KeyError(key)
        self.data[key] = value
        self.save()

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temp = self.path.with_suffix(".tmp")
        temp.write_text(json.dumps(self.data, indent=2), encoding="utf-8")
        temp.replace(self.path)
