"""CLI: `python3 scripts/run.py synthesize claims.json --output DIR` (offline, stdlib only)."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from time_travel import claims, orchestrator


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="time-travel", description="Build a premortem report from a claims JSON file."
    )
    sub = parser.add_subparsers(dest="command")
    syn = sub.add_parser("synthesize", help="Build a report from a claims JSON file (offline)")
    syn.add_argument("claims_json", help="Path to a claims JSON file (schema v1)")
    syn.add_argument("--output", default="./time-travel-reports", help="Output directory")
    args = parser.parse_args(argv)

    if args.command != "synthesize":
        parser.print_help()
        sys.exit(1)
    try:
        report = orchestrator.synthesize_from_claims(args.claims_json, args.output)
    except claims.ClaimsValidationError as exc:
        print(f"synthesize: {exc}", file=sys.stderr)
        sys.exit(1)
    print(f"Plan: {report.plan_title}")
    print(f"Confidence: {report.unmitigated_confidence} -> {report.mitigated_confidence}")
    print(f"Confirmed risks: {len(report.confirmed_risks)}")
    print(f"Report written to: {Path(args.output) / report.report_id}")


if __name__ == "__main__":
    main()
