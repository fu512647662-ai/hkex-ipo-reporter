from dataclasses import dataclass, field


@dataclass(slots=True)
class MemoDocumentMeta:
    company_name: str
    filing_date: str
    market: str
    title: str
    sponsor_names: list[str]
    detail_url: str
    pdf_url: str | None = None


@dataclass(slots=True)
class MemoSummary:
    overall_judgment: str
    left_notes: list[str] = field(default_factory=list)
    right_notes: list[str] = field(default_factory=list)


@dataclass(slots=True)
class CounterpartyEntry:
    name: str
    value: str
    comment: str


@dataclass(slots=True)
class MemoCompanyBlock:
    industry_summary: str
    company_summary: str
    sponsor_comment: str
    shareholders: list[CounterpartyEntry] = field(default_factory=list)
    customers: list[CounterpartyEntry] = field(default_factory=list)
    suppliers: list[CounterpartyEntry] = field(default_factory=list)


@dataclass(slots=True)
class FinancialPanel:
    title: str
    comment: str
    columns: list[str]
    rows: list[tuple[str, list[str]]]
