from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation

from .daily_brief_models import FinancialMetricRow, FinancialPanel


_NUM_TOKEN_RE = re.compile(r"\(?-?\d[\d,]*(?:\.\d+)?\)?")
_YEAR_VALUE_PAIR_RE = re.compile(r"(20\d{2})\s*年?\s*(\(?-?\d[\d,]*(?:\.\d+)?\)?)")
_SENTENCE_BOUNDARY_RE = re.compile(r"[。；;?!\n]")
_YEARS = ("2023", "2024", "2025")

_FIELDS = (
    "收入",
    "毛利",
    "毛利率",
    "淨利潤/淨虧損",
    "總資產",
    "總負債",
    "淨資產",
    "現金及現金等價物",
    "經營現金流",
    "投資現金流",
    "融資現金流",
)


def _label_pattern(label: str) -> re.Pattern[str]:
    return re.compile(rf"{re.escape(label)}(?!率)")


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


def _to_decimal(value: str) -> Decimal | None:
    if not value:
        return None
    try:
        return Decimal(value)
    except InvalidOperation:
        return None


def _looks_like_year(token: str) -> bool:
    normalized = token.strip("()").replace(",", "")
    if not normalized.isdigit():
        return False
    value = int(normalized)
    return 1900 <= value <= 2100


def _label_suffix_segments(text: str, label: str) -> list[str]:
    pattern = re.compile(rf"{_label_pattern(label).pattern}\s*[:：]?\s*")
    segments: list[str] = []
    for match in pattern.finditer(text):
        suffix = text[match.end() :]
        boundary = _SENTENCE_BOUNDARY_RE.search(suffix)
        if boundary:
            suffix = suffix[: boundary.start()]
        segments.append(suffix)
    return segments


def _select_row_values(raw_tokens: list[str]) -> list[str]:
    parsed: list[tuple[Decimal, str]] = []
    for token in raw_tokens:
        if _looks_like_year(token):
            continue
        normalized = _normalize_number(token)
        if not normalized:
            continue
        value = _to_decimal(normalized)
        if value is None:
            continue
        parsed.append((value, normalized))

    if not parsed:
        return []

    if len(parsed) >= 4 and len(parsed) % 2 == 0:
        odd_values = [value.copy_abs() for value, _ in parsed[1::2]]
        if odd_values and all(value <= Decimal("100") for value in odd_values):
            return [normalized for _, normalized in parsed[::2]]

    return [normalized for _, normalized in parsed]


def _row_values(text: str, labels: tuple[str, ...]) -> list[str]:
    for line in text.splitlines():
        cleaned = line.strip()
        if not cleaned:
            continue
        if "..." not in cleaned and "…" not in cleaned:
            continue
        for label in labels:
            match = _label_pattern(label).search(cleaned)
            if not match:
                continue
            suffix = cleaned[match.end() :]
            values = _select_row_values(_NUM_TOKEN_RE.findall(suffix))
            if len(values) >= 3:
                return values[-3:]
            if values:
                return values
    return []


def _year_series_from_pairs(text: str, labels: tuple[str, ...]) -> dict[str, str]:
    result = {year: "" for year in _YEARS}
    matches: dict[str, str] = {}
    for label in labels:
        for suffix in _label_suffix_segments(text, label):
            for year_text, raw_value in _YEAR_VALUE_PAIR_RE.findall(suffix):
                value = _normalize_number(raw_value)
                if year_text in result and value:
                    matches[year_text] = value

        prefix_pattern = re.compile(
            rf"(?:(20\d{{2}})\s*年?\s*){_label_pattern(label).pattern}\s*[:：]?\s*({_NUM_TOKEN_RE.pattern})"
        )
        for year_text, raw_value in prefix_pattern.findall(text):
            value = _normalize_number(raw_value)
            if year_text in result and value:
                matches[year_text] = value

    result.update(matches)
    return result


def _series_from_values(values: list[str], *, prefer_first_three: bool = False) -> dict[str, str]:
    result = {year: "" for year in _YEARS}
    selected = values[:3] if prefer_first_three and len(values) >= 4 else values[-3:]
    for year, value in zip(_YEARS[-len(selected) :], selected):
        result[year] = value
    return result


