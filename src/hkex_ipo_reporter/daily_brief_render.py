from __future__ import annotations

from .daily_brief_models import CompanyDailyBrief, FinancialPanel


def _normalize_markdown_text(value: str) -> str:
    normalized = value.replace("\r\n", "\n").replace("\r", "\n")
    normalized = " ".join(part.strip() for part in normalized.split("\n") if part.strip())
    return normalized.replace("|", r"\|")


def _render_text(value: str) -> str:
    return _normalize_markdown_text(value)


def _render_snapshot(company: CompanyDailyBrief) -> list[str]:
    if not company.company_snapshot:
        return []

    lines = ["### 公司简述", ""]
    for item in company.company_snapshot:
        if not item.value.strip():
            continue
        lines.append(f"- {_render_text(item.label)}：{_render_text(item.value)}")
    if len(lines) == 2:
        return []
    return lines


def _render_panel(panel: FinancialPanel) -> list[str]:
    lines = [
        f"### {_render_text(panel.title)}",
        "",
        "| 指标 | 2023 | 2024 | 2025 | 2024同比 | 2025同比 |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for row in panel.rows:
        lines.append(
            "| "
            + " | ".join(
                [
                    _render_text(row.label),
                    _render_text(row.values.get("2023", "")),
                    _render_text(row.values.get("2024", "")),
                    _render_text(row.values.get("2025", "")),
                    _render_text(row.yoy.get("2024", "")),
                    _render_text(row.yoy.get("2025", "")),
                ]
            )
            + " |"
        )
    return lines


def _render_data_notes(company: CompanyDailyBrief) -> list[str]:
    lines = ["### 数据说明", ""]
    if company.missing_fields:
        lines.extend(f"- {_render_text(field)}" for field in company.missing_fields)
    else:
        lines.append("- 核心字段已提取。")
    return lines


def render_daily_brief(run_date: str, companies: list[CompanyDailyBrief]) -> str:
    lines = [
        "# HKEX 新递表公司日报",
        "",
        f"- 运行日期：{_render_text(run_date)}",
        f"- 公司数量：{len(companies)}",
        "",
    ]

    for company in companies:
        lines.extend(
            [
                f"## {_render_text(company.company_name)}",
                "",
                f"- 递表日期：{_render_text(company.filing_date)}",
                "",
                "### 公司综述",
                "",
                _render_text(company.overview_summary or "未能生成公司综述。"),
                "",
            ]
        )
        snapshot_lines = _render_snapshot(company)
        if snapshot_lines:
            lines.extend(snapshot_lines)
            lines.append("")
        for panel in company.financial_panels:
            lines.extend(_render_panel(panel))
            lines.append("")
        lines.extend([*_render_data_notes(company), ""])

    return "\n".join(lines).rstrip() + "\n"
