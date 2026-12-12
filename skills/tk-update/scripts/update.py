#!/usr/bin/env python3
"""Run the TigerKit-only update entry point through the installed bootstrap."""

from pathlib import Path
import runpy
import sys


if __name__ == "__main__":
    launcher = Path(__file__).resolve()
    bootstrap = launcher.parents[2] / "tk-sync/scripts/sync.py"
    if not bootstrap.is_file():
        sys.exit("TigerKit 설치 안내에 따라 tk-update와 tk-sync 패키지를 먼저 설치하세요.")
    if "--legacy-backends" in sys.argv[1:]:
        sys.exit("외부 도구는 /tk-update third-party로 점검하세요.")
    sys.argv.insert(1, "--tigerkit-only")
    runpy.run_path(str(bootstrap), run_name="__main__", init_globals={"_UPDATE_LAUNCHER": launcher})
