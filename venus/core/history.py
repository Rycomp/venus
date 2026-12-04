"""Bounded local history store for monitoring samples and interruptions."""
from __future__ import annotations
import json
from datetime import datetime, timezone
from venus.constants import APP_DIR

class History:
    def __init__(self, limit: int = 1500) -> None:
        self.path = APP_DIR / "history.json"
        self.limit = limit
        self.samples: list[dict] = []
        self.events: list[dict] = []
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            self.samples = list(raw.get("samples", []))[-limit:]
            self.events = list(raw.get("events", []))[-200:]
        except (OSError, ValueError, TypeError):
            pass

    @staticmethod
    def now() -> str:
        return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")

    def add_sample(self, sample: dict) -> None:
        self.samples.append({"time": self.now(), **sample})
        self.samples = self.samples[-self.limit:]
        self.save()

    def add_event(self, message: str, level: str = "info") -> None:
        self.events.append({"time": self.now(), "message": message, "level": level})
        self.events = self.events[-200:]
        self.save()

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temp = self.path.with_suffix(".tmp")
        temp.write_text(json.dumps({"samples": self.samples, "events": self.events}, indent=2), encoding="utf-8")
        temp.replace(self.path)
