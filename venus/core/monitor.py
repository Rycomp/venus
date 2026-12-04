"""Live adapter throughput and rolling latency / packet-loss monitor."""
from __future__ import annotations
import time
from collections import deque
import psutil
from PySide6.QtCore import QObject, QTimer, Signal
from venus.core.probes import ping

class NetworkMonitor(QObject):
    updated = Signal(dict)
    def __init__(self, settings, history) -> None:
        super().__init__()
        self.settings, self.history = settings, history
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.sample)
        self.previous = None
        self.previous_time = None
        self.last_online = None
        self.latencies: deque[float] = deque(maxlen=20)
        self.probe_results: deque[bool] = deque(maxlen=20)
        self.latest: dict = {"online": False, "download_bps": 0.0, "upload_bps": 0.0,
                             "latency_ms": None, "jitter_ms": None, "packet_loss": 100.0}
        self._probe_counter = 0

    def start(self) -> None:
        self.sample()
        self.timer.start(max(1, int(self.settings.get("monitor_interval", 2))) * 1000)

    def stop(self) -> None:
        self.timer.stop()

    def sample(self) -> None:
        now = time.monotonic()
        counters = psutil.net_io_counters()
        down = up = 0.0
        if self.previous is not None and self.previous_time is not None:
            elapsed = max(0.001, now - self.previous_time)
            down = max(0, counters.bytes_recv - self.previous.bytes_recv) / elapsed
            up = max(0, counters.bytes_sent - self.previous.bytes_sent) / elapsed
        self.previous, self.previous_time = counters, now
        self._probe_counter += 1
        latency = self.latest.get("latency_ms")
        online = bool(self.latest.get("online", False))
        if self._probe_counter >= 2:
            self._probe_counter = 0
            latency = ping(str(self.settings.get("latency_target", "1.1.1.1")))
            online = latency is not None
            self.probe_results.append(online)
            if online:
                self.latencies.append(latency)
        if self.last_online is not None and online != self.last_online:
            self.history.add_event("Internet connection restored" if online else "Internet connection interrupted",
                                   "info" if online else "warning")
        self.last_online = online
        jitter = None
        if len(self.latencies) > 1:
            values = list(self.latencies)
            jitter = round(sum(abs(b-a) for a,b in zip(values, values[1:])) / (len(values)-1), 1)
        loss = (1 - sum(self.probe_results) / len(self.probe_results)) * 100 if self.probe_results else 100.0
        self.latest = {"online": online, "download_bps": down, "upload_bps": up,
                       "latency_ms": latency, "jitter_ms": jitter, "packet_loss": round(loss, 1),
                       "bytes_recv": counters.bytes_recv, "bytes_sent": counters.bytes_sent}
        self.history.add_sample({k: v for k, v in self.latest.items() if k not in ("bytes_recv", "bytes_sent")})
        self.updated.emit(dict(self.latest))
