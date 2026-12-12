#!/usr/bin/env python3
"""Create a corrected audit view of a partial recurrent-sensitivity run."""
from __future__ import annotations

import argparse
import hashlib
import json
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--timeout-workflow", required=True)
    args = parser.parse_args()
    run_dir = args.run_dir if args.run_dir.is_absolute() else ROOT / args.run_dir
    config_path = args.config if args.config.is_absolute() else ROOT / args.config
    original_path = run_dir / "manifest.json"
    original = json.loads(original_path.read_text())
    config = json.loads(config_path.read_text())
    result = dict(original)
    assumptions = dict(result.get("synthetic_assumptions", {}))
    rho = config["state_persistence"]
    assumptions["state_transition"] = (
        f"Synthetic stationary refresh kernel P={rho[0]} I + (1-{rho[0]}) 1 p^T "
        f"for the fixed persistence grid {rho}; not telemetry-calibrated."
    )
    assumptions["risk_semantics"] = (
        f"Probability of at least one per-workflow SLO violation over configured "
        f"horizons H={config['horizons']}; one shared ex-ante budget over latent states "
        "and inspection outcomes. SLO feedback is observed before the next execution; "
        "state transitions are conditionally independent of the event given state/action."
    )
    assumptions["decision_timing"] = (
        "At most one noisy sensor per workflow execution, followed by placement, observed "
        "SLO outcome, and state transition before the next execution."
    )
    result["synthetic_assumptions"] = assumptions
    for cell in result.get("cells", []):
        partial_path = run_dir / (
            f"h{cell['horizon']}_rho{str(cell['state_persistence']).replace('.', 'p')}.partial.json"
        )
        if partial_path.exists():
            partial = json.loads(partial_path.read_text())
            cell["workflow_count"] = partial["workflow_count"]
            cell["workflow_ids"] = partial["workflow_ids"]
            cell["status"] = result["status"]
            cell["interrupted_workflow_id"] = args.timeout_workflow
    result["manifest_audit_correction"] = {
        "correction_type": "separate audit view; original manifest preserved unchanged",
        "original_manifest_path": str(original_path.relative_to(ROOT)),
        "original_manifest_sha256": digest(original_path),
        "config_path": str(config_path.relative_to(ROOT)),
        "config_sha256": digest(config_path),
        "finalizer_sha256": digest(Path(__file__).resolve()),
        "corrected_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "reason": "The original generic provenance text described the base H=2 model rather than this partial H=4/5 run; the audit view records the configured horizon and timeout workflow.",
    }
    output = run_dir / "manifest.audit.json"
    output.write_text(json.dumps(result, indent=2) + "\n")
    print(f"wrote corrected audit view: {output}")


if __name__ == "__main__":
    main()
