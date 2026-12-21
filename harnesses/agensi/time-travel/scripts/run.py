"""Entry point: python3 run.py synthesize <claims.json> [--output DIR]

Adds this folder to the import path itself, so it works under `python3 -I`
and from any working directory.
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from time_travel.cli import main  # noqa: E402

if __name__ == "__main__":
    main()
