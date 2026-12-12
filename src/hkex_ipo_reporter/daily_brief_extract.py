from __future__ import annotations

import re

from .daily_brief_financials import extract_financial_panels, extract_financial_summary
from .daily_brief_models import CompanyDailyBrief, SnapshotItem
from .models import FilingRecord


_SENTENCE_SPLIT_RE = re.compile(r"(?<=[。！？；])")
_WHITESPACE_RE = re.compile(r"\s+")
_COMPANY_DAILY_BRIEF_REQUIRED_FIELDS = (
    "收入",
    "毛利",
    "毛利率",
    "净利润/净亏损",
    "总资产",
    "总负债",
    "净资产",
    "现金及现金等价物",
    "经营现金流",
    "投资现金流",
    "融资现金流",
)

_FINANCIAL_FIELD_ALIASES = {
    "收入": ("收入",),
    "毛利": ("毛利",),
    "毛利率": ("毛利率",),
    "净利润/净亏损": ("净利润/净亏损", "淨利潤/淨虧損"),
    "总资产": ("总资产", "總資產"),
    "总负债": ("总负债", "總負債"),
    "净资产": ("净资产", "淨資產"),
    "现金及现金等价物": ("现金及现金等价物", "現金及現金等價物"),
    "经营现金流": ("经营现金流", "經營現金流"),
    "投资现金流": ("投资现金流", "投資現金流"),
    "融资现金流": ("融资现金流", "融資現金流"),
}


def _clean_text(text: str) -> str:
    return _WHITESPACE_RE.sub(" ", text).strip()


def _split_sentences(text: str) -> list[str]:
    cleaned = _clean_text(text)
    if not cleaned:
        return []
    return [part.strip() for part in _SENTENCE_SPLIT_RE.split(cleaned) if part.strip()]


def _first_text(chapter_texts: dict[str, str], *keys: str) -> str:
    for key in keys:
        text = chapter_texts.get(key, "")
        if text.strip():
            return text
    return ""


def _first_matching_sentence(text: str, keywords: tuple[str, ...]) -> str:
    for sentence in _split_sentences(text):
        if any(keyword in sentence for keyword in keywords):
            return sentence.strip("。； ")
    return ""


def build_industry_summary(chapter_texts: dict[str, str]) -> str:
    text = _first_text(chapter_texts, "行业概览", "行業概覽", "概要")
    sentence = _first_matching_sentence(text, ("行业", "行業", "市場", "市场", "赛道", "酒店", "潮玩", "消费", "医药", "半导体"))
    if sentence:
        return sentence
    return "未能生成行业概述。"


def build_business_summary(chapter_texts: dict[str, str]) -> str:
    text = _first_text(chapter_texts, "概要", "业务", "業務")
    sentence = _first_matching_sentence(text, ("主要从事", "主要從事", "主要提供", "主营", "收入来自", "商业模式", "特许经营", "加盟", "直营"))
    if sentence:
        return sentence
    fallback = _first_matching_sentence(text, ("是一家",))
    if fallback:
        return fallback
    return "未能生成业务概述。"


def build_company_overview(chapter_texts: dict[str, str], external_context: str = "") -> str:
    parts: list[str] = []
    industry_summary = build_industry_summary(chapter_texts)
    business_summary = build_business_summary(chapter_texts)

    if industry_summary != "未能生成行业概述。":
        parts.append(industry_summary.rstrip("。"))
    if business_summary != "未能生成业务概述。":
        parts.append(business_summary.rstrip("。"))
    if external_context.strip():
        parts.append(_clean_text(external_context).rstrip("。"))

    if not parts:
        return "未能生成公司综述。"

    summary = "；".join(parts)
    if not summary.endswith("。"):
        summary += "。"
    return summary


def _append_snapshot(snapshot: list[SnapshotItem], label: str, value: str) -> None:
    cleaned = _clean_text(value)
    if cleaned and not cleaned.startswith("未能生成"):
        snapshot.append(SnapshotItem(label=label, value=cleaned.rstrip("。")))


