from collections.abc import Iterable
import csv
from pathlib import Path

from .models import FilingRecord


def write_run_outputs(base_dir: Path, records: Iterable[FilingRecord], run_date: str) -> Path:
    run_dir = base_dir / "runs" / run_date
    run_dir.mkdir(parents=True, exist_ok=True)
    items = list(records)

    with (run_dir / "companies.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["filing_date", "company_name", "title", "market", "detail_url", "pdf_url"],
        )
        writer.writeheader()
        for item in items:
            writer.writerow(
                {
                    "filing_date": item.filing_date,
                    "company_name": item.company_name or "",
                    "title": item.title,
                    "market": item.market or "",
                    "detail_url": item.detail_url,
                    "pdf_url": item.pdf_url or "",
                }
            )

    summary_lines = ["# HKEX Recent Filing Summary", "", f"Run date: {run_date}", ""]
    for item in items:
        summary_lines.append(f"- {item.filing_date} | {item.company_name or item.title} | {item.detail_url}")
    (run_dir / "summary.md").write_text("\n".join(summary_lines) + "\n", encoding="utf-8")

    return run_dir
