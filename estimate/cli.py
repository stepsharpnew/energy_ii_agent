from __future__ import annotations

import argparse
from pathlib import Path

from estimate.pipeline import EstimatePipeline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="estimate", description="Estimate automation MVP CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    run_parser = subparsers.add_parser("run", help="Process a folder with .sobx, .xlsx, and PDF files")
    run_parser.add_argument("input_dir", type=Path)
    run_parser.add_argument("--out", type=Path, required=True)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "run":
        result = EstimatePipeline().run(args.input_dir, args.out)
        print(f"final: {result['final']}")
        print(f"report: {result['report']}")
        print(f"patch_log: {result['patch_log']}")
        print(f"normalized: {result['normalized']}")
        return 0

    parser.error(f"Unknown command: {args.command}")
    return 2

