"""Backward-compatible entry point for trace reconstruction."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
from finagentops.workloads.oat_reconstruct import *  # noqa: F401,F403
from finagentops.workloads.oat_reconstruct import main

if __name__ == "__main__":
    main()