def _financial_value(financials: dict[str, str], field: str) -> str:
    for alias in _FINANCIAL_FIELD_ALIASES.get(field, (field,)):
        value = financials.get(alias, "")
        if value.strip():
            return value
    return ""


def _build_latest_year_financial_snapshot(financials: dict[str, str]) -> list[SnapshotItem]:
    snapshot: list[SnapshotItem] = []

    latest_profit_parts = []
    if _financial_value(financials, "收入"):
        latest_profit_parts.append(f"收入约 {_financial_value(financials, '收入')}")
    if _financial_value(financials, "毛利"):
        latest_profit_parts.append(f"毛利约 {_financial_value(financials, '毛利')}")
    if _financial_value(financials, "毛利率"):
        latest_profit_parts.append(f"毛利率约 {_financial_value(financials, '毛利率')}")
    if _financial_value(financials, "净利润/净亏损"):
        latest_profit_parts.append(f"净利润/净亏损约 {_financial_value(financials, '净利润/净亏损')}")
    if latest_profit_parts:
        snapshot.append(SnapshotItem(label="最新年度财务", value="，".join(latest_profit_parts)))

    balance_parts = []
    if _financial_value(financials, "总资产"):
        balance_parts.append(f"总资产约 {_financial_value(financials, '总资产')}")
    if _financial_value(financials, "总负债"):
        balance_parts.append(f"总负债约 {_financial_value(financials, '总负债')}")
    if _financial_value(financials, "净资产"):
        balance_parts.append(f"净资产约 {_financial_value(financials, '净资产')}")
    if _financial_value(financials, "现金及现金等价物"):
        balance_parts.append(f"现金约 {_financial_value(financials, '现金及现金等价物')}")
    if balance_parts:
        snapshot.append(SnapshotItem(label="资产负债表简况", value="，".join(balance_parts)))

    cashflow_parts = []
    if _financial_value(financials, "经营现金流"):
        cashflow_parts.append(f"经营现金流约 {_financial_value(financials, '经营现金流')}")
    if _financial_value(financials, "投资现金流"):
        cashflow_parts.append(f"投资现金流约 {_financial_value(financials, '投资现金流')}")
    if _financial_value(financials, "融资现金流"):
        cashflow_parts.append(f"融资现金流约 {_financial_value(financials, '融资现金流')}")
    if cashflow_parts:
        snapshot.append(SnapshotItem(label="现金流情况", value="，".join(cashflow_parts)))

    return snapshot


def _build_company_snapshot(
    industry_summary: str,
    business_summary: str,
    financials: dict[str, str],
) -> list[SnapshotItem]:
    snapshot: list[SnapshotItem] = []
    _append_snapshot(snapshot, "公司定位", business_summary)
    _append_snapshot(snapshot, "行业位置", industry_summary)
    snapshot.extend(_build_latest_year_financial_snapshot(financials))
    return snapshot


def build_company_daily_brief(record: FilingRecord, chapter_texts: dict[str, str]) -> CompanyDailyBrief:
    financial_text = _first_text(chapter_texts, "财务资料", "財務資料")
    financials = extract_financial_summary(financial_text)
    industry_summary = build_industry_summary(chapter_texts)
    business_summary = build_business_summary(chapter_texts)
    missing_fields = [
        f"未提取到{field}"
        for field in _COMPANY_DAILY_BRIEF_REQUIRED_FIELDS
        if not _financial_value(financials, field).strip()
    ]
    return CompanyDailyBrief(
        company_name=record.company_name or "",
        filing_date=record.filing_date,
        overview_summary=build_company_overview(chapter_texts),
        company_snapshot=_build_company_snapshot(industry_summary, business_summary, financials),
        industry_summary=industry_summary,
        business_summary=business_summary,
        financials=financials,
        financial_panels=extract_financial_panels(financial_text),
        missing_fields=missing_fields,
    )
