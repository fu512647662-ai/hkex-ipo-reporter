import argparse
from datetime import date
import os
from pathlib import Path

from .crawler import run_crawl
from .output import write_run_outputs
from .pipeline import process_filings


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("--days", type=int, default=3)
    parser.add_argument("--output-dir", type=Path, default=Path("."))
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    skip_crawl = os.environ.get("HKEX_IPO_REPORTER_SKIP_CRAWL") == "1"
    records = [] if skip_crawl else run_crawl(args.days)
    run_dir = write_run_outputs(args.output_dir, records, run_date=str(date.today()))
    if records:
        process_filings(run_dir, records)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
