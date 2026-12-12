from __future__ import annotations

from pathlib import Path
import json
import re
import unicodedata
from xml.etree import ElementTree as ET
from zipfile import ZipFile

if __package__:
    from .build_hkex_ledger_xlsx import HEADER_MAP, col_letter
else:
    from build_hkex_ledger_xlsx import HEADER_MAP, col_letter


ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "runs" / "hkex-ipo-ledger.xlsx"

EXPECTED_SNIPPETS = list(HEADER_MAP.values())


def verify_xlsx(path: Path) -> None:
    with ZipFile(path) as zf:
        corrupt = zf.testzip()
        if corrupt:
            raise ValueError(f"Corrupt workbook member: {corrupt}")
        workbook_xml = zf.read("xl/workbook.xml").decode("utf-8")
        sheet_xml = zf.read("xl/worksheets/sheet1.xml").decode("utf-8")

    if "IPO台账" not in workbook_xml:
        raise AssertionError("Workbook sheet name missing IPO台账")

    missing = [item for item in EXPECTED_SNIPPETS if item not in sheet_xml]
    if missing:
        raise AssertionError(f"Missing expected snippets: {missing}")

    records = json.loads(path.with_suffix(".json").read_text(encoding="utf-8-sig"))
    records.sort(key=lambda r: (r["filing_date"], r["company"]), reverse=True)
    names = [re.sub(r"[\W_]", "", unicodedata.normalize("NFKC", r["company"])).casefold() for r in records]
    if len(set(names)) != len(names):
        raise ValueError("Duplicate ledger company")
    expected = [list(HEADER_MAP.values())] + [[r[k] for k in HEADER_MAP] for r in records]
    root = ET.fromstring(sheet_xml)
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    rows = root.findall("m:sheetData/m:row", ns)
    if len(rows) != len(expected):
        raise ValueError("Workbook and JSON row counts differ")
    for n, (row, values) in enumerate(zip(rows, expected), 1):
        cells = row.findall("m:c", ns)
        if len(cells) != len(values):
            raise ValueError(f"Unexpected cell count in row {n}")
        for index, (cell, value) in enumerate(zip(cells, values), 1):
            ref = f"{col_letter(index)}{n}"
            if (not value.strip() or cell.get("r") != ref or cell.get("t") != "inlineStr"
                    or cell.find("m:f", ns) is not None or cell.findtext("m:is/m:t", namespaces=ns) != value):
                raise ValueError(f"Missing or mismatched ledger value at {ref}")


if __name__ == "__main__":
    verify_xlsx(TARGET)
    print(f"verified: {TARGET}")
