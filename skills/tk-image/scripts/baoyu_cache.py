"""Compatibility entry point for the shared external skill cache."""
from pathlib import Path
import runpy


if __name__ == "__main__":
    tool = Path(__file__).resolve().parents[2] / "tk-skill-vet/scripts/external_skill_cache.py"
    runpy.run_path(str(tool), run_name="__main__")
