"""Live adapter throughput and latency monitor."""
from __future__ import annotations
import logging
import time
import psutil
from PySide6.QtCore import QObject, QTimer, Signal
from venus.core.probes import ping

log = logging.getLogger("venus.monitor")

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
        self.latencies: list[float] = []
        self.latest: dict = {"online": False, "download_bps": 0, "upload_bps": 0, "latency_ms": None, "jitter_ms": None, "packet_loss": 100.0}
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
        if self._probe_counter >= 2:
            self._probe_counter = 0
            latency = ping(str(self.settings.get("latency_target", "1.1.1.1")))
            if latency is not None:
                self.latencies.append(latency)
                self.latencies = self.latencies[-20:]
        online = latency is not None
        if self.last_online is not None and online != self.last_online:
            self.history.add_event("Internet connection restored" if online else "Internet connection interrupted",
                                   "info" if online else "warning")
        self.last_online = online
        jitter = None
        if len(self.latencies) > 1:
            jitter = round(sum(abs(b-a) for a,b in zip(self.latencies, self.latencies[1:])) / (len(self.latencies)-1), 1)
        loss = 0.0 if online else 100.0
        self.latest = {"online": online, "download_bps": down, "upload_bps": up,
                       "latency_ms": latency, "jitter_ms": jitter, "packet_loss": loss,
                       "bytes_recv": counters.bytes_recv, "bytes_sent": counters.bytes_sent}
        self.history.add_sample({k: v for k, v in self.latest.items() if k not in ("bytes_recv", "bytes_sent")})
        self.updated.emit(dict(self.latest))
