import json
import sys
from datetime import date
import pytest

from hkex_ipo_reporter.documents import find_existing_company_dir
from hkex_ipo_reporter.models import FilingRecord
from hkex_ipo_reporter.output import write_run_outputs
from tools import update_ledger_from_run
from tools import build_hkex_ledger_xlsx, verify_hkex_ledger_xlsx
from tools.check_hkex_window import check_index


def test_reused_company_name_cannot_substitute_an_old_proof(tmp_path):
    old = FilingRecord("2026-01-02", "AP", "Example", "https://example.org/old.htm", "old.pdf", "GEM")
    new = FilingRecord("2026-09-10", "AP", "Example", "https://example.org/new.htm", "new.pdf", "GEM")
    previous = write_run_outputs(tmp_path, [old], old.filing_date)
    source = previous / "source" / old.slug
    source.mkdir(parents=True)
    (source / "detail.html").write_text("<html>archived</html>")
    (source / "filing.pdf").write_bytes(b"old")
    current = previous.parent / new.filing_date
    assert find_existing_company_dir(current, new.slug, new) is None
    assert find_existing_company_dir(current, old.slug, old) == source


def test_fallback_preserves_verified_facts_and_brief(tmp_path, monkeypatch):
    filing = FilingRecord("2026-09-10", "AP", "Example", "detail.htm", "proof.pdf", "GEM")
    today = write_run_outputs(tmp_path, [filing], filing.filing_date)
    (today / "daily-brief.md").write_text("verified data", encoding="utf-8")
    brief = today / "fundamentals-brief.md"
    brief.write_text("Revenue 700", encoding="utf-8")
    ledger = today.parent / "hkex-ipo-ledger.json"
    before = json.dumps([{"company": "Example", "latest_revenue": "700"}]).encode()
    ledger.write_bytes(before)
    monkeypatch.setattr(update_ledger_from_run, "ROOT", tmp_path)
    monkeypatch.setattr(update_ledger_from_run, "LEDGER_PATH", ledger)
    monkeypatch.setattr(sys, "argv", ["update", "--run-date", filing.filing_date])
    update_ledger_from_run.main()
    assert ledger.read_bytes() == before
    assert brief.read_text(encoding="utf-8") == "Revenue 700"


def test_public_index_uses_document_date_and_checks_previous_submissions():
    payload = {"uDate": "11/12/2026", "genDate": "1797033600000", "app": [{
        "id": 123, "a": "Example", "d": "10/09/2026",
        "ls": [{"d": "07/12/2026", "nF": "聆訊後資料集（第一次呈交）"}],
        "ps": [{"d": "10/09/2026", "nF": "申請版本（第一次呈交）"}],
    }]}
    start, end = date(2026, 12, 5), date(2026, 12, 12)
    summary, events, notes = check_index(payload, "gem", start, end)
    assert (summary["window_first_proofs"], events, notes) == (0, {}, [])
    key = ("gem", "123", "2026-09-10")
    summary, events, notes = check_index(payload, "gem", start, end, {key})
    assert (summary["window_first_proofs"], events, notes) == (0, {key: "Example"}, [])


def test_verifier_detects_an_outdated_financial_cell(tmp_path, monkeypatch):
    workbook = tmp_path / "ledger.xlsx"
    data = workbook.with_suffix(".json")
    builder = build_hkex_ledger_xlsx
    monkeypatch.setattr(builder, "DATA_PATH", data)
    monkeypatch.setattr(builder, "OUTPUT_PATH", workbook)
    monkeypatch.setattr(verify_hkex_ledger_xlsx, "EXPECTED_SNIPPETS", ["递表日期"])
    row = {key: "样例" for key in builder.HEADER_MAP}
    row["filing_date"] = "2026-09-10"
    data.write_text(json.dumps([row]), encoding="utf-8")
    builder.build_workbook()
    verify_hkex_ledger_xlsx.verify_xlsx(workbook)
    row["latest_profit"] = "1,000.0 万元"
    data.write_text(json.dumps([row]), encoding="utf-8")
    with pytest.raises(ValueError, match="G2"):
        verify_hkex_ledger_xlsx.verify_xlsx(workbook)
