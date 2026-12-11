"""Backward-compatible entry point for poster result summaries."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
from finagentops.visualization.poster_metrics import *  # noqa: F401,F403
from finagentops.visualization.poster_metrics import main

if __name__ == "__main__":
    main()
