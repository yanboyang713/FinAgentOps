#!/usr/bin/env python3
"""Backward-compatible launcher for the exact small-model audit."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
from finagentops.evaluation.audit_scalable_model import main

if __name__ == "__main__":
    main()
