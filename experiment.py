"""Backward-compatible entry point for the legacy synthetic baseline."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
from finagentops.baselines.legacy_experiment import *  # noqa: F401,F403
from finagentops.baselines.legacy_experiment import main

if __name__ == "__main__":
    main()
