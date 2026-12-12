from datetime import date, timedelta
import time
from unicodedata import normalize
from urllib.parse import urljoin

from playwright.sync_api import Page, Playwright, sync_playwright

from .models import FilingRecord


BASE_URL = "https://www1.hkexnews.hk"
APP_INDEX_URL = f"{BASE_URL}/app/appindex.html?lang=zh"
GEM_INDEX_URL = f"{APP_INDEX_URL}&mk=2"
APP_INDEX_BASE_URL = f"{BASE_URL}/app/"
FIRST_SUBMISSION_LABELS = {
    "申請版本(第一次呈交)",
    "申请版本(第一次呈交)",
    "applicationproof(1stsubmission)",
    "applicationproof(firstsubmission)",
}
_CRAWL_RETRIES = 3
_CRAWL_RETRY_DELAY_SECONDS = 1.0


def parse_result_row(row: dict[str, str | None]) -> FilingRecord:
    title = row["title"] or ""
    explicit_company_name = row.get("company_name")
    company_name = explicit_company_name or (title.split(" - ")[0] if " - " in title else title)
    return FilingRecord(
        filing_date=row["filing_date"] or "",
        title=title,
        company_name=company_name,
        detail_url=row["detail_url"] or "",
        pdf_url=row.get("pdf_url"),
        market=row.get("market"),
    )


def is_target_filing(headline: str, title: str) -> bool:
    # Legacy title-search rows can omit the submission number in their title.
    label = title.rsplit(" - ", 1)[-1].strip()
    return is_first_submission(label) or label.casefold() == "application proof"


def is_first_submission(text: str) -> bool:
    label = "".join(normalize("NFKC", text).casefold().split())
    return label in FIRST_SUBMISSION_LABELS


def parse_hkex_date(value: str) -> date:
    day, month, year = value.strip().split("/")
    return date(int(year), int(month), int(day))


def parse_applicant_row(row: dict[str, object], market: str = "SEHK") -> FilingRecord | None:
    company_name = str(row.get("company_name") or "").strip()
    records = row.get("records") or []
    if not isinstance(records, list):
        return None

    for item in records:
        if not isinstance(item, dict):
            continue
        doc_type = str(item.get("doc_type") or "").strip()
        if not is_first_submission(doc_type):
            continue

        pdf_href = str(item.get("pdf_href") or "").strip()
        multi_href = str(item.get("multi_href") or "").strip()
        record_date = str(item.get("record_date") or row.get("posting_date") or "").strip()
        filing_date = parse_hkex_date(record_date.split()[0]).isoformat()
        detail_url = urljoin(APP_INDEX_BASE_URL, multi_href or pdf_href)
        pdf_url = urljoin(APP_INDEX_BASE_URL, pdf_href) if pdf_href else None

        return parse_result_row(
            {
                "filing_date": filing_date,
                "title": doc_type,
                "company_name": company_name or None,
                "detail_url": detail_url,
                "pdf_url": pdf_url,
                "market": market,
            }
        )

    return None


def _extract_applicant_rows(page: Page) -> list[dict[str, object]]:
    table = page.locator("table.ap-phip-details-table").first
    return table.locator("tbody tr.record-ap-phip").evaluate_all(
        """(elements) => elements.map((row) => {
        const postingDate = row.querySelector('td.col-posting-date .mobile-list-body')?.innerText?.trim() ?? '';
        const companyName = row.querySelector('.applicant-name')?.innerText?.trim() ?? '';
        const records = Array.from(row.querySelectorAll('.application-record')).map((record) => {
            const pdfLink = record.querySelector('a[href$=".pdf"]');
            const multiLink = record.querySelector('a.multi-files-link');
            return {
                record_date: record.querySelector('.application-record-date')?.innerText?.trim() ?? '',
                doc_type: record.querySelector('.doc-type')?.innerText?.trim() ?? '',
                pdf_href: pdfLink?.getAttribute('href') ?? '',
                multi_href: multiLink?.getAttribute('href') ?? '',
            };
        });
        return {
            posting_date: postingDate,
            company_name: companyName,
            records,
        };
    })"""
    )


def _filter_recent_first_submissions(
    rows: list[dict[str, object]], start_date: date, end_date: date, market: str
) -> list[FilingRecord]:
    results: list[FilingRecord] = []
    for row in rows:
        parsed = parse_applicant_row(row, market)
        if parsed is None:
            continue
        filing_date = date.fromisoformat(parsed.filing_date)
        if start_date <= filing_date <= end_date:
            results.append(parsed)
    return results


def _crawl_applicant_rows(playwright: Playwright, index_url: str) -> list[dict[str, object]]:
    for attempt in range(1, _CRAWL_RETRIES + 1):
        browser = playwright.chromium.launch(headless=True)
        try:
            page = browser.new_page(viewport={"width": 1600, "height": 2200})
            page.goto(index_url, wait_until="domcontentloaded", timeout=120000)
            page.wait_for_selector("table.ap-phip-details-table tbody tr.record-ap-phip", timeout=120000)
            return _extract_applicant_rows(page)
        except Exception:
            if attempt == _CRAWL_RETRIES:
                raise
            time.sleep(_CRAWL_RETRY_DELAY_SECONDS)
        finally:
            browser.close()

    return []


def run_crawl(days: int) -> list[FilingRecord]:
    end_date = date.today()
    start_date = end_date - timedelta(days=max(days - 1, 0))
    records: list[FilingRecord] = []

    with sync_playwright() as playwright:
        for market, index_url in (("SEHK", APP_INDEX_URL), ("GEM", GEM_INDEX_URL)):
            rows = _crawl_applicant_rows(playwright, index_url)
            records.extend(_filter_recent_first_submissions(rows, start_date, end_date, market))

    return records
