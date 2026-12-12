from hkex_ipo_reporter.models import FilingRecord
from hkex_ipo_reporter.report import build_report_markdown


def test_build_report_markdown_focuses_on_two_narrative_summaries_and_financial_tables() -> None:
    record = FilingRecord(
        filing_date="2026-03-27",
        title="申請版本（第一次呈交）",
        company_name="示例控股有限公司",
        detail_url="https://example.com/detail.htm",
        pdf_url="https://example.com/file.pdf",
        market="SEHK",
    )

    markdown = build_report_markdown(
        record,
        extracted_text="補充正文。",
        chapter_texts={
            "概要": "本公司是一家面向企業客戶的工業軟件供應商，主要向製造業及能源企業提供工業操作系統及數據平台。",
            "業務": "我們以軟件授權、實施交付及維護服務變現，並已形成工業操作系統、數據平台及行業方案三條產品線。",
            "行業概覽": "中國工業軟件市場仍在增長，國產替代需求提升，市場競爭亦持續加劇。",
            "財務資料": (
                "2023年收入100 2024年收入150 2025年收入210。"
                "2023年毛利35 2024年毛利56 2025年毛利84。"
                "2025年淨利18。"
                "研發費用30 管理費用20 銷售費用15 財務費用5。"
                "現金及現金等價物90 貿易應收款項45 存貨12 總資產260 總負債120 淨資產140。"
                "經營現金流22 投資現金流-18 融資現金流35 期末現金90。"
            ),
        },
    )

    assert "## 行業概述" in markdown
    assert "公司所處行業為中國工業軟件市場" in markdown
    assert "## 公司定位與地位" in markdown
    assert "公司目前定位為面向企業客戶的工業軟件供應商" in markdown
    assert "## 公司概覽" not in markdown
    assert "## 業務與商業模式" not in markdown
    assert "## 發展沿革與管理層" not in markdown
    assert "## 核心財務整理" in markdown
    assert "### 利潤表總覽" in markdown
    assert "| 項目 | 2023 | 2024 | 2025 |" in markdown
    assert "| 收入 | 100 | 150 | 210 |" in markdown
    assert "| 毛利率 | 35.0% | 37.3% | 40.0% |" in markdown
    assert "### 費用拆解" in markdown
    assert "| 費用項目 | 金額 | 佔收入比 |" in markdown
    assert "| 研發費用 | 30 | 14.3% |" in markdown
    assert "### 資產負債表看板" in markdown
    assert "| 現金及現金等價物 | 90 |" in markdown
    assert "### 現金流看板" in markdown
    assert "| 經營現金流 | 22 |" in markdown


def test_build_report_markdown_generates_non_financial_summaries_instead_of_raw_excerpts() -> None:
    record = FilingRecord(
        filing_date="2026-03-27",
        title="申請版本（第一次呈交）",
        company_name="酒店管理有限公司",
        detail_url="https://example.com/detail.htm",
        pdf_url=None,
        market="SEHK",
    )

    industry_text = "中國酒店市場受益於出行恢復及消費升級，中高端酒店需求持續提升，但競爭仍然激烈。"
    company_text = "本公司是一家中國領先的酒店管理集團，主要通過特許經營及管理模式拓展中高端酒店網絡。"

    markdown = build_report_markdown(
        record,
        extracted_text="補充正文。",
        chapter_texts={
            "概要": company_text,
            "行業概覽": industry_text,
            "財務資料": "",
        },
    )

    assert "中國酒店市場" in markdown
    assert "需求持續提升" in markdown
    assert "公司目前定位為中國領先的酒店管理集團" in markdown
    assert industry_text not in markdown
    assert company_text not in markdown


def test_build_report_markdown_marks_missing_summary_and_financial_sections_explicitly() -> None:
    record = FilingRecord(
        filing_date="2026-03-27",
        title="申請版本（第一次呈交）",
        company_name="資料缺失有限公司",
        detail_url="https://example.com/detail.htm",
        pdf_url=None,
        market=None,
    )

    markdown = build_report_markdown(
        record,
        extracted_text="只有一段簡短正文。",
        chapter_texts={},
    )

    assert "未能生成行業概述。" in markdown
    assert "未能生成公司定位與地位概述。" in markdown
    assert "### 利潤表總覽" in markdown
    assert "| 收入 |  |  |  |" in markdown
    assert "### 分業務收入與毛利" in markdown
    assert "| 業務 | 收入 | 毛利 | 毛利率 |" in markdown


def test_report_does_not_invent_trends_or_label_a_profit_as_a_loss() -> None:
    record = FilingRecord("2026-01-02", "AP", "Example", "https://example.org", None, "SEHK")
    markdown = build_report_markdown(record, "", {
        "行業概覽": "紙品市場的客戶主要是學校和文具店。",
        "財務資料": "2025年淨利潤12。",
    })
    assert "國產替代" not in markdown
    assert "需求持續提升" not in markdown
    assert "| 淨利潤/淨虧損 | 12 |" in markdown
