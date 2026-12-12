from hkex_ipo_reporter.daily_brief_models import (
    CompanyDailyBrief,
    FinancialMetricRow,
    FinancialPanel,
    SnapshotItem,
)
from hkex_ipo_reporter.daily_brief_render import render_daily_brief


def test_company_daily_brief_uses_expected_defaults() -> None:
    brief = CompanyDailyBrief(company_name="Example Holdings", filing_date="2026-03-28")

    assert brief.company_name == "Example Holdings"
    assert brief.filing_date == "2026-03-28"
    assert brief.overview_summary == ""
    assert brief.company_snapshot == []
    assert brief.financials == {}
    assert brief.financial_panels == []
    assert brief.missing_fields == []


def test_render_daily_brief_outputs_snapshot_and_three_year_panels() -> None:
    companies = [
        CompanyDailyBrief(
            company_name="Example Holdings",
            filing_date="2026-03-29",
            overview_summary="公司属于潮玩零售行业，主营IP产品开发与全渠道销售。",
            company_snapshot=[
                SnapshotItem(label="公司定位", value="示例集团旗下潮玩集合品牌"),
                SnapshotItem(label="商业模式", value="围绕自有IP、授权IP与他牌IP开发与销售产品"),
                SnapshotItem(label="行业位置", value="中国规模最大的潮玩集合品牌之一"),
            ],
            financial_panels=[
                FinancialPanel(
                    title="利润表摘要",
                    rows=[
                        FinancialMetricRow(
                            label="收入",
                            values={"2023": "100", "2024": "120", "2025": "150"},
                            yoy={"2024": "20.0%", "2025": "25.0%"},
                        ),
                        FinancialMetricRow(
                            label="毛利率",
                            values={"2023": "30.0%", "2024": "32.0%", "2025": "35.0%"},
                            yoy={"2024": "6.7%", "2025": "9.4%"},
                        ),
                    ],
                )
            ],
            missing_fields=["未提取到总负债"],
        )
    ]

    markdown = render_daily_brief("2026-03-29", companies)

    assert markdown.startswith("# HKEX 新递表公司日报\n\n- 运行日期：2026-03-29\n- 公司数量：1\n")
    assert "## Example Holdings" in markdown
    assert "### 公司综述" in markdown
    assert "公司属于潮玩零售行业，主营IP产品开发与全渠道销售。" in markdown
    assert "### 公司简述" in markdown
    assert "- 公司定位：示例集团旗下潮玩集合品牌" in markdown
    assert "- 商业模式：围绕自有IP、授权IP与他牌IP开发与销售产品" in markdown
    assert "- 行业位置：中国规模最大的潮玩集合品牌之一" in markdown
    assert "### 利润表摘要" in markdown
    assert "| 指标 | 2023 | 2024 | 2025 | 2024同比 | 2025同比 |" in markdown
    assert "| 收入 | 100 | 120 | 150 | 20.0% | 25.0% |" in markdown
    assert "| 毛利率 | 30.0% | 32.0% | 35.0% | 6.7% | 9.4% |" in markdown
    assert "### 数据说明" in markdown
    assert "- 未提取到总负债" in markdown


def test_render_daily_brief_escapes_pipes_and_normalizes_newlines() -> None:
    companies = [
        CompanyDailyBrief(
            company_name="Alpha | Beta",
            filing_date="2026-03-29",
            overview_summary="Line one\nLine two",
            company_snapshot=[SnapshotItem(label="公司定位", value="A | B")],
            financial_panels=[
                FinancialPanel(
                    title="利润表摘要",
                    rows=[
                        FinancialMetricRow(
                            label="收入",
                            values={"2023": "1|2", "2024": "", "2025": ""},
                            yoy={"2024": "", "2025": ""},
                        )
                    ],
                )
            ],
            missing_fields=["未提取到收入"],
        )
    ]

    markdown = render_daily_brief("2026-03-29", companies)

    assert "## Alpha \\| Beta" in markdown
    assert "Line one Line two" in markdown
    assert "- 公司定位：A \\| B" in markdown
    assert "| 收入 | 1\\|2 |  |  |  |  |" in markdown
    assert "Line one\nLine two" not in markdown
