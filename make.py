"""Build Venus into a single Windows executable.

    py make.py          -> installs what is needed (no admin rights required),
                           generates the icon and produces Venus.exe next to this file.
    py make.py --run    -> just launch the app from source instead of building.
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
    cmd = [sys.executable, "-m", "pip", "install", "--user", "--disable-pip-version-check", *packages]
    print(">", " ".join(cmd))
    if subprocess.call(cmd) != 0:
        raise SystemExit("Could not install the required packages. Check your internet connection.")


def ensure_deps() -> None:
    try:
        import PySide6  # noqa: F401
        import psutil  # noqa: F401
        import PyInstaller  # noqa: F401
        import PIL  # noqa: F401
    except ImportError:
        pip_install("PySide6", "psutil", "pyinstaller", "Pillow")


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


def build() -> None:
    ensure_deps()
    ico = make_icon()
    for d in ("build", "dist"):
        shutil.rmtree(ROOT / d, ignore_errors=True)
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
        raise SystemExit("PyInstaller failed. Scroll up for the error.")
    exe = ROOT / "dist" / ("Venus.exe" if os.name == "nt" else "Venus")
    if exe.exists():
        target = ROOT / exe.name
        shutil.copy2(exe, target)
        print(f"\nDone. Your application is here:\n  {target}")
    else:
        raise SystemExit("Build finished but Venus.exe was not found.")


if __name__ == "__main__":
    if "--run" in sys.argv:
        ensure_deps()
        sys.exit(subprocess.call([sys.executable, str(ROOT / "main.py")]))
    build()
