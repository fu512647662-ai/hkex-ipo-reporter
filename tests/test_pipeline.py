from pathlib import Path

from hkex_ipo_reporter.daily_brief_extract import build_company_daily_brief
from hkex_ipo_reporter.daily_brief_models import FinancialMetricRow, FinancialPanel
from hkex_ipo_reporter.models import FilingRecord
from hkex_ipo_reporter.pipeline import process_filings


def test_process_filings_writes_markdown_html_and_daily_brief_outputs(monkeypatch, tmp_path: Path) -> None:
    record = FilingRecord(
        filing_date="2026-03-28",
        title="Application Proof (1st Submission)",
        company_name="Example Holdings Limited",
        detail_url="https://example.com/detail.htm",
        pdf_url="https://example.com/file.pdf",
        market="SEHK",
    )

    chapter_texts = {
        "概要": "公司主要从事潮玩产品开发、供应链管理及全渠道销售。",
        "行业概览": "中国潮玩市场持续增长，头部品牌加快渠道扩张。",
        "财务资料": (
            "2023年收入100 2024年收入150 2025年收入210。"
            "2023年毛利25 2024年毛利36 2025年毛利54。"
            "2023年毛利率25.0% 2024年毛利率24.0% 2025年毛利率25.7%。"
            "2025年净利润18。"
            "总资产60 总负债20 净资产40。"
            "现金及现金等价物90 经营现金流12 投资现金流(18) 融资现金流5。"
        ),
        "风险因素": "The company faces competition.",
    }

    class FakePaths:
        def __init__(self, root: Path) -> None:
            self.company_dir = root / "source" / "example-holdings-limited"
            self.pdf_path = self.company_dir / "filing.pdf"
            self.detail_path = self.company_dir / "detail.html"
            self.chapters_dir = self.company_dir / "chapters"
            self.text_path = self.company_dir / "extracted.txt"
            self.report_path = root / "reports" / "2026-03-28-example-holdings-limited.md"

    monkeypatch.setattr(
        "hkex_ipo_reporter.pipeline.download_filing_assets",
        lambda run_dir, filing: FakePaths(run_dir),
    )
    monkeypatch.setattr(
        "hkex_ipo_reporter.pipeline.extract_filing_text",
        lambda paths: "Company overview\nRevenue increased.",
    )
    monkeypatch.setattr(
        "hkex_ipo_reporter.pipeline.extract_research_sections",
        lambda paths: chapter_texts,
    )
    monkeypatch.setattr(
        "hkex_ipo_reporter.daily_brief_extract.extract_financial_summary",
        lambda text: {
            "收入": "210",
            "毛利": "54",
            "毛利率": "25.7%",
            "淨利潤/淨虧損": "18",
            "總資產": "60",
            "總負債": "20",
            "淨資產": "40",
            "現金及現金等價物": "90",
            "經營現金流": "12",
            "投資現金流": "-18",
            "融資現金流": "5",
        },
    )
    monkeypatch.setattr(
        "hkex_ipo_reporter.daily_brief_extract.extract_financial_panels",
        lambda text: [
                FinancialPanel(
                    title="利润表摘要",
                    rows=[
                        FinancialMetricRow(
                            label="收入",
                            values={"2023": "100", "2024": "150", "2025": "210"},
                            yoy={"2024": "50.0%", "2025": "40.0%"},
                        ),
                        FinancialMetricRow(
                            label="毛利",
                            values={"2023": "25", "2024": "36", "2025": "54"},
                            yoy={"2024": "44.0%", "2025": "50.0%"},
                        ),
                    ],
                )
            ],
        )

    reports = process_filings(tmp_path, [record])
    expected_brief = build_company_daily_brief(record, chapter_texts)

    assert len(reports) == 1
    assert reports[0].exists()

    markdown = reports[0].read_text(encoding="utf-8")
    assert "Example Holdings Limited" in markdown
    assert "https://example.com/detail.htm" in markdown

    html_path = tmp_path / "reports" / "2026-03-28-example-holdings-limited.html"
    assert html_path.exists()

    html = html_path.read_text(encoding="utf-8")
    assert "Example Holdings Limited" in html
    assert "Company overview" in html

    daily_brief_path = tmp_path / "daily-brief.md"
    assert daily_brief_path.exists()

    daily_brief = daily_brief_path.read_text(encoding="utf-8")
    assert "# HKEX" in daily_brief
    assert "## Example Holdings Limited" in daily_brief
    assert expected_brief.overview_summary in daily_brief
    assert "### 公司综述" in daily_brief
    assert "### 公司简述" in daily_brief
    assert "### 利润表摘要" in daily_brief
    assert "| 指标 | 2023 | 2024 | 2025 | 2024同比 | 2025同比 |" in daily_brief
    assert "| 收入 |" in daily_brief
    assert "| 毛利 |" in daily_brief
    assert "- 核心字段已提取。" in daily_brief


def test_readme_mentions_daily_brief_as_primary_output() -> None:
    readme_path = Path(__file__).resolve().parents[1] / "README.md"
    readme = readme_path.read_text(encoding="utf-8")

    assert "daily-brief.md" in readme
    assert "主要输出" in readme


def test_process_filings_continues_when_one_company_download_fails(monkeypatch, tmp_path: Path) -> None:
    bad = FilingRecord(
        filing_date="2026-03-28",
        title="Application Proof (1st Submission)",
        company_name="Bad Company",
        detail_url="https://example.com/bad-detail.htm",
        pdf_url="https://example.com/bad.pdf",
        market="SEHK",
    )
    good = FilingRecord(
        filing_date="2026-03-28",
        title="Application Proof (1st Submission)",
        company_name="Good Company",
        detail_url="https://example.com/good-detail.htm",
        pdf_url="https://example.com/good.pdf",
        market="SEHK",
    )

    class FakePaths:
        def __init__(self, root: Path, slug: str) -> None:
            self.company_dir = root / "source" / slug
            self.pdf_path = self.company_dir / "filing.pdf"
            self.detail_path = self.company_dir / "detail.html"
            self.chapters_dir = self.company_dir / "chapters"
            self.text_path = self.company_dir / "extracted.txt"
            self.report_path = root / "reports" / f"2026-03-28-{slug}.md"

    def fake_download(run_dir: Path, filing: FilingRecord):
        if filing.company_name == "Bad Company":
            raise RuntimeError("download failed")
        return FakePaths(run_dir, "good-company")

    monkeypatch.setattr("hkex_ipo_reporter.pipeline.download_filing_assets", fake_download)
    monkeypatch.setattr(
        "hkex_ipo_reporter.pipeline.extract_filing_text",
        lambda paths: "Company overview",
    )
    monkeypatch.setattr(
        "hkex_ipo_reporter.pipeline.extract_research_sections",
        lambda paths: {
            "概要": "公司主要从事潮玩产品开发。",
            "行业概览": "中国潮玩市场持续增长。",
            "财务资料": "财务资料",
        },
    )
    monkeypatch.setattr(
        "hkex_ipo_reporter.daily_brief_extract.extract_financial_summary",
        lambda text: {},
    )
    monkeypatch.setattr(
        "hkex_ipo_reporter.daily_brief_extract.extract_financial_panels",
        lambda text: [],
    )

    reports = process_filings(tmp_path, [bad, good])

    assert len(reports) == 1
    assert reports[0].exists()
    daily_brief = (tmp_path / "daily-brief.md").read_text(encoding="utf-8")
    assert "## Good Company" in daily_brief
    assert "## Bad Company" not in daily_brief
