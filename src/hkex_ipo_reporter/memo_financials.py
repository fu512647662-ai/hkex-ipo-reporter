from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation

from .memo_models import FinancialPanel

_YEAR_RE = re.compile(r"(20\d{2})年")
_NUM_TOKEN_RE = re.compile(r"\(?-?\d[\d,]*(?:\.\d+)?\)?")
_SEGMENT_SPLIT_RE = re.compile(r"[；;。]\s*")


def _normalize_number(token: str) -> str:
    cleaned = token.strip()
    if not cleaned:
        return ""

    negative = cleaned.startswith("(") and cleaned.endswith(")")
    if negative:
        cleaned = cleaned[1:-1].strip()

    if cleaned.startswith("+"):
        cleaned = cleaned[1:]

    try:
        value = Decimal(cleaned.replace(",", ""))
    except InvalidOperation:
        return ""

    if negative:
        value = -value.copy_abs()

    if value == value.to_integral():
        return str(value.quantize(Decimal(1)))
    normalized = format(value.normalize(), "f")
    return normalized.rstrip("0").rstrip(".")


def _extract_first_number(text: str, label: str) -> str:
    pattern = re.compile(re.escape(label) + r"\s*(" + _NUM_TOKEN_RE.pattern + r")")
    match = pattern.search(text)
    return _normalize_number(match.group(1)) if match else ""


def _extract_year_values(text: str, label: str) -> dict[str, str]:
    pattern = re.compile(
        rf"(?:(20\d{{2}})年)?\s*{re.escape(label)}\s*({_NUM_TOKEN_RE.pattern})"
    )
    values: dict[str, str] = {}
    for year, raw_value in pattern.findall(text):
        if not year:
            continue
        values[year] = _normalize_number(raw_value)
    return values


def _infer_years(text: str) -> list[str]:
    years = sorted(set(_YEAR_RE.findall(text)))
    return years or ["2023", "2024", "2025"]


def _format_rate(numerator: str, denominator: str) -> str:
    if not numerator or not denominator:
        return ""
    try:
        value = Decimal(numerator) / Decimal(denominator) * Decimal(100)
    except (InvalidOperation, ZeroDivisionError):
        return ""
    normalized = format(value.quantize(Decimal("0.1")), "f")
    return f"{normalized}%"


def _metric_for_year(year_values: dict[str, str], years: list[str]) -> list[str]:
    return [year_values.get(year, "") for year in years]


def _build_overview_panel(financial_text: str) -> FinancialPanel:
    years = _infer_years(financial_text)
    revenue_by_year = _extract_year_values(financial_text, "收入")
    gross_profit_by_year = _extract_year_values(financial_text, "毛利")
    net_loss_by_year = _extract_year_values(financial_text, "淨虧損")
    net_profit_by_year = _extract_year_values(financial_text, "淨利")
    net_profit_by_year.update(_extract_year_values(financial_text, "淨利潤"))

    gross_margin_by_year: dict[str, str] = {}
    for year in years:
        revenue = revenue_by_year.get(year, "")
        gross_profit = gross_profit_by_year.get(year, "")
        gross_margin_by_year[year] = _format_rate(gross_profit, revenue)

    net_profit_loss_by_year: dict[str, str] = {}
    for year in years:
        net_profit_loss_by_year[year] = net_loss_by_year.get(
            year, net_profit_by_year.get(year, "")
        )

    return FinancialPanel(
        title="利潤表總覽",
        comment="收入、毛利、毛利率與淨利（虧損）的年度摘要。",
        columns=["項目", *years],
        rows=[
            ("收入", _metric_for_year(revenue_by_year, years)),
            ("毛利", _metric_for_year(gross_profit_by_year, years)),
            ("毛利率", _metric_for_year(gross_margin_by_year, years)),
            ("淨利潤/淨虧損" if net_profit_by_year else "淨虧損", _metric_for_year(net_profit_loss_by_year, years)),
        ],
    )


def _segment_label(raw_segment: str, index: int) -> str:
    label = raw_segment.strip().strip("，,；;：:()（）")
    if not label or label in {"收入", "毛利"}:
        return f"業務{index}"
    return label


def _build_segment_panel(segment_text: str) -> FinancialPanel:
    rows: list[tuple[str, list[str]]] = []
    for index, raw_segment in enumerate(_SEGMENT_SPLIT_RE.split(segment_text.strip()), start=1):
        segment = raw_segment.strip().strip("，,；;。")
        if not segment or "收入" not in segment:
            continue

        name, _, remainder = segment.partition("收入")
        revenue_match = _NUM_TOKEN_RE.search(remainder)
        gross_profit = _extract_first_number(segment, "毛利")
        revenue = _normalize_number(revenue_match.group(0)) if revenue_match else ""
        rows.append(
            (
                _segment_label(name, len(rows) + 1),
                [revenue, gross_profit, _format_rate(gross_profit, revenue)],
            )
        )

    return FinancialPanel(
        title="分業務收入與毛利",
        comment="按業務拆分的收入、毛利與毛利率。",
        columns=["業務", "收入", "毛利", "毛利率"],
        rows=rows,
    )


def _pick_field_value(text: str, labels: list[str]) -> str:
    for label in labels:
        value = _extract_first_number(text, label)
        if value:
            return value
    return ""


def _build_expense_panel(financial_text: str, revenue: str) -> FinancialPanel:
    labels = ["研發費用", "管理費用", "銷售費用", "財務費用"]
    rows: list[tuple[str, list[str]]] = []
    for label in labels:
        amount = _extract_first_number(financial_text, label)
        ratio = _format_rate(amount, revenue)
        rows.append((label, [amount, ratio]))

    return FinancialPanel(
        title="費用拆解",
        comment="主要費用項目的金額與佔收入比。",
        columns=["費用項目", "金額", "佔收入比"],
        rows=rows,
    )


def _build_balance_sheet_panel(financial_text: str) -> FinancialPanel:
    fields = [
        ("現金及現金等價物", ["現金及現金等價物", "現金"]),
        ("貿易應收款項", ["貿易應收款項", "應收"]),
        ("存貨", ["存貨"]),
        ("總資產", ["總資產"]),
        ("總負債", ["總負債"]),
        ("淨資產", ["淨資產"]),
    ]
    rows = [
        (label, [_pick_field_value(financial_text, aliases)])
        for label, aliases in fields
    ]
    return FinancialPanel(
        title="資產負債表看板",
        comment="資產、負債與淨資產的關鍵摘要。",
        columns=["項目", "金額"],
        rows=rows,
    )


def _build_cash_flow_panel(financial_text: str) -> FinancialPanel:
    fields = [
        ("經營現金流", ["經營現金流"]),
        ("投資現金流", ["投資現金流"]),
        ("融資現金流", ["融資現金流"]),
        ("期末現金", ["期末現金"]),
    ]
    rows = [
        (label, [_pick_field_value(financial_text, aliases)])
        for label, aliases in fields
    ]
    return FinancialPanel(
        title="現金流看板",
        comment="經營、投資、融資與期末現金的摘要。",
        columns=["項目", "金額"],
        rows=rows,
    )


def build_financial_panels(financial_text: str, segment_text: str) -> list[FinancialPanel]:
    revenue = _extract_year_values(financial_text, "收入")
    latest_revenue = ""
    if revenue:
        latest_year = sorted(revenue)[-1]
        latest_revenue = revenue[latest_year]

    return [
        _build_overview_panel(financial_text),
        _build_segment_panel(segment_text),
        _build_expense_panel(financial_text, latest_revenue),
        _build_balance_sheet_panel(financial_text),
        _build_cash_flow_panel(financial_text),
    ]
