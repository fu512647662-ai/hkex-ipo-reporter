from http.client import IncompleteRead
from pathlib import Path
from urllib.error import URLError

from hkex_ipo_reporter.documents import (
    download_filing_assets,
    find_existing_company_dir,
    parse_detail_chapter_links,
    plan_filing_paths,
)
from hkex_ipo_reporter.models import FilingRecord


def test_plan_filing_paths_creates_expected_locations(tmp_path: Path) -> None:
    record = FilingRecord(
        filing_date="2026-03-27",
        title="申請版本（第一次呈交）",
        company_name="Example Holdings Limited",
        detail_url="https://example.com/detail.htm",
        pdf_url="https://example.com/file.pdf",
        market="SEHK",
    )

    paths = plan_filing_paths(tmp_path, record)

    assert paths.company_dir == tmp_path / "source" / "example-holdings-limited"
    assert paths.pdf_path == tmp_path / "source" / "example-holdings-limited" / "filing.pdf"
    assert paths.detail_path == tmp_path / "source" / "example-holdings-limited" / "detail.html"
    assert paths.chapters_dir == tmp_path / "source" / "example-holdings-limited" / "chapters"
    assert paths.text_path == tmp_path / "source" / "example-holdings-limited" / "extracted.txt"
    assert paths.report_path == tmp_path / "reports" / "2026-03-27-example-holdings-limited.md"


def test_parse_detail_chapter_links_extracts_named_pdfs() -> None:
    html = """
    <html><body>
    <a href="a1.pdf">概要</a>
    <a href="a2.pdf">業務</a>
    <a href="a3.pdf">財務資料</a>
    </body></html>
    """
    links = parse_detail_chapter_links(html, "https://www1.hkexnews.hk/app/sehk/2026/000002/example-chapters.htm")
    assert [link.title for link in links] == ["概要", "業務", "財務資料"]
    assert links[0].url == "https://www1.hkexnews.hk/app/sehk/2026/000002/a1.pdf"


def test_find_existing_company_dir_finds_previous_run_source(tmp_path: Path) -> None:
    current_run = tmp_path / "runs" / "2026-03-27"
    previous_source = tmp_path / "runs" / "2026-03-26" / "source" / "example-holdings-limited"
    previous_source.mkdir(parents=True)
    (previous_source / "filing.pdf").write_bytes(b"pdf")

    existing = find_existing_company_dir(current_run, "example-holdings-limited")

    assert existing == previous_source


def test_download_filing_assets_reuses_previous_company_files_without_redownloading(
    monkeypatch,
    tmp_path: Path,
) -> None:
    run_dir = tmp_path / "runs" / "2026-03-27"
    previous_source = tmp_path / "runs" / "2026-03-26" / "source" / "example-holdings-limited"
    previous_source.mkdir(parents=True)
    (previous_source / "filing.pdf").write_bytes(b"pdf")
    (previous_source / "detail.html").write_text("<html>saved</html>", encoding="utf-8")
    (previous_source.parents[1] / "companies.csv").write_text(
        "filing_date,detail_url,pdf_url\n2026-03-27,https://example.com/detail.htm,https://example.com/file.pdf\n",
        encoding="utf-8",
    )
    (previous_source / "chapters").mkdir()
    (previous_source / "chapters" / "概要.pdf").write_bytes(b"chapter")

    record = FilingRecord(
        filing_date="2026-03-27",
        title="申請版本（第一次呈交）",
        company_name="Example Holdings Limited",
        detail_url="https://example.com/detail.htm",
        pdf_url="https://example.com/file.pdf",
        market="SEHK",
    )

    calls: list[tuple[str, Path]] = []

    def fake_download(url: str, destination: Path) -> None:
        calls.append((url, destination))

    monkeypatch.setattr("hkex_ipo_reporter.documents._download_to_path", fake_download)

    paths = download_filing_assets(run_dir, record)

    assert calls == []
    assert paths.company_dir == run_dir / "source" / "example-holdings-limited"
    assert (paths.company_dir / "filing.pdf").read_bytes() == b"pdf"
    assert (paths.company_dir / "detail.html").read_text(encoding="utf-8") == "<html>saved</html>"
    assert (paths.company_dir / "chapters" / "概要.pdf").read_bytes() == b"chapter"


