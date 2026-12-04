"""Stable build.py entry point for the Venus Windows executable."""
from __future__ import annotations

import sys

from make import main


if __name__ == "__main__":
    sys.exit(main())
