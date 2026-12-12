"""Data models for the daily brief assembly layer."""

from dataclasses import dataclass, field


@dataclass(slots=True)
class FinancialMetricRow:
    label: str
    values: dict[str, str] = field(default_factory=dict)
    yoy: dict[str, str] = field(default_factory=dict)


@dataclass(slots=True)
class FinancialPanel:
    title: str
    rows: list[FinancialMetricRow] = field(default_factory=list)


@dataclass(slots=True)
class SnapshotItem:
    label: str
    value: str


@dataclass(slots=True)
class CompanyDailyBrief:
    company_name: str
    filing_date: str
    overview_summary: str = ""
    company_snapshot: list[SnapshotItem] = field(default_factory=list)
    industry_summary: str = ""
    business_summary: str = ""
    financials: dict[str, str] = field(default_factory=dict)
    financial_panels: list[FinancialPanel] = field(default_factory=list)
    missing_fields: list[str] = field(default_factory=list)
