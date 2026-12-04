"""Build Venus into a single Windows executable.

    py build.py         -> installs desktop build dependencies and creates Venus.exe.
    py make.py          -> backwards-compatible alias for the same build.
    py make.py --run    -> launches Venus from source.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"


def pip_install(*packages: str) -> None:
    cmd = [sys.executable, "-m", "pip", "install", "--disable-pip-version-check"]
    if sys.prefix == getattr(sys, "base_prefix", sys.prefix):
        cmd.append("--user")
    cmd.extend(packages)
    print(">", " ".join(cmd))
    if subprocess.call(cmd) != 0:
        raise SystemExit("Could not install required packages. Check Python and your internet connection.")


def ensure_deps() -> None:
    if sys.version_info < (3, 11):
        raise SystemExit("Venus requires Python 3.11 or newer.")
    missing = []
    for module, package in (
        ("PySide6", "PySide6"),
        ("psutil", "psutil"),
        ("PyInstaller", "pyinstaller"),
        ("PIL", "Pillow"),
    ):
        try:
            __import__(module)
        except ImportError:
            missing.append(package)
    if missing:
        pip_install(*missing)


def make_icon() -> Path:
    ASSETS.mkdir(exist_ok=True)
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    sys.path.insert(0, str(ROOT))
    from PySide6.QtGui import QGuiApplication
    app = QGuiApplication.instance() or QGuiApplication(sys.argv)  # noqa: F841
    from venus.ui.icons import export_ico
    ico = ASSETS / "venus.ico"
    export_ico(str(ico))
    print("Icon written:", ico)
    return ico


def build() -> Path:
    ensure_deps()
    ico = make_icon()
    for directory in ("build", "dist"):
        shutil.rmtree(ROOT / directory, ignore_errors=True)
    cmd = [
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onefile", "--windowed",
        "--name", "Venus", "--icon", str(ico),
        "--exclude-module", "tkinter", "--exclude-module", "PySide6.QtWebEngineCore",
        "--exclude-module", "PySide6.QtQuick", "--exclude-module", "PySide6.QtQml",
        "--exclude-module", "PySide6.Qt3DCore", "--exclude-module", "PySide6.QtMultimedia",
        "--exclude-module", "PySide6.QtPdf", "--exclude-module", "PySide6.QtCharts",
        str(ROOT / "main.py"),
    ]
    print(">", " ".join(cmd))
    if subprocess.call(cmd, cwd=ROOT) != 0:
        raise SystemExit("PyInstaller failed. Scroll up for the first error.")
    executable = ROOT / "dist" / ("Venus.exe" if os.name == "nt" else "Venus")
    if not executable.is_file():
        raise SystemExit("Build finished but the executable was not found.")
    target = ROOT / executable.name
    shutil.copy2(executable, target)
    print(f"\nBuild complete: {target}")
    return target


def main() -> int:
    if "--run" in sys.argv:
        ensure_deps()
        return subprocess.call([sys.executable, str(ROOT / "main.py")])
    build()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
