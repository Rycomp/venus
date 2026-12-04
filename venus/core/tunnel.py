"""Tunnel providers. Monitor-only is the safe default; WireGuard uses an explicit profile."""
from __future__ import annotations
import os
import subprocess
from pathlib import Path
from dataclasses import dataclass

@dataclass
class TunnelResult:
    ok: bool
    message: str
    active: bool = False

class TunnelProvider:
    name = "Monitor only"
    def connect(self, config_path: str = "") -> TunnelResult:
        return TunnelResult(True, "Monitoring session started. No encrypted tunnel is active.", False)
    def disconnect(self) -> TunnelResult:
        return TunnelResult(True, "Monitoring session stopped.", False)
    def status(self) -> bool:
        return False

class WireGuardProvider(TunnelProvider):
    name = "WireGuard"
    def __init__(self) -> None:
        self.interface = ""

    def connect(self, config_path: str = "") -> TunnelResult:
        if os.name != "nt":
            return TunnelResult(False, "Automatic WireGuard service control is currently supported on Windows only.")
        path = Path(config_path).expanduser()
        if not path.is_file() or path.suffix.lower() != ".conf":
            return TunnelResult(False, "Choose a valid WireGuard .conf profile first.")
        try:
            text = path.read_text(encoding="utf-8")
            if "[Interface]" not in text or "[Peer]" not in text:
                return TunnelResult(False, "The selected file does not look like a WireGuard profile.")
        except OSError as exc:
            return TunnelResult(False, f"Could not read profile: {exc}")
        exe_candidates = [
            Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "WireGuard" / "wireguard.exe",
            Path(os.environ.get("ProgramFiles(x86)", "C:/Program Files (x86)")) / "WireGuard" / "wireguard.exe",
        ]
        exe = next((p for p in exe_candidates if p.exists()), None)
        if exe is None:
            return TunnelResult(False, "WireGuard for Windows was not found. Install it from the official WireGuard website.")
        # Installing or controlling a tunnel service requires Windows administrator approval.
        try:
            proc = subprocess.run([str(exe), "/installtunnelservice", str(path)], capture_output=True,
                                  text=True, timeout=20, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            if proc.returncode != 0:
                detail = (proc.stderr or proc.stdout).strip()
                return TunnelResult(False, detail or "Windows refused to install the tunnel service. Administrator approval may be required.")
            self.interface = path.stem
            return TunnelResult(True, f"WireGuard service requested for profile '{path.stem}'. Verify its status in WireGuard.", True)
        except (OSError, subprocess.TimeoutExpired) as exc:
            return TunnelResult(False, f"Could not start WireGuard: {exc}")

    def disconnect(self) -> TunnelResult:
        if not self.interface:
            return TunnelResult(True, "No Venus-started WireGuard service is recorded.", False)
        exe = Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "WireGuard" / "wireguard.exe"
        if not exe.exists():
            return TunnelResult(False, "WireGuard executable was not found.")
        try:
            proc = subprocess.run([str(exe), "/uninstalltunnelservice", self.interface], capture_output=True,
                                  text=True, timeout=15, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            if proc.returncode == 0:
                self.interface = ""
                return TunnelResult(True, "WireGuard tunnel service stop requested.", False)
            return TunnelResult(False, (proc.stderr or proc.stdout).strip() or "WireGuard could not stop the service.")
        except (OSError, subprocess.TimeoutExpired) as exc:
            return TunnelResult(False, str(exc))

PROVIDERS = {"monitor": TunnelProvider, "wireguard": WireGuardProvider}
