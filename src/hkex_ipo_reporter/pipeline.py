from collections.abc import Iterable
from pathlib import Path
import re
import logging

from .daily_brief_extract import build_company_daily_brief
from .daily_brief_render import render_daily_brief
from .documents import download_filing_assets
from .extract import extract_filing_text, extract_research_sections
from .memo_extract import build_summary_block
from .memo_financials import build_financial_panels
from .memo_models import CounterpartyEntry, MemoCompanyBlock, MemoDocumentMeta
from .memo_news import normalize_news_items
from .memo_render import render_html_memo
from .models import FilingRecord
from .report import build_report_markdown

_OVERVIEW_CHAPTER = "概要"
_BUSINESS_CHAPTER = "業務"
_FINANCIAL_CHAPTER = "財務資料"
_RISK_CHAPTER = "風險因素"
_SHAREHOLDER_CHAPTER = "主要股東"
_INDUSTRY_CHAPTER = "行業概覽"
_MEMO_CHAPTERS = (
    _OVERVIEW_CHAPTER,
    _BUSINESS_CHAPTER,
    _FINANCIAL_CHAPTER,
    _RISK_CHAPTER,
    _SHAREHOLDER_CHAPTER,
    _INDUSTRY_CHAPTER,
)
_PAGE_MARKER_RE = re.compile(r"^[–-]?\s*\d+\s*[–-]?$")
_BOILERPLATE_MARKERS = (
    "本文件為草擬本",
    "本文件並不完整",
    "本概覽僅為摘要",
)
_CJK_RE = re.compile(r"[\u4e00-\u9fff]")


def _chapter_text(chapter_texts: dict[str, str], label: str, fallback: str) -> str:
    text = chapter_texts.get(label, "")
    return text if text.strip() else fallback


def _first_clause(text: str, fallback: str) -> str:
    for chunk in text.replace("\r", "\n").split("\n"):
        cleaned = chunk.strip()
        if not cleaned:
            continue
        cleaned = re.sub(r"^[–-]?\s*\d+\s*[–-]?\s*", "", cleaned)
        if not cleaned or _PAGE_MARKER_RE.fullmatch(cleaned):
            continue
        if any(marker in cleaned for marker in _BOILERPLATE_MARKERS):
            continue
        if len(cleaned) < 8:
            continue
        cjk_count = len(_CJK_RE.findall(cleaned))
        if cjk_count and cjk_count < 6:
            continue
        if sum(1 for char in cleaned if char.isascii() and char.isalpha()) > 30:
            continue
        return cleaned
    return fallback


def _fallback_note(label: str) -> str:
    return f"暫未提取到{label}。"


def _external_news_items() -> list[dict[str, str]]:
    return []


def _build_html_memo(record: FilingRecord, extracted_text: str, chapter_texts: dict[str, str]) -> str:
    overview = _chapter_text(chapter_texts, _OVERVIEW_CHAPTER, extracted_text)
    business = _chapter_text(chapter_texts, _BUSINESS_CHAPTER, extracted_text)
    financial = _chapter_text(chapter_texts, _FINANCIAL_CHAPTER, extracted_text)
    risk = _chapter_text(chapter_texts, _RISK_CHAPTER, extracted_text)
    shareholders = _chapter_text(chapter_texts, _SHAREHOLDER_CHAPTER, extracted_text)
    industry = _chapter_text(chapter_texts, _INDUSTRY_CHAPTER, business or overview or extracted_text)

    summary = build_summary_block(overview, business, financial, risk)
    panels = build_financial_panels(financial, business or extracted_text)

    company = MemoCompanyBlock(
        industry_summary=_first_clause(industry, _fallback_note("行業概覽")),
        company_summary=_first_clause(overview or extracted_text, _fallback_note("公司概覽")),
        sponsor_comment=_fallback_note("保薦人信息"),
        shareholders=[
            CounterpartyEntry(
                name=record.company_name or record.title,
                value="詳見招股書",
                comment=_first_clause(shareholders, _fallback_note("主要股東")),
            )
        ],
        customers=[
            CounterpartyEntry(
                name="主要客戶",
                value="待結構化抽取",
                comment=_first_clause(business, _fallback_note("主要客戶")),
            )
        ],
        suppliers=[
            CounterpartyEntry(
                name="主要供應商",
                value="待結構化抽取",
                comment=_first_clause(business, _fallback_note("主要供應商")),
            )
        ],
    )

    risks = [_first_clause(risk, _fallback_note("風險因素"))]
    follow_ups = [_first_clause(financial, _fallback_note("財務資料"))]
    news_items = normalize_news_items(_external_news_items())

    meta = MemoDocumentMeta(
        company_name=record.company_name or record.title,
        filing_date=record.filing_date,
        market=record.market or "未知市場",
        title=record.title,
        sponsor_names=[],
        detail_url=record.detail_url,
        pdf_url=record.pdf_url,
    )

    return render_html_memo(
        meta=meta,
        summary=summary,
        company=company,
        panels=panels,
        risks=risks,
        follow_ups=follow_ups,
        news_items=news_items,
        chapter_coverage=[label for label in _MEMO_CHAPTERS if chapter_texts.get(label, "").strip()],
    )


def process_filings(run_dir: Path, records: Iterable[FilingRecord]) -> list[Path]:
    report_paths: list[Path] = []
    company_briefs = []
    for record in records:
        try:
            paths = download_filing_assets(run_dir, record)
            extracted_text = extract_filing_text(paths)
            chapter_texts = extract_research_sections(paths)
            company_briefs.append(build_company_daily_brief(record, chapter_texts))
            paths.report_path.parent.mkdir(parents=True, exist_ok=True)
            paths.report_path.write_text(build_report_markdown(record, extracted_text, chapter_texts), encoding="utf-8")
            html_report_path = paths.report_path.with_suffix(".html")
            html_report_path.write_text(_build_html_memo(record, extracted_text, chapter_texts), encoding="utf-8")
            report_paths.append(paths.report_path)
        except Exception as exc:
            logging.warning("Skipped %s: %s", record.company_name or record.title, exc)
            continue
    (run_dir / "daily-brief.md").write_text(render_daily_brief(run_dir.name, company_briefs), encoding="utf-8")
    return report_paths
