"""Backward-compatible entry point for the primary simulator."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
from finagentops.simulation.integrated_experiment import *  # noqa: F401,F403
from finagentops.simulation.integrated_experiment import main

if __name__ == "__main__":
    main()
