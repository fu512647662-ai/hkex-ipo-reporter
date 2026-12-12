from datetime import date

from hkex_ipo_reporter.crawler import (
    APP_INDEX_URL,
    GEM_INDEX_URL,
    parse_applicant_row,
    parse_hkex_date,
    parse_result_row,
    run_crawl,
)


def test_parse_result_row_extracts_pdf_link_when_present() -> None:
    row = {
        "filing_date": "2026-03-26",
        "title": "Example Holdings Limited - Application Proof (1st Submission)",
        "detail_url": "https://example.com/detail",
        "pdf_url": "https://example.com/file.pdf",
        "market": "Main Board",
    }
    record = parse_result_row(row)
    assert record.company_name == "Example Holdings Limited"
    assert record.pdf_url == "https://example.com/file.pdf"


def test_parse_result_row_prefers_explicit_company_name() -> None:
    row = {
        "filing_date": "2026-03-26",
        "title": "Application Proof",
        "company_name": "Example Holdings Limited",
        "detail_url": "https://example.com/detail",
        "pdf_url": "https://example.com/file.pdf",
        "market": "Main Board",
    }
    record = parse_result_row(row)
    assert record.company_name == "Example Holdings Limited"


def test_parse_applicant_row_extracts_first_submission_pdf() -> None:
    row = {
        "posting_date": "27/03/2026",
        "company_name": "示例甲工業股份有限公司",
        "records": [
            {
                "record_date": "27/03/2026",
                "doc_type": "",
                "pdf_href": "sehk/2026/000001/documents/example-notice.pdf",
                "multi_href": None,
            },
            {
                "record_date": "27/03/2026",
                "doc_type": "申請版本（第一次呈交）",
                "pdf_href": "sehk/2026/000001/documents/example-proof.pdf",
                "multi_href": "sehk/2026/000001/example-detail.htm",
            },
        ],
    }
    record = parse_applicant_row(row)
    assert record is not None
    assert record.company_name == "示例甲工業股份有限公司"
    assert record.title == "申請版本（第一次呈交）"
    assert record.pdf_url == "https://www1.hkexnews.hk/app/sehk/2026/000001/documents/example-proof.pdf"
    assert record.detail_url == "https://www1.hkexnews.hk/app/sehk/2026/000001/example-detail.htm"


def test_parse_applicant_row_ignores_rows_without_first_submission() -> None:
    row = {
        "posting_date": "27/03/2026",
        "company_name": "示例公司",
        "records": [
            {
                "record_date": "27/03/2026",
                "doc_type": "整體協調人公告－委任",
                "pdf_href": "sehk/2026/000001/documents/example-notice.pdf",
                "multi_href": None,
            }
        ],
    }
    assert parse_applicant_row(row) is None


def test_parse_hkex_date_parses_dd_mm_yyyy() -> None:
    assert parse_hkex_date("27/03/2026") == date(2026, 3, 27)


def test_run_crawl_retries_and_reads_both_boards(monkeypatch) -> None:
    calls = {"goto": [], "close": 0}

    class FakePage:
        def goto(self, url: str, wait_until: str, timeout: int) -> None:
            calls["goto"].append(url)
            self.url = url
            if len(calls["goto"]) == 1:
                raise RuntimeError("net::ERR_CONNECTION_CLOSED")

        def wait_for_selector(self, selector: str, timeout: int) -> None:
            pass

    class FakeBrowser:
        def new_page(self, viewport: dict[str, int]) -> FakePage:
            return FakePage()

        def close(self) -> None:
            calls["close"] += 1

    class FakeChromium:
        def launch(self, headless: bool) -> FakeBrowser:
            return FakeBrowser()

    class FakePlaywright:
        chromium = FakeChromium()

    class FakeContextManager:
        def __enter__(self) -> FakePlaywright:
            return FakePlaywright()

        def __exit__(self, exc_type, exc, tb) -> bool:
            return False

    monkeypatch.setattr("hkex_ipo_reporter.crawler.sync_playwright", lambda: FakeContextManager())
    monkeypatch.setattr(
        "hkex_ipo_reporter.crawler._extract_applicant_rows",
        lambda page: [
            {
                "posting_date": "28/03/2026",
                "company_name": "GEM example" if page.url == GEM_INDEX_URL else "Main board example",
                "records": [
                    {
                        "record_date": "28/03/2026",
                        "doc_type": "申請版本（第一次呈交）",
                        "pdf_href": "sehk/2026/1/documents/a.pdf",
                        "multi_href": "sehk/2026/1/a.htm",
                    }
                ],
            }
        ],
    )
    class FakeDate(date):
        @classmethod
        def today(cls) -> "FakeDate":
            return cls(2026, 3, 28)

    monkeypatch.setattr("hkex_ipo_reporter.crawler.date", FakeDate)

    records = run_crawl(3)

    assert calls["goto"] == [APP_INDEX_URL, APP_INDEX_URL, GEM_INDEX_URL]
    assert calls["close"] == 3
    assert [(r.company_name, r.market) for r in records] == [
        ("Main board example", "SEHK"),
        ("GEM example", "GEM"),
    ]
