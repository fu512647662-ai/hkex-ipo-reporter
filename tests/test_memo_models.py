import pytest

from hkex_ipo_reporter.memo_models import (
    CounterpartyEntry,
    FinancialPanel,
    MemoCompanyBlock,
    MemoDocumentMeta,
    MemoSummary,
)


def test_memo_models_capture_required_one_page_fields() -> None:
    meta = MemoDocumentMeta(
        company_name="Example Holdings",
        filing_date="2026-03-28",
        market="SEHK",
        title="申請版本（第一次呈交）",
        sponsor_names=["Example Securities"],
        detail_url="https://example.com/detail.htm",
        pdf_url="https://example.com/file.pdf",
    )
    summary = MemoSummary(
        overall_judgment="收入恢復明顯，但客戶集中度仍是估值約束。",
        left_notes=["行業高景氣。", "商業化已有驗證。"],
        right_notes=["現金流仍承壓。", "關注客戶續約。"],
    )
    company = MemoCompanyBlock(
        industry_summary="中國AI基建需求持續增長。",
        company_summary="公司提供企業級AI基礎設施軟件。",
        sponsor_comment="保薦商具備科技與港股項目經驗。",
        shareholders=[CounterpartyEntry(name="Founder", value="35.0%", comment="創始人控制力強。")],
        customers=[CounterpartyEntry(name="Customer A", value="28.0%", comment="單一客戶占比較高。")],
        suppliers=[CounterpartyEntry(name="Supplier A", value="12.0%", comment="供應商較分散。")],
    )
    panel = FinancialPanel(
        title="利潤表總覽",
        comment="收入恢復，但利潤仍未轉正。",
        columns=["2023", "2024", "2025"],
        rows=[("收入", ["100", "140", "180"])],
    )

    assert meta.company_name == "Example Holdings"
    assert summary.overall_judgment.startswith("收入恢復")
    assert company.shareholders[0].name == "Founder"
    assert panel.rows[0][0] == "收入"


def test_memo_document_meta_requires_mandatory_fields() -> None:
    with pytest.raises(TypeError):
        MemoDocumentMeta(
            company_name="Example Holdings",
            filing_date="2026-03-28",
            title="申請版本（第一次呈交）",
            sponsor_names=["Example Securities"],
            detail_url="https://example.com/detail.htm",
            pdf_url="https://example.com/file.pdf",
        )

    with pytest.raises(TypeError):
        MemoDocumentMeta(
            company_name="Example Holdings",
            filing_date="2026-03-28",
            market="SEHK",
            title="申請版本（第一次呈交）",
            detail_url="https://example.com/detail.htm",
            pdf_url="https://example.com/file.pdf",
        )

    with pytest.raises(TypeError):
        MemoDocumentMeta(
            company_name="Example Holdings",
            filing_date="2026-03-28",
            market="SEHK",
            title="申請版本（第一次呈交）",
            sponsor_names=["Example Securities"],
            pdf_url="https://example.com/file.pdf",
        )


def test_financial_panel_requires_columns_and_rows() -> None:
    with pytest.raises(TypeError):
        FinancialPanel(
            title="利潤表總覽",
            comment="收入恢復，但利潤仍未轉正。",
        )


def test_list_defaults_remain_intentional() -> None:
    summary_one = MemoSummary(overall_judgment="A")
    summary_two = MemoSummary(overall_judgment="B")
    summary_one.left_notes.append("行業高景氣。")
    summary_one.right_notes.append("現金流仍承壓。")

    company_one = MemoCompanyBlock(
        industry_summary="中國AI基建需求持續增長。",
        company_summary="公司提供企業級AI基礎設施軟件。",
        sponsor_comment="保薦商具備科技與港股項目經驗。",
    )
    company_two = MemoCompanyBlock(
        industry_summary="中國AI基建需求持續增長。",
        company_summary="公司提供企業級AI基礎設施軟件。",
        sponsor_comment="保薦商具備科技與港股項目經驗。",
    )
    company_one.shareholders.append(
        CounterpartyEntry(name="Founder", value="35.0%", comment="創始人控制力強。")
    )

    assert summary_one.left_notes == ["行業高景氣。"]
    assert summary_two.left_notes == []
    assert summary_one.right_notes == ["現金流仍承壓。"]
    assert summary_two.right_notes == []
    assert company_one.shareholders[0].name == "Founder"
    assert company_two.shareholders == []
    assert company_one.customers == []
    assert company_two.suppliers == []