def _series_for_labels(text: str, labels: tuple[str, ...], *, prefer_first_three: bool = False) -> dict[str, str]:
    row_values = _row_values(text, labels)
    if row_values:
        return _series_from_values(row_values, prefer_first_three=prefer_first_three)
    pair_series = _year_series_from_pairs(text, labels)
    if any(pair_series.values()):
        return pair_series

    for label in labels:
        pattern = re.compile(rf"{_label_pattern(label).pattern}\s*[:：]?\s*({_NUM_TOKEN_RE.pattern})")
        match = pattern.search(text)
        if match:
            suffix = text[match.end() : match.end() + 2]
            if _looks_like_year(match.group(1)) or any(marker in suffix for marker in ("年", "月", "日")):
                continue
            value = _normalize_number(match.group(1))
            if value:
                return {"2023": "", "2024": "", "2025": value}

    return pair_series


def _sum_series(first: dict[str, str], second: dict[str, str]) -> dict[str, str]:
    result = {year: "" for year in _YEARS}
    for year in _YEARS:
        first_value = _to_decimal(first.get(year, ""))
        second_value = _to_decimal(second.get(year, ""))
        if first_value is None or second_value is None:
            continue
        total = first_value + second_value
        if total == total.to_integral():
            result[year] = str(total.quantize(Decimal(1)))
        else:
            result[year] = format(total.normalize(), "f").rstrip("0").rstrip(".")
    return result


def _difference_series(total: dict[str, str], subtotal: dict[str, str]) -> dict[str, str]:
    result = {year: "" for year in _YEARS}
    for year in _YEARS:
        total_value = _to_decimal(total.get(year, ""))
        subtotal_value = _to_decimal(subtotal.get(year, ""))
        if total_value is None or subtotal_value is None:
            continue
        diff = total_value - subtotal_value
        if diff == diff.to_integral():
            result[year] = str(diff.quantize(Decimal(1)))
        else:
            result[year] = format(diff.normalize(), "f").rstrip("0").rstrip(".")
    return result


def _subtract_series(minuend: dict[str, str], subtrahend: dict[str, str]) -> dict[str, str]:
    result = {year: "" for year in _YEARS}
    for year in _YEARS:
        minuend_value = _to_decimal(minuend.get(year, ""))
        subtrahend_value = _to_decimal(subtrahend.get(year, ""))
        if minuend_value is None or subtrahend_value is None:
            continue
        diff = minuend_value - subtrahend_value
        if diff == diff.to_integral():
            result[year] = str(diff.quantize(Decimal(1)))
        else:
            result[year] = format(diff.normalize(), "f").rstrip("0").rstrip(".")
    return result


def _section_block(text: str, heading: str, next_heading: str | None = None) -> str:
    lines = text.splitlines()
    start_index: int | None = None
    for index, line in enumerate(lines):
        stripped = line.strip()
        if stripped == heading:
            start_index = index + 1
            break
    if start_index is None:
        for index, line in enumerate(lines):
            stripped = line.strip()
            if stripped.startswith(heading):
                if heading.startswith("流動") and stripped.startswith("非流動"):
                    continue
                start_index = index + 1
                break
    if start_index is None:
        return ""

    end_index = len(lines)
    if next_heading:
        for index in range(start_index, len(lines)):
            if next_heading in lines[index].strip():
                end_index = index
                break
    return "\n".join(lines[start_index:end_index])


def _section_total_series(block: str, labels: tuple[str, ...] = ("總計",)) -> dict[str, str]:
    for line in block.splitlines():
        cleaned = line.strip()
        if not cleaned:
            continue
        if not any(label in cleaned for label in labels):
            continue
        raw_tokens = _NUM_TOKEN_RE.findall(cleaned)
        values = _select_row_values(raw_tokens)
        if values:
            return _series_from_values(values, prefer_first_three=True)
    return _series_for_labels(block, labels, prefer_first_three=True)


def _cash_series(text: str) -> dict[str, str]:
    current_assets_block = _section_block(text, "流動資產", "流動負債")
    if current_assets_block:
        series = _series_for_labels(
            current_assets_block,
            ("現金及現金等價物", "現金及現金等值物"),
            prefer_first_three=True,
        )
        if any(series.values()):
            return series
    return _series_for_labels(text, ("現金及現金等價物", "現金及現金等值物"))


