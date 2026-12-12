from dataclasses import dataclass
import re


@dataclass(slots=True)
class FilingRecord:
    filing_date: str
    title: str
    company_name: str | None
    detail_url: str
    pdf_url: str | None
    market: str | None

    @property
    def slug(self) -> str:
        source = self.company_name or self.title
        return re.sub(r"[^\w]+", "-", source.lower()).strip("-")
