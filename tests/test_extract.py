from pathlib import Path

from hkex_ipo_reporter.documents import FilingPaths
from hkex_ipo_reporter.extract import (
    clean_extracted_text,
    extract_chapter_text,
    extract_filing_text,
    extract_pdf_text,
    html_to_text,
)


def test_html_to_text_keeps_meaningful_lines() -> None:
    html = """
    <html><body>
    <h1>公司概覽</h1>
    <p>本公司主要從事智能製造。</p>
    <p>2025年收入為人民幣100百萬元。</p>
    </body></html>
    """
    text = html_to_text(html)
    assert "公司概覽" in text
    assert "本公司主要從事智能製造。" in text
    assert "2025年收入為人民幣100百萬元。" in text


def test_extract_pdf_text_reads_all_pages(monkeypatch, tmp_path: Path) -> None:
    pdf_path = tmp_path / "filing.pdf"
    pdf_path.write_bytes(b"fake pdf")

    class FakePage:
        def __init__(self, text: str) -> None:
            self._text = text

        def extract_text(self) -> str:
            return self._text

    class FakeReader:
        def __init__(self, path: Path) -> None:
            assert path == pdf_path
            self.pages = [FakePage("第一頁內容"), FakePage("第二頁內容")]

    monkeypatch.setattr("hkex_ipo_reporter.extract.PdfReader", FakeReader)
    text = extract_pdf_text(pdf_path)
    assert "第一頁內容" in text
    assert "第二頁內容" in text


def test_extract_filing_text_falls_back_to_pdf_without_html(monkeypatch, tmp_path: Path) -> None:
    company_dir = tmp_path / "source" / "example"
    company_dir.mkdir(parents=True)
    pdf_path = company_dir / "filing.pdf"
    pdf_path.write_bytes(b"fake pdf")

    monkeypatch.setattr("hkex_ipo_reporter.extract.extract_pdf_text", lambda path: "財務資料\n收入 100")

    paths = FilingPaths(
        company_dir=company_dir,
        pdf_path=pdf_path,
        detail_path=None,
        chapters_dir=company_dir / "chapters",
        text_path=company_dir / "extracted.txt",
        report_path=tmp_path / "reports" / "report.md",
    )
    text = extract_filing_text(paths)
    assert "收入 100" in text
    assert paths.text_path.read_text(encoding="utf-8") == text


def test_extract_filing_text_prefers_html_over_pdf_when_html_exists(monkeypatch, tmp_path: Path) -> None:
    company_dir = tmp_path / "source" / "example"
    company_dir.mkdir(parents=True)
    detail_path = company_dir / "detail.html"
    detail_path.write_text("<p>公司概覽</p><p>智能製造</p>", encoding="utf-8")
    pdf_path = company_dir / "filing.pdf"
    pdf_path.write_bytes(b"fake pdf")

    monkeypatch.setattr("hkex_ipo_reporter.extract.extract_pdf_text", lambda path: "亂碼內容 Ͼˏ ዄ΂")

    paths = FilingPaths(
        company_dir=company_dir,
        pdf_path=pdf_path,
        detail_path=detail_path,
        chapters_dir=company_dir / "chapters",
        text_path=company_dir / "extracted.txt",
        report_path=tmp_path / "reports" / "report.md",
    )
    text = extract_filing_text(paths)
    assert "公司概覽" in text
    assert "亂碼內容" not in text


def test_clean_extracted_text_removes_css_and_bullets() -> None:
    raw_text = """
    .normfont {font-family:Arial}
    .colorfont {color:#336699}
    申請版本
    ►
    目錄
    ►
    概要
    ►
    風險因素
    """
    cleaned = clean_extracted_text(raw_text)
    assert ".normfont" not in cleaned
    assert "►" not in cleaned
    assert "概要" in cleaned


def test_extract_chapter_text_uses_fitz_subprocess(monkeypatch, tmp_path: Path) -> None:
    pdf_path = tmp_path / "chapter.pdf"
    pdf_path.write_bytes(b"fake pdf")

    class Result:
        def __init__(self) -> None:
            self.returncode = 0
            self.stdout = "概要\\n我們是一家人工智能公司。"
            self.stderr = ""

    monkeypatch.setattr("hkex_ipo_reporter.extract.subprocess.run", lambda *args, **kwargs: Result())
    text = extract_chapter_text(pdf_path)
    assert "人工智能公司" in text