def _derived_balance_sheet_series(text: str) -> tuple[dict[str, str], dict[str, str], dict[str, str]]:
    current_assets_block = _section_block(text, "流動資產", "流動負債")
    current_liabilities_block = _section_block(text, "流動負債", "淨流動 （負債） ╱ 資產")
    if not current_liabilities_block:
        current_liabilities_block = _section_block(text, "流動負債", "淨流動")
    if not current_liabilities_block:
        current_liabilities_block = _section_block(text, "流動負債", "截至2023")
    noncurrent_assets_block = _section_block(text, "非流動資產", "非流動負債")
    noncurrent_liabilities_block = _section_block(text, "非流動負債", "物業")

    current_assets = _section_total_series(current_assets_block)
    current_liabilities = _section_total_series(current_liabilities_block)
    noncurrent_assets = _section_total_series(noncurrent_assets_block)
    noncurrent_liabilities = _section_total_series(noncurrent_liabilities_block, ("非流動負債總計", "總計"))

    if not any(current_liabilities.values()) and any(current_assets.values()):
        net_current = _series_for_labels(text, ("淨流動 （負債） ╱ 資產", "淨流動", "淨流動負債"))
        if any(net_current.values()):
            current_liabilities = _subtract_series(current_assets, net_current)

    total_assets = _sum_series(current_assets, noncurrent_assets)
    total_liabilities = _sum_series(current_liabilities, noncurrent_liabilities)
    net_assets = _difference_series(total_assets, total_liabilities)
    return total_assets, total_liabilities, net_assets


def _latest_value(series: dict[str, str]) -> str:
    for year in reversed(_YEARS):
        value = series.get(year, "")
        if value:
            return value
    return ""


def _gross_margin_value(revenue: str, gross_profit: str) -> str:
    revenue_decimal = _to_decimal(revenue)
    gross_profit_decimal = _to_decimal(gross_profit)
    if revenue_decimal in (None, Decimal(0)) or gross_profit_decimal is None:
        return ""
    value = gross_profit_decimal / revenue_decimal * Decimal(100)
    return f"{value.quantize(Decimal('0.1'))}%"


def _gross_margin_series(revenue_series: dict[str, str], gross_profit_series: dict[str, str], explicit_series: dict[str, str]) -> dict[str, str]:
    series = {}
    for year in _YEARS:
        series[year] = _gross_margin_value(revenue_series.get(year, ""), gross_profit_series.get(year, ""))
        if series[year]:
            continue
        explicit_value = explicit_series.get(year, "")
        if explicit_value:
            raw_value = explicit_value.rstrip("%")
            decimal_value = _to_decimal(raw_value)
            if decimal_value is not None:
                explicit_value = f"{decimal_value.quantize(Decimal('0.1'))}%"
        series[year] = explicit_value
    return series


def _pct_change(previous: str, current: str) -> str:
    previous_decimal = _to_decimal(previous)
    current_decimal = _to_decimal(current)
    if previous_decimal in (None, Decimal(0)) or current_decimal is None:
        return ""
    value = (current_decimal - previous_decimal) / abs(previous_decimal) * Decimal(100)
    return f"{value.quantize(Decimal('0.1'))}%"


def _build_metric_row(label: str, series: dict[str, str]) -> FinancialMetricRow:
    yoy = {
        "2024": _pct_change(series.get("2023", ""), series.get("2024", "")),
        "2025": _pct_change(series.get("2024", ""), series.get("2025", "")),
    }
    return FinancialMetricRow(label=label, values=series, yoy=yoy)


