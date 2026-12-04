"""Read-only network diagnostics used by the desktop UI."""
from __future__ import annotations
import socket
from dataclasses import dataclass
from venus.core.probes import ping, tcp_check

@dataclass
class Check:
    name: str
    ok: bool | None
    detail: str

def run_diagnostics(target: str = "1.1.1.1") -> list[Check]:
    results: list[Check] = []
    try:
        socket.gethostbyname("example.com")
        results.append(Check("DNS resolution", True, "example.com resolved successfully"))
    except OSError as exc:
        results.append(Check("DNS resolution", False, str(exc)))
    latency = ping(target, 2.0)
    results.append(Check("Latency", latency is not None, f"{latency} ms" if latency is not None else f"No response from {target}"))
    ok, detail = tcp_check("1.1.1.1", 443, 3.0)
    results.append(Check("Internet TCP reachability", ok, detail))
    ok, detail = tcp_check("example.com", 443, 3.0)
    results.append(Check("HTTPS + DNS", ok, detail))
    return results
