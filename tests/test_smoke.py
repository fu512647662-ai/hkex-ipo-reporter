from hkex_ipo_reporter.cli import build_parser
from pathlib import Path


def test_build_parser_exposes_days_option() -> None:
    parser = build_parser()
    args = parser.parse_args([])
    assert args.days == 3


def test_readme_mentions_html_memo_output() -> None:
    readme = Path(__file__).resolve().parents[1] / "README.md"
    text = readme.read_text(encoding="utf-8").lower()
    assert ".html" in text
    assert "memo" in text