def extract_financial_summary(text: str) -> dict[str, str]:
    revenue_series = _series_for_labels(text, ("收入", "營業收入", "營收"))
    gross_profit_series = _series_for_labels(text, ("毛利", "毛利額"))
    explicit_margin_series = _series_for_labels(text, ("毛利率",))
    net_profit_series = _series_for_labels(text, ("淨利潤", "淨虧損", "淨溢利", "純利", "年內溢利"))
    derived_assets, derived_liabilities, derived_net_assets = _derived_balance_sheet_series(text)
    total_assets_series = derived_assets if any(derived_assets.values()) else _series_for_labels(text, ("總資產", "資產總額"))
    total_liabilities_series = derived_liabilities if any(derived_liabilities.values()) else _series_for_labels(text, ("總負債", "負債總額"))
    net_assets_series = derived_net_assets if any(derived_net_assets.values()) else _series_for_labels(text, ("淨資產", "資產淨值", "總權益"))
    cash_series = _cash_series(text)
    operating_cash_flow_series = _series_for_labels(text, ("經營現金流", "經營活動現金流", "經營活動所得現金淨額"))
    investing_cash_flow_series = _series_for_labels(
        text,
        ("投資現金流", "投資活動現金流", "投資活動所得╱（所用）現金淨額", "投資活動所得"),
    )
    financing_cash_flow_series = _series_for_labels(
        text,
        ("融資現金流", "融資活動現金流", "融資活動所用現金淨額", "融資活動所用"),
    )
    gross_margin_series = _gross_margin_series(revenue_series, gross_profit_series, explicit_margin_series)

    summary = {
        "收入": _latest_value(revenue_series),
        "毛利": _latest_value(gross_profit_series),
        "毛利率": _latest_value(gross_margin_series),
        "淨利潤/淨虧損": _latest_value(net_profit_series),
        "總資產": _latest_value(total_assets_series),
        "總負債": _latest_value(total_liabilities_series),
        "淨資產": _latest_value(net_assets_series),
        "現金及現金等價物": _latest_value(cash_series),
        "經營現金流": _latest_value(operating_cash_flow_series),
        "投資現金流": _latest_value(investing_cash_flow_series),
        "融資現金流": _latest_value(financing_cash_flow_series),
    }
    for field in _FIELDS:
        summary.setdefault(field, "")
    return summary


def extract_financial_panels(text: str) -> list[FinancialPanel]:
    revenue_series = _series_for_labels(text, ("收入", "營業收入", "營收"))
    gross_profit_series = _series_for_labels(text, ("毛利", "毛利額"))
    gross_margin_series = _gross_margin_series(
        revenue_series,
        gross_profit_series,
        _series_for_labels(text, ("毛利率",)),
    )
    net_profit_series = _series_for_labels(text, ("淨利潤", "淨虧損", "淨溢利", "純利", "年內溢利"))
    derived_assets, derived_liabilities, derived_net_assets = _derived_balance_sheet_series(text)
    total_assets_series = derived_assets if any(derived_assets.values()) else _series_for_labels(text, ("總資產", "資產總額"))
    total_liabilities_series = derived_liabilities if any(derived_liabilities.values()) else _series_for_labels(text, ("總負債", "負債總額"))
    net_assets_series = derived_net_assets if any(derived_net_assets.values()) else _series_for_labels(text, ("淨資產", "資產淨值", "總權益"))
    cash_series = _cash_series(text)
    operating_cash_flow_series = _series_for_labels(text, ("經營現金流", "經營活動現金流", "經營活動所得現金淨額"))
    investing_cash_flow_series = _series_for_labels(
        text,
        ("投資現金流", "投資活動現金流", "投資活動所得╱（所用）現金淨額", "投資活動所得"),
    )
    financing_cash_flow_series = _series_for_labels(
        text,
        ("融資現金流", "融資活動現金流", "融資活動所用現金淨額", "融資活動所用"),
    )

    return [
        FinancialPanel(
            title="利潤表摘要",
            rows=[
                _build_metric_row("收入", revenue_series),
                _build_metric_row("毛利", gross_profit_series),
                _build_metric_row("毛利率", gross_margin_series),
                _build_metric_row("淨利潤/淨虧損", net_profit_series),
            ],
        ),
        FinancialPanel(
            title="資產負債表摘要",
            rows=[
                _build_metric_row("總資產", total_assets_series),
                _build_metric_row("總負債", total_liabilities_series),
                _build_metric_row("淨資產", net_assets_series),
                _build_metric_row("現金及現金等價物", cash_series),
            ],
        ),
        FinancialPanel(
            title="現金流摘要",
            rows=[
                _build_metric_row("經營現金流", operating_cash_flow_series),
                _build_metric_row("投資現金流", investing_cash_flow_series),
                _build_metric_row("融資現金流", financing_cash_flow_series),
            ],
        ),
    ]
