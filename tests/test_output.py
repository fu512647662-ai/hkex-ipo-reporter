from pathlib import Path

from hkex_ipo_reporter.models import FilingRecord
from hkex_ipo_reporter.output import write_run_outputs


def test_write_run_outputs_creates_csv_and_summary(tmp_path: Path) -> None:
    record = FilingRecord(
        filing_date="2026-03-26",
        title="Application Proof (1st Submission)",
        company_name="Example Holdings Limited",
        detail_url="https://example.com/detail",
        pdf_url="https://example.com/file.pdf",
        market="Main Board",
    )
    run_dir = write_run_outputs(tmp_path, [record], run_date="2026-03-26")
    assert (run_dir / "companies.csv").exists()
    assert (run_dir / "summary.md").exists()
