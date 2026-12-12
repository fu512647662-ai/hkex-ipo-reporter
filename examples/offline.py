"""Generate a self-contained sample from invented chapter excerpts, without network access."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from hkex_ipo_reporter.daily_brief_extract import build_company_daily_brief
from hkex_ipo_reporter.daily_brief_render import render_daily_brief
from hkex_ipo_reporter.models import FilingRecord
from hkex_ipo_reporter.output import write_run_outputs
from hkex_ipo_reporter.pipeline import _build_html_memo
from hkex_ipo_reporter.report import build_report_markdown


def main() -> None:
    filing = FilingRecord(
        filing_date="2026-01-02",
        title="申請版本（第一次呈交）",
        company_name="示例紙品（虛構）",
        detail_url="https://example.org/demo",
        pdf_url=None,
        market="SEHK",
    )
    chapters = {
        "概要": "本公司是一家紙品製造商。公司主要從事再生紙筆記本的設計及生產。",
        "行業概覽": "示例市場的客戶主要是學校和文具店。",
        "業務": "我們主要從事再生紙筆記本的設計及生產。",
        "財務資料": (
            "2023年收入100 2024年收入120 2025年收入150。\n"
            "2023年毛利30 2024年毛利36 2025年毛利45。\n"
            "2025年淨利潤12。\n"
            "總資產200 總負債80 淨資產120。\n"
            "現金及現金等價物30 經營現金流20 投資現金流(10)。"
        ),
        "風險因素": "紙張價格波動可能影響生產成本。",
    }
    day = filing.filing_date
    output = write_run_outputs(Path("example-output"), [filing], day)
    brief = build_company_daily_brief(filing, chapters)
    (output / "daily-brief.md").write_text(render_daily_brief(day, [brief]), encoding="utf-8")
    reports = output / "reports"
    reports.mkdir(exist_ok=True)
    (reports / "demo.md").write_text(build_report_markdown(filing, "", chapters), encoding="utf-8")
    (reports / "demo.html").write_text(_build_html_memo(filing, "", chapters), encoding="utf-8")
    print(output / "daily-brief.md")


if __name__ == "__main__":
    main()
