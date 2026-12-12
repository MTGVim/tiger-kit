#!/usr/bin/env python3
"""Compatibility entry point for earlier tk-update aliases."""

import os
from pathlib import Path
import sys


if __name__ == "__main__":
    script = Path(__file__).resolve().with_name("tk-update.sh")
    os.execvp("bash", ["bash", str(script), *sys.argv[1:]])
