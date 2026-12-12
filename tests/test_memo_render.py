from hkex_ipo_reporter.memo_models import (
    CounterpartyEntry,
    FinancialPanel,
    MemoCompanyBlock,
    MemoDocumentMeta,
    MemoSummary,
)
from hkex_ipo_reporter.memo_render import render_html_memo


def test_render_html_memo_renders_dashboard_style_memo_structure() -> None:
    html = render_html_memo(
        meta=MemoDocumentMeta(
            company_name="Example Holdings",
            filing_date="2026-03-28",
            market="SEHK",
            title="申請版本（第一次呈交）",
            sponsor_names=["Example Securities"],
            detail_url="https://example.com/detail.htm",
            pdf_url="https://example.com/file.pdf",
        ),
        summary=MemoSummary(
            overall_judgment="收入修复可见，但盈利质量和客户集中度仍是估值约束。",
            left_notes=["业务模型已形成闭环。", "行业需求仍有增长弹性。"],
            right_notes=["现金流仍需验证。", "后续关注招股后的执行节奏。"],
        ),
        company=MemoCompanyBlock(
            industry_summary="行业需求增长，但竞争也在加剧。",
            company_summary="公司聚焦AI基础设施与行业方案。",
            sponsor_comment="保荐商具备科技项目经验。",
            shareholders=[CounterpartyEntry("Founder", "35.0%", "创始人控制力强。")],
            customers=[CounterpartyEntry("Customer A", "28.0%", "客户集中度较高。")],
            suppliers=[CounterpartyEntry("Supplier A", "12.0%", "供应商分散。")],
        ),
        panels=[
            FinancialPanel("利润表现", "收入恢复，但利润仍待改善。", ["2024", "2025"], [("收入", ["140", "180"])]),
            FinancialPanel("资产负债", "现金和负债结构需要继续跟踪。", ["2024", "2025"], [("现金", ["60", "100"])]),
        ],
        risks=["客户集中度较高。"],
        follow_ups=["关注上市后现金消耗。"],
        news_items=["行业近期出现新的政策支持。"],
        generated_at="2026-03-28T10:30:00+08:00",
        chapter_coverage=["核心摘要", "公司与行业", "财务资料"],
        soft_warning_note="仅用于示例展示，未核对全文。",
    )

    assert '<main class="memo-shell">' in html
    assert '<section class="card hero-card">' in html
    assert '<section class="card">' in html
    assert '<section class="card card--compact">' in html
    assert '<section class="card financial-panel">' in html
    assert '<section class="card card--compact counterparty-card">' in html
    assert "核心判断" in html
    assert "左侧支撑" in html
    assert "右侧支撑" in html
    assert "公司与行业" in html
    assert "风险与跟进" in html
    assert "主要股东" in html
    assert "最新消息" in html
    assert "2026-03-28T10:30:00+08:00" in html
    assert "Coverage" in html
    assert "PDF" in html


def test_render_html_memo_renders_empty_notes_and_escapes_text() -> None:
    html = render_html_memo(
        meta=MemoDocumentMeta(
            company_name="Example & <Holdings>",
            filing_date="2026-03-28",
            market="SEHK",
            title="申請版本（第一次呈交）",
            sponsor_names=["Example Securities"],
            detail_url="https://example.com/detail.htm",
            pdf_url=None,
        ),
        summary=MemoSummary(
            overall_judgment="收入修复可见，但盈利质量仍需验证。",
            left_notes=[],
            right_notes=[],
        ),
        company=MemoCompanyBlock(
            industry_summary="行业需求增长。",
            company_summary='公司聚焦AI基础设施与<b>安全</b>方案。',
            sponsor_comment="保荐商具备科技项目经验。",
        ),
        panels=[FinancialPanel("利润表现", "收入恢复。", ["2024", "2025"], [("收入", ["140", "180"])])],
        risks=[],
        follow_ups=[],
        news_items=[],
    )

    assert '<li class="empty">-</li>' in html
    assert "Example &amp; &lt;Holdings&gt;" in html
    assert "公司聚焦AI基础设施与&lt;b&gt;安全&lt;/b&gt;方案。" in html
    assert "<b>安全</b>" not in html
