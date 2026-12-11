"""Backward-compatible entry point for site-scaling plots."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
from finagentops.visualization.plot_scaling import *  # noqa: F401,F403
from finagentops.visualization.plot_scaling import main

if __name__ == "__main__":
    main()
