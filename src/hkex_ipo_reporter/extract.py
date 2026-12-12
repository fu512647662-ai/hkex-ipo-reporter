from html.parser import HTMLParser
from pathlib import Path
import re
import subprocess
import sys

from .documents import FilingPaths

try:
    from pypdf import PdfReader
except ImportError:  # pragma: no cover
    PdfReader = None


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        value = data.strip()
        if value:
            self.parts.append(value)


def html_to_text(html: str) -> str:
    parser = _TextExtractor()
    parser.feed(html)
    return "\n".join(parser.parts)


def clean_extracted_text(text: str) -> str:
    cleaned_lines: list[str] = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith(".normfont") or line.startswith(".colorfont"):
            continue
        if line == "►":
            continue
        line = re.sub(r"\s+", " ", line)
        cleaned_lines.append(line)
    return "\n".join(cleaned_lines)


def extract_pdf_text(pdf_path: Path) -> str:
    if PdfReader is None:
        raise RuntimeError("pypdf is required for PDF extraction")
    reader = PdfReader(pdf_path)
    page_text = [page.extract_text() or "" for page in reader.pages]
    return "\n".join(part.strip() for part in page_text if part and part.strip())


def extract_chapter_text(pdf_path: Path) -> str:
    script = (
        "import fitz, sys; "
        "doc = fitz.open(sys.argv[1]); "
        "print('\\n'.join(page.get_text() for page in doc))"
    )
    result = subprocess.run(
        [sys.executable, "-X", "utf8", "-c", script, str(pdf_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="ignore",
        timeout=120,
        check=False,
    )
    if result.returncode == 0 and result.stdout.strip():
        return clean_extracted_text(result.stdout)
    return clean_extracted_text(extract_pdf_text(pdf_path))


def extract_research_sections(paths: FilingPaths) -> dict[str, str]:
    if not paths.chapters_dir.exists():
        return {}
    sections: dict[str, str] = {}
    for pdf_path in sorted(paths.chapters_dir.glob("*.pdf")):
        title = pdf_path.stem.replace("-", "/")
        sections[title] = extract_chapter_text(pdf_path)
    return sections


def extract_filing_text(paths: FilingPaths) -> str:
    parts: list[str] = []
    if paths.detail_path and paths.detail_path.exists():
        parts.append(clean_extracted_text(html_to_text(paths.detail_path.read_text(encoding="utf-8"))))
    elif paths.pdf_path and paths.pdf_path.exists():
        parts.append(clean_extracted_text(extract_pdf_text(paths.pdf_path)))
    text = "\n\n".join(part for part in parts if part).strip()
    paths.text_path.parent.mkdir(parents=True, exist_ok=True)
    paths.text_path.write_text(text, encoding="utf-8")
    return text
