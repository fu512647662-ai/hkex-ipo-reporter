from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
LEDGER_PATH = ROOT / "runs" / "hkex-ipo-ledger.json"


def load_overviews(brief_path: Path) -> dict[str, str]:
    text = brief_path.read_text(encoding="utf-8")
    overviews: dict[str, str] = {}
    pattern = re.compile(
        r"^## (?P<company>.+?)\n\n- 递表日期：.+?\n\n### 公司综述\n\n(?P<overview>.+?)(?=\n\n### )",
        re.MULTILINE | re.DOTALL,
    )
    for match in pattern.finditer(text):
        overview = " ".join(match.group("overview").split())
        if overview == "未能生成公司综述。":
            overview = "未确认（请参阅申请版本的概要及业务章节）"
        overviews[match.group("company")] = overview
    return overviews


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-date", required=True)
    args = parser.parse_args()

    run_dir = ROOT / "runs" / args.run_date
    overviews = load_overviews(run_dir / "daily-brief.md")
    with (run_dir / "companies.csv").open(encoding="utf-8-sig", newline="") as handle:
        filings = list(csv.DictReader(handle))
    ledger = json.loads(LEDGER_PATH.read_text(encoding="utf-8")) if LEDGER_PATH.exists() else []
    by_company = {row["company"]: row for row in ledger}
    brief_lines = [
        f"# HKEX 新递表公司基本面简报（{args.run_date} 更新）",
        "",
        "> 以下核心财务字段有待人工复核，自动提取的数字不会直接写入累计台账。",
        "",
    ]

    added = 0
    existing = 0
    for filing in filings:
        company = filing["company_name"]
        row = {
            "filing_date": filing["filing_date"],
            "company": company,
            "business": overviews.get(
                company, "未确认（请参阅申请版本的概要及业务章节）"
            ),
            "business_model": "未确认（以申请版本业务章节为准）",
            "industry_position": "未确认（以申请版本行业概览为准）",
            "latest_revenue": "未确认（待人工复核）",
            "latest_profit": "未确认（待人工复核）",
            "sources": f'{filing["detail_url"]} | {filing["pdf_url"]}',
        }
        if company in by_company:
            # This fallback only produces unverified drafts. Updates to an
            # existing company's facts must come from verified evidence.
            existing += 1
        else:
            ledger.append(row)
            by_company[company] = row
            added += 1
        brief_lines.extend(
            [
                f"## {company}",
                "",
                f'- 递表日期：{filing["filing_date"]}',
                f'- 业务简介：{row["business"]}',
                f'- 商业模式：{row["business_model"]}',
                f'- 行业地位：{row["industry_position"]}',
                "- 最新年度核心财务：收入未确认；毛利未确认；毛利率未确认；净利润/净亏损未确认",
                f'- 来源：[申请版本页面]({filing["detail_url"]})；[申请版本 PDF]({filing["pdf_url"]})',
                "",
            ]
        )

    if added:
        LEDGER_PATH.write_text(
            json.dumps(ledger, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    brief_path = run_dir / "fundamentals-brief.md"
    if not brief_path.exists():
        brief_path.write_text("\n".join(brief_lines), encoding="utf-8")
    print(f"added={added} refreshed=0 existing={existing} total={len(ledger)} overviews={len(overviews)}")


if __name__ == "__main__":
    main()
