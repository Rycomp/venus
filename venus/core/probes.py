"""Network probes with ICMP and TCP fallback."""
from __future__ import annotations
import platform
import socket
import subprocess
import time

def ping(host: str, timeout: float = 1.5) -> float | None:
    host = host.strip()
    if not host:
        return None
    flag = "-n" if platform.system().lower() == "windows" else "-c"
    wait_flag = "-w" if platform.system().lower() == "windows" else "-W"
    wait_value = str(max(1, int(timeout * 1000))) if flag == "-n" else str(max(1, int(timeout)))
    try:
        started = time.perf_counter()
        result = subprocess.run(
            ["ping", flag, "1", wait_flag, wait_value, host],
            capture_output=True, text=True, timeout=timeout + 1.5,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if result.returncode == 0:
            return round((time.perf_counter() - started) * 1000, 1)
    except (OSError, subprocess.TimeoutExpired):
        pass
    try:
        started = time.perf_counter()
        with socket.create_connection((host, 443), timeout=timeout):
            return round((time.perf_counter() - started) * 1000, 1)
    except OSError:
        return None

def tcp_check(host: str, port: int = 443, timeout: float = 3.0) -> tuple[bool, str]:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True, f"TCP connection to {host}:{port} succeeded"
    except OSError as exc:
        return False, str(exc)
