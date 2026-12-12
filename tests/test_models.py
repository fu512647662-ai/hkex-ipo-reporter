from hkex_ipo_reporter.models import FilingRecord


def test_filing_record_slug_prefers_company_name() -> None:
    record = FilingRecord(
        filing_date="2026-03-26",
        title="Application Proof (1st Submission)",
        company_name="Example Holdings Limited",
        detail_url="https://example.com/detail",
        pdf_url=None,
        market=None,
    )
    assert record.slug == "example-holdings-limited"


def test_filing_record_slug_preserves_chinese_text() -> None:
    record = FilingRecord(
        filing_date="2026-03-27",
        title="申請版本（第一次呈交）",
        company_name="示例甲工業股份有限公司",
        detail_url="https://example.com/detail",
        pdf_url="https://example.com/file.pdf",
        market="SEHK",
    )
    assert record.slug == "示例甲工業股份有限公司"
