#!/usr/bin/env python3
"""Handoff for terminal snapshots installed before tk-sync moved out of skills."""
import os
from pathlib import Path
import sys


if __name__ == "__main__":
    entry = Path(__file__).resolve().parents[3] / "scripts/tk_sync/sync.py"
    os.execv(sys.executable, [sys.executable, "-B", str(entry), *sys.argv[1:]])