def test_download_filing_assets_retries_transient_main_file_download(monkeypatch, tmp_path: Path) -> None:
    run_dir = tmp_path / "runs" / "2026-03-28"
    record = FilingRecord(
        filing_date="2026-03-28",
        title="申請版本（第一次呈交）",
        company_name="Example Holdings Limited",
        detail_url="https://example.com/detail.htm",
        pdf_url="https://example.com/file.pdf",
        market="SEHK",
    )

    attempts = {"count": 0}

    def fake_urlopen(url: str, timeout: int = 30):
        attempts["count"] += 1
        if attempts["count"] == 1:
            raise URLError("temporary ssl eof")

        class Response:
            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc, tb):
                return False

            def read(self) -> bytes:
                return b"ok"

        return Response()

    monkeypatch.setattr("hkex_ipo_reporter.documents.urlopen", fake_urlopen)
    monkeypatch.setattr(
        "hkex_ipo_reporter.documents.parse_detail_chapter_links",
        lambda html, base_url: [],
    )

    paths = download_filing_assets(run_dir, record)

    assert attempts["count"] >= 2
    assert paths.pdf_path is not None
    assert paths.pdf_path.read_bytes() == b"ok"


def test_download_filing_assets_retries_incomplete_read_on_main_file(monkeypatch, tmp_path: Path) -> None:
    run_dir = tmp_path / "runs" / "2026-03-28"
    record = FilingRecord(
        filing_date="2026-03-28",
        title="申請版本（第一次呈交）",
        company_name="Example Holdings Limited",
        detail_url="https://example.com/detail.htm",
        pdf_url="https://example.com/file.pdf",
        market="SEHK",
    )

    attempts = {"count": 0}

    def fake_urlopen(url: str, timeout: int = 30):
        attempts["count"] += 1

        class Response:
            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc, tb):
                return False

            def read(self) -> bytes:
                if attempts["count"] == 1:
                    raise IncompleteRead(b"partial", 4)
                return b"ok"

        return Response()

    monkeypatch.setattr("hkex_ipo_reporter.documents.urlopen", fake_urlopen)
    monkeypatch.setattr(
        "hkex_ipo_reporter.documents.parse_detail_chapter_links",
        lambda html, base_url: [],
    )

    paths = download_filing_assets(run_dir, record)

    assert attempts["count"] >= 2
    assert paths.pdf_path is not None
    assert paths.pdf_path.read_bytes() == b"ok"


def test_download_filing_assets_skips_failed_chapter_downloads(monkeypatch, tmp_path: Path) -> None:
    run_dir = tmp_path / "runs" / "2026-03-28"
    record = FilingRecord(
        filing_date="2026-03-28",
        title="申請版本（第一次呈交）",
        company_name="Example Holdings Limited",
        detail_url="https://example.com/detail.htm",
        pdf_url="https://example.com/file.pdf",
        market="SEHK",
    )

    def fake_download(url: str, destination: Path) -> None:
        if destination.name == "風險因素.pdf":
            raise URLError("temporary ssl eof")
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(b"ok")

    monkeypatch.setattr("hkex_ipo_reporter.documents._download_to_path", fake_download)
    monkeypatch.setattr(
        "hkex_ipo_reporter.documents.parse_detail_chapter_links",
        lambda html, base_url: [
            type("Link", (), {"title": "概要", "url": "https://example.com/overview.pdf"})(),
            type("Link", (), {"title": "風險因素", "url": "https://example.com/risk.pdf"})(),
        ],
    )

    paths = download_filing_assets(run_dir, record)

    assert (paths.chapters_dir / "概要.pdf").exists()
    assert not (paths.chapters_dir / "風險因素.pdf").exists()


def test_download_filing_assets_continues_when_detail_page_download_fails(monkeypatch, tmp_path: Path) -> None:
    run_dir = tmp_path / "runs" / "2026-03-28"
    record = FilingRecord(
        filing_date="2026-03-28",
        title="申請版本（第一次呈交）",
        company_name="Example Holdings Limited",
        detail_url="https://example.com/detail.htm",
        pdf_url="https://example.com/file.pdf",
        market="SEHK",
    )

    def fake_download(url: str, destination: Path) -> None:
        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.name == "detail.html":
            raise URLError("ssl handshake failure")
        destination.write_bytes(b"ok")

    monkeypatch.setattr("hkex_ipo_reporter.documents._download_to_path", fake_download)

    paths = download_filing_assets(run_dir, record)

    assert paths.pdf_path is not None
    assert paths.pdf_path.exists()
    assert paths.detail_path is not None
    assert not paths.detail_path.exists()
    assert not paths.chapters_dir.exists()
