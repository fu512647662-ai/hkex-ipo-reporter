import csv
from dataclasses import dataclass
from html.parser import HTMLParser
from http.client import IncompleteRead
from pathlib import Path
import shutil
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin
from urllib.request import urlopen

from .models import FilingRecord


RESEARCH_CHAPTER_TITLES = (
    "概要",
    "業務",
    "風險因素",
    "財務資料",
    "主要股東",
    "董事及高級管理層",
    "行業概覽",
    "歷史、發展及公司架構",
)
_DOWNLOAD_RETRIES = 3
_DOWNLOAD_TIMEOUT_SECONDS = 30
_RETRY_DELAY_SECONDS = 1.0


@dataclass(slots=True)
class ChapterLink:
    title: str
    url: str


@dataclass(slots=True)
class FilingPaths:
    company_dir: Path
    pdf_path: Path | None
    detail_path: Path | None
    chapters_dir: Path
    text_path: Path
    report_path: Path


class _ChapterLinkParser(HTMLParser):
    def __init__(self, base_url: str) -> None:
        super().__init__()
        self.base_url = base_url
        self.links: list[ChapterLink] = []
        self._href: str | None = None
        self._text: list[str] = []
        self._capture = False

    def handle_starttag(self, tag: str, attrs) -> None:  # type: ignore[override]
        attributes = dict(attrs)
        if tag == "a" and "href" in attributes:
            self._href = attributes["href"]
            self._capture = True
            self._text = []

    def handle_data(self, data: str) -> None:  # type: ignore[override]
        if self._capture:
            self._text.append(data)

    def handle_endtag(self, tag: str) -> None:  # type: ignore[override]
        if tag == "a" and self._capture and self._href:
            title = "".join(self._text).strip()
            if title:
                self.links.append(ChapterLink(title=title, url=urljoin(self.base_url, self._href)))
            self._href = None
            self._capture = False
            self._text = []


def plan_filing_paths(run_dir: Path, record: FilingRecord) -> FilingPaths:
    company_dir = run_dir / "source" / record.slug
    pdf_path = company_dir / "filing.pdf" if record.pdf_url else None
    detail_path = company_dir / "detail.html" if record.detail_url else None
    chapters_dir = company_dir / "chapters"
    text_path = company_dir / "extracted.txt"
    report_path = run_dir / "reports" / f"{record.filing_date}-{record.slug}.md"
    return FilingPaths(
        company_dir=company_dir,
        pdf_path=pdf_path,
        detail_path=detail_path,
        chapters_dir=chapters_dir,
        text_path=text_path,
        report_path=report_path,
    )


def parse_detail_chapter_links(html: str, base_url: str) -> list[ChapterLink]:
    parser = _ChapterLinkParser(base_url)
    parser.feed(html)
    return [link for link in parser.links if link.title in RESEARCH_CHAPTER_TITLES]


def _download_to_path(url: str, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    last_error: Exception | None = None
    for attempt in range(1, _DOWNLOAD_RETRIES + 1):
        try:
            with urlopen(url, timeout=_DOWNLOAD_TIMEOUT_SECONDS) as response:
                destination.write_bytes(response.read())
            return
        except HTTPError:
            raise
        except (URLError, IncompleteRead) as error:
            last_error = error
            if attempt == _DOWNLOAD_RETRIES:
                break
            time.sleep(_RETRY_DELAY_SECONDS)
    if last_error is not None:
        raise last_error


def _safe_chapter_slug(title: str) -> str:
    return title.replace(" ", "").replace("（", "-").replace("）", "").replace("/", "-")


def _matches_archived_filing(run: Path, source: Path, record: FilingRecord) -> bool:
    catalog = run / "companies.csv"
    if not catalog.is_file() or not (record.pdf_url or record.detail_url):
        return False
    with catalog.open(encoding="utf-8-sig", newline="") as handle:
        matched = any(
            row.get("filing_date") == record.filing_date
            and row.get("detail_url") == record.detail_url
            and (row.get("pdf_url") or "") == (record.pdf_url or "")
            for row in csv.DictReader(handle)
        )
    if not matched:
        return False
    required = [source / "filing.pdf"] if record.pdf_url else []
    if record.detail_url.endswith((".htm", ".html")):
        page = source / "detail.html"
        if not page.is_file() or not page.stat().st_size:
            return False
        links = parse_detail_chapter_links(page.read_text(encoding="utf-8"), record.detail_url)
        required.extend(source / "chapters" / f"{_safe_chapter_slug(link.title)}.pdf" for link in links)
    return all(path.is_file() and path.stat().st_size for path in required)


def find_existing_company_dir(run_dir: Path, company_slug: str, record: FilingRecord | None = None) -> Path | None:
    runs_root = run_dir.parent
    if not runs_root.exists():
        return None
    for other_run in sorted(runs_root.iterdir(), reverse=True):
        if not other_run.is_dir() or other_run == run_dir:
            continue
        candidate = other_run / "source" / company_slug
        if candidate.is_dir() and (record is None or _matches_archived_filing(other_run, candidate, record)):
            return candidate
    return None


def download_filing_assets(run_dir: Path, record: FilingRecord) -> FilingPaths:
    paths = plan_filing_paths(run_dir, record)
    existing_dir = find_existing_company_dir(run_dir, record.slug, record)
    if existing_dir is not None and not paths.company_dir.exists():
        shutil.copytree(existing_dir, paths.company_dir)
        return paths
    paths.company_dir.mkdir(parents=True, exist_ok=True)
    if record.pdf_url and paths.pdf_path is not None:
        _download_to_path(record.pdf_url, paths.pdf_path)
    if record.detail_url and paths.detail_path is not None and record.detail_url.endswith((".htm", ".html")):
        try:
            _download_to_path(record.detail_url, paths.detail_path)
        except URLError:
            return paths
        links = parse_detail_chapter_links(paths.detail_path.read_text(encoding="utf-8"), record.detail_url)
        for link in links:
            try:
                _download_to_path(link.url, paths.chapters_dir / f"{_safe_chapter_slug(link.title)}.pdf")
            except URLError:
                continue
    return paths
