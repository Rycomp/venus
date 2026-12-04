"""Application constants and logging."""
from __future__ import annotations
import logging
import os
from pathlib import Path

APP_NAME = "Venus"
SINGLE_INSTANCE_KEY = "Venus.Desktop.SingleInstance"
APP_DIR = Path(os.environ.get("APPDATA", Path.home())) / "Venus"
LOG_FILE = APP_DIR / "venus.log"

def setup_logging() -> None:
    APP_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        handlers=[logging.FileHandler(LOG_FILE, encoding="utf-8"), logging.StreamHandler()],
        force=True,
    )
