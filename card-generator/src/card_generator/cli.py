"""Command-line interface.

Exit codes: 0 success, 1 validation failed, 2 unusable arguments, CSV or configuration.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .config import ConfigError, load_config
from .loader import CatalogError, load_cards
from .models import Issue
from .pipeline import generate, validate


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="card_generator", description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--config", type=Path, default=Path("config/layout.yaml"))
    common.add_argument("--csv", type=Path, help="default: paths.cards_csv from the configuration")
    commands.add_parser("validate", parents=[common], help="check the catalog, write nothing")
    render = commands.add_parser("render", parents=[common], help="generate PNGs, PDFs and report")
    render.add_argument("--output", type=Path, default=Path("output"))
    render.add_argument("--mode", choices=("strict", "preview"), default="strict")
    args = parser.parse_args(argv)

    try:
        config = load_config(args.config)
        cards = load_cards(args.csv or config.paths.cards_csv)
        if args.command == "validate":
            _, issues = validate(cards, config)
            _print_issues(issues)
            print(f"{len(cards)} cards, {len(issues)} issues")
            return 1 if issues else 0
        result = generate(cards, config, args.output, args.mode)
    except (ConfigError, CatalogError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    except OSError as error:
        print(f"error: cannot write output: {error}", file=sys.stderr)
        return 2

    _print_issues(result.issues)
    summary = result.report["summary"]
    if not result.ok:
        print(f"Strict validation failed with {len(result.issues)} issues; no deck was generated.")
    else:
        print(f"Rendered {summary['rendered']} of {summary['total_entries']} cards, "
              f"skipped {summary['skipped']}.")
        for paper, pages in result.report["pdf_page_counts"].items():
            print(f"  {paper}: {pages} pages")
    print(f"Report: {result.report_path}")
    return 0 if result.ok else 1


def _print_issues(issues: list[Issue]) -> None:
    for issue in issues:
        label = "ERROR  " if issue.skip else "WARNING"
        name = issue.card.filename or "(no filename)"
        print(f"{label} row {issue.card.row} {name}: {issue.message}", file=sys.stderr)
