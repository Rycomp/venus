"""Live adapter throughput and asynchronous latency / packet-loss monitor."""
from __future__ import annotations
import time
from collections import deque
import psutil
from PySide6.QtCore import QObject, QTimer, Signal, QRunnable, QThreadPool
from venus.core.probes import ping

class ProbeSignals(QObject):
    finished = Signal(object)

class ProbeWorker(QRunnable):
    def __init__(self, host: str) -> None:
        super().__init__()
        self.host = host
        self.signals = ProbeSignals()

    def run(self) -> None:
        try:
            result = ping(self.host)
        except Exception:
            result = None
        self.signals.finished.emit(result)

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
        self._probe_pending = False
        self._probe_worker = None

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
        self.latest["download_bps"] = down
        self.latest["upload_bps"] = up
        self.latest["bytes_recv"] = counters.bytes_recv
        self.latest["bytes_sent"] = counters.bytes_sent
        self._probe_counter += 1
        if self._probe_counter >= 2:
            self._probe_counter = 0
            self.request_probe()
        self.history.add_sample({k: v for k, v in self.latest.items() if k not in ("bytes_recv", "bytes_sent")})
        self.updated.emit(dict(self.latest))

    def request_probe(self) -> None:
        if self._probe_pending:
            return
        self._probe_pending = True
        worker = ProbeWorker(str(self.settings.get("latency_target", "1.1.1.1")))
        worker.signals.finished.connect(self._on_probe_finished)
        self._probe_worker = worker
        QThreadPool.globalInstance().start(worker)

    def _on_probe_finished(self, latency) -> None:
        self._probe_pending = False
        self._probe_worker = None
        online = latency is not None
        self.probe_results.append(online)
        if online:
            self.latencies.append(float(latency))
        if self.last_online is not None and online != self.last_online:
            self.history.add_event("Internet connection restored" if online else "Internet connection interrupted",
                                   "info" if online else "warning")
        self.last_online = online
        jitter = None
        if len(self.latencies) > 1:
            values = list(self.latencies)
            jitter = round(sum(abs(b-a) for a,b in zip(values, values[1:])) / (len(values)-1), 1)
        loss = (1 - sum(self.probe_results) / len(self.probe_results)) * 100 if self.probe_results else 100.0
        self.latest.update({"online": online, "latency_ms": latency, "jitter_ms": jitter,
                            "packet_loss": round(loss, 1)})
        self.history.add_sample({k: v for k, v in self.latest.items() if k not in ("bytes_recv", "bytes_sent")})
        self.updated.emit(dict(self.latest))
