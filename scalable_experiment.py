"""Backward-compatible entry point for site-count scaling experiments."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
from finagentops.simulation.scalable_experiment import *  # noqa: F401,F403
from finagentops.simulation.scalable_experiment import main

if __name__ == "__main__":
    main()
