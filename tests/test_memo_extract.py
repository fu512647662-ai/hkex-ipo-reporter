from hkex_ipo_reporter.memo_extract import (
    build_counterparty_entries,
    build_summary_block,
)
from hkex_ipo_reporter.memo_news import normalize_news_items


def test_build_summary_block_handles_empty_input() -> None:
    summary = build_summary_block("", "", "", "")

    assert summary.overall_judgment == "整體判斷：未提供可用文本，暫無法下結論。"
    assert summary.left_notes == ["概覽：概覽資訊待補充", "業務：業務模式待補充"]
    assert summary.right_notes == ["財務：財務表述待補充", "風險：風險表述待補充"]


def test_build_summary_block_prefers_judgmental_output() -> None:
    summary = build_summary_block(
        overview_text="我們是一家示例軟件供應商，收入恢復增長，但仍錄得虧損。",
        business_text="公司已形成數據平台、AI平台及數據庫三大產品矩陣。",
        financial_text="2025年收入400百萬元，仍錄得淨虧損200百萬元。",
        risk_text="經營現金流持續為負，客戶集中度較高。",
    )

    assert "虧損" in summary.overall_judgment
    assert "收入恢復增長" in summary.overall_judgment
    assert len(summary.left_notes) >= 2
    assert len(summary.right_notes) >= 2


def test_build_summary_block_stays_conservative_for_mixed_text() -> None:
    summary = build_summary_block(
        overview_text="收入恢復增長，但仍存在虧損壓力。",
        business_text="業務已形成平台化產品矩陣，客戶需求仍需觀察。",
        financial_text="現金流為負，短期表現受壓。",
        risk_text="風險提示較多。",
    )

    assert "審慎" in summary.overall_judgment or "保守" in summary.overall_judgment


def test_build_summary_block_splits_by_punctuation() -> None:
    summary = build_summary_block(
        overview_text="公司已形成產品矩陣；但仍需觀察執行效果。下一句不應進入首條。",
        business_text="業務模式清晰，定位明確。",
        financial_text="財務表述待補充。",
        risk_text="風險表述待補充。",
    )

    assert summary.left_notes[0] == "概覽：公司已形成產品矩陣"
    assert summary.left_notes[0].endswith("產品矩陣")


def test_build_counterparty_entries_keeps_fact_and_comment() -> None:
    entries = build_counterparty_entries(
        names=["Customer A", "Customer B"],
        values=["28.0%", "16.0%"],
        comment="前兩大客戶集中度較高。",
    )

    assert entries[0].name == "Customer A"
    assert entries[0].value == "28.0%"
    assert entries[0].comment == "前兩大客戶集中度較高。"


def test_build_counterparty_entries_fills_missing_values() -> None:
    entries = build_counterparty_entries(
        names=["Customer A", "Customer B", "Customer C"],
        values=["28.0%"],
        comment="前兩大客戶集中度較高。",
    )

    assert [entry.name for entry in entries] == ["Customer A", "Customer B", "Customer C"]
    assert [entry.value for entry in entries] == ["28.0%", "未披露", "未披露"]
    assert all(entry.comment == "前兩大客戶集中度較高。" for entry in entries)


def test_build_counterparty_entries_fills_missing_names() -> None:
    entries = build_counterparty_entries(
        names=["Customer A"],
        values=["28.0%", "16.0%", "8.0%"],
        comment="前兩大客戶集中度較高。",
    )

    assert [entry.name for entry in entries] == ["Customer A", "未披露", "未披露"]
    assert [entry.value for entry in entries] == ["28.0%", "16.0%", "8.0%"]
    assert all(entry.comment == "前兩大客戶集中度較高。" for entry in entries)


def test_normalize_news_items_limits_output_to_brief_memo_snippets() -> None:
    items = normalize_news_items(
        [
            {"title": "Industry demand accelerates", "summary": "Large new order cycle starts."},
            {"title": "New policy support", "summary": "Sector policy becomes more supportive."},
            {"title": "Distribution expands", "summary": "More channels go live."},
            {"title": "Should be dropped", "summary": "This item exceeds the cap."},
        ]
    )

    assert len(items) == 3
    assert items[0].startswith("Industry demand accelerates")


def test_build_summary_block_skips_page_markers_and_boilerplate() -> None:
    summary = build_summary_block(
        overview_text="– 1 –\n概要\n本文件為草擬本，並不完整。\n我們是一家業務遍及全球的酒店集團。",
        business_text="– 93 –\n業務\n本文件為草擬本，並不完整。\n我們主要經營酒店品牌。",
        financial_text="– 211 –\n財務資料\n本文件為草擬本，並不完整。\n收入恢復但盈利仍承壓。",
        risk_text="– 21 –\n風險因素\n本文件為草擬本，並不完整。\n酒店行業競爭激烈。",
    )

    assert summary.left_notes[0] == "概覽：我們是一家業務遍及全球的酒店集團"
    assert summary.left_notes[1] == "業務：我們主要經營酒店品牌"
    assert summary.right_notes[0] == "財務：收入恢復但盈利仍承壓"
    assert summary.right_notes[1] == "風險：酒店行業競爭激烈"
    assert "– 1 –" not in summary.overall_judgment
