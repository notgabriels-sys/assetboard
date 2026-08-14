"""Command-line interface for Assetboard."""

import argparse
import sys
import tomllib
from collections.abc import Sequence
from pathlib import Path

from assetboard.config import load_plan
from assetboard.report import write_bundle
from assetboard.service import inspect


def main(argv: Sequence[str] | None = None) -> int:
    """Inspect declared local assets or build a portable review bundle."""
    parser = argparse.ArgumentParser(prog="assetboard")
    subcommands = parser.add_subparsers(dest="command", required=True)
    check_parser = subcommands.add_parser("check", help="inspect declared assets read-only")
    check_parser.add_argument("plan", type=Path)
    check_parser.add_argument("--root", required=True, type=Path)
    build_parser = subcommands.add_parser("build", help="write a declared asset review bundle")
    build_parser.add_argument("plan", type=Path)
    build_parser.add_argument("--root", required=True, type=Path)
    build_parser.add_argument("--output", required=True, type=Path)
    arguments = parser.parse_args(argv)

    try:
        plan = load_plan(arguments.plan)
        assessment = inspect(plan, arguments.root)
    except (KeyError, OSError, TypeError, ValueError, tomllib.TOMLDecodeError) as error:
        print(f"assetboard: invalid plan or root: {error}", file=sys.stderr)
        return 1

    print(f"status: {assessment.status}")
    if assessment.missing_asset_ids:
        print(f"missing assets: {', '.join(assessment.missing_asset_ids)}")
    if assessment.extension_mismatch_asset_ids:
        print(f"extension mismatches: {', '.join(assessment.extension_mismatch_asset_ids)}")
    if assessment.outside_root_asset_ids:
        print(f"outside selected root: {', '.join(assessment.outside_root_asset_ids)}")
    if assessment.unresolved_asset_ids:
        print(f"unresolved declared assets: {', '.join(assessment.unresolved_asset_ids)}")
    if arguments.command == "build":
        try:
            write_bundle(plan, assessment, arguments.output)
        except (FileExistsError, OSError) as error:
            print(f"assetboard: could not write review bundle: {error}", file=sys.stderr)
            return 1
        print(f"wrote review bundle: {arguments.output.name}")
    return 0 if assessment.status == "declared" else 2


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
