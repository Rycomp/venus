"""Adapter, gateway and DNS information."""
from __future__ import annotations
import socket
import psutil
from PySide6.QtCore import QObject, QTimer, Signal

class NetInfoService(QObject):
    updated = Signal(dict)
    def __init__(self, monitor) -> None:
        super().__init__()
        self.monitor = monitor
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)

    def start(self) -> None:
        self.refresh()
        self.timer.start(10000)

    def refresh(self) -> dict:
        info = {"hostname": socket.gethostname(), "local_ip": "Unavailable", "adapter": "Unavailable",
                "gateway": "Not detected", "dns": "System default"}
        try:
            for name, addresses in psutil.net_if_addrs().items():
                for address in addresses:
                    if address.family == socket.AF_INET and not address.address.startswith("127."):
                        info["local_ip"], info["adapter"] = address.address, name
                        break
                if info["local_ip"] != "Unavailable":
                    break
        except Exception:
            pass
        try:
            import subprocess, platform, re
            if platform.system().lower() == "windows":
                out = subprocess.run(["ipconfig", "/all"], capture_output=True, text=True, timeout=3,
                                     creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
                gateways = re.findall(r"Default Gateway[ .]*:\s*([0-9.]+)", out)
                dns = re.findall(r"DNS Servers[ .]*:\s*([0-9.]+)", out)
                if gateways: info["gateway"] = gateways[0]
                if dns: info["dns"] = dns[0]
        except Exception:
            pass
        self.updated.emit(info)
        return info
