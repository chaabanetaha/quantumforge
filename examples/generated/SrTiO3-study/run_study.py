#!/usr/bin/env python3
"""Plan-aware QuantumForge study launcher.

This v0.5 runner validates approval gates and prints the ordered workflow.
Backend execution remains explicit: scientific assumptions must be approved in
study.yaml before an external DFT or quantum-chemistry code is launched.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import yaml


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--plan", default="study.yaml")
    parser.add_argument("--list", action="store_true", help="List workflow stages")
    args = parser.parse_args()
    payload = yaml.safe_load(Path(args.plan).read_text(encoding="utf-8"))
    errors = payload["inspection"].get("validation_errors", [])
    review = payload["inspection"].get("review_required", [])
    if errors:
        raise SystemExit("Blocking structure errors remain: " + "; ".join(errors))
    print(f"Study: {payload['study_id']}")
    for index, step in enumerate(payload["workflow"], start=1):
        gate = f" [REVIEW: {step['review_gate']}]" if step.get("review_gate") else ""
        print(f"{index:02d}. {step['id']}: {step['title']}{gate}")
    if review:
        print("\nScientific approvals still required:")
        for item in review:
            print(f"- {item}")
        print("\nEdit study.yaml only after documenting each decision.")


if __name__ == "__main__":
    main()
