from unittest.mock import patch

from hkex_ipo_reporter.daily_brief_extract import (
    build_business_summary,
    build_company_daily_brief,
    build_company_overview,
    build_industry_summary,
)
from hkex_ipo_reporter.models import FilingRecord


def test_build_industry_summary_returns_matching_sentence() -> None:
    chapter_texts = {
        "行业概览": "中国潮玩市场持续增长，头部品牌加快渠道扩张。其他描述。",
    }

    summary = build_industry_summary(chapter_texts)

    assert summary == "中国潮玩市场持续增长，头部品牌加快渠道扩张"


def test_build_business_summary_prefers_business_sentence() -> None:
    chapter_texts = {
        "概要": "公司主要从事潮玩产品开发、供应链管理及全渠道销售，并围绕IP进行产品运营。",
    }

    summary = build_business_summary(chapter_texts)

    assert summary == "公司主要从事潮玩产品开发、供应链管理及全渠道销售，并围绕IP进行产品运营"


def test_build_company_overview_combines_internal_and_external_context() -> None:
    chapter_texts = {
        "概要": "公司主要从事潮玩产品开发、供应链管理及全渠道销售。",
        "行业概览": "中国潮玩市场持续增长，头部品牌加快渠道扩张。",
    }

    summary = build_company_overview(chapter_texts, external_context="公司是示例集团旗下品牌。")

    assert summary == (
        "中国潮玩市场持续增长，头部品牌加快渠道扩张；"
        "公司主要从事潮玩产品开发、供应链管理及全渠道销售；"
        "公司是示例集团旗下品牌。"
    )


def test_build_company_daily_brief_assembles_snapshot_and_missing_fields() -> None:
    record = FilingRecord(
        filing_date="2026-03-29",
        title="Example",
        company_name="样例公司",
        detail_url="https://example.com/detail",
        pdf_url=None,
        market=None,
    )
    chapter_texts = {
        "行业概览": "中国潮玩市场持续增长，头部品牌加快渠道扩张。",
        "概要": "公司主要从事潮玩产品开发、供应链管理及全渠道销售。",
        "财务资料": "样例财务章节",
    }

    with patch(
        "hkex_ipo_reporter.daily_brief_extract.extract_financial_summary",
        return_value={
            "收入": "100",
            "毛利": "20",
            "毛利率": "20.0%",
            "淨利潤/淨虧損": "5",
            "總資產": "300",
            "總負債": "120",
            "淨資產": "180",
            "現金及現金等價物": "40",
            "經營現金流": "10",
            "投資現金流": "",
            "融資現金流": "",
        },
    ), patch(
        "hkex_ipo_reporter.daily_brief_extract.extract_financial_panels",
        return_value=[],
    ):
        brief = build_company_daily_brief(record, chapter_texts)

    assert brief.company_name == "样例公司"
    assert brief.filing_date == "2026-03-29"
    assert brief.industry_summary == "中国潮玩市场持续增长，头部品牌加快渠道扩张"
    assert brief.business_summary == "公司主要从事潮玩产品开发、供应链管理及全渠道销售"
    snapshot_pairs = [(item.label, item.value) for item in brief.company_snapshot]
    assert ("公司定位", "公司主要从事潮玩产品开发、供应链管理及全渠道销售") in snapshot_pairs
    assert ("行业位置", "中国潮玩市场持续增长，头部品牌加快渠道扩张") in snapshot_pairs
    assert any(label == "最新年度财务" for label, _ in snapshot_pairs)
    assert any(label == "资产负债表简况" for label, _ in snapshot_pairs)
    assert any(label == "现金流情况" for label, _ in snapshot_pairs)
    assert "未提取到投资现金流" in brief.missing_fields
    assert "未提取到融资现金流" in brief.missing_fields
