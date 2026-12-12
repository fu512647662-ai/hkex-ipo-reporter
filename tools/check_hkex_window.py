"""Cross-check a run's CSV against the public Main Board and GEM annual indexes."""

import argparse
import csv
from datetime import date, datetime, timedelta, timezone
import json
from pathlib import Path
import re
from urllib.request import urlopen

from hkex_ipo_reporter.crawler import is_first_submission, parse_hkex_date


RUNS = Path(__file__).resolve().parents[1] / "runs"
BASE = "https://www1.hkexnews.hk/ncms/json/eds"


def check_index(data, board, start, end, historical_keys=()):
    apps = data["app"]
    updated = parse_hkex_date(data["uDate"])
    generated = datetime.fromtimestamp(int(data["genDate"]) / 1000, timezone(timedelta(hours=8))).date()
    events = {}
    review = []
    labeled_proofs = 0
    if not isinstance(apps, list):
        raise ValueError("unexpected applicant list")
    if not apps:
        review.append(f"{board}: empty annual index; verify board coverage")
    if generated < end - timedelta(days=1):
        review.append(f"{board}: index generated {generated}; check latest publication")
    for app in apps:
        filing_id = str(app["id"])
        name = app["a"]
        first_dates = set()
        for doc in app["ls"] + app["ps"]:
            filed = parse_hkex_date(doc["d"])
            label = doc.get("nF") or doc.get("nS1") or ""
            if is_first_submission(label):
                labeled_proofs += 1
                first_dates.add(filed)
                key = (board, filing_id, filed.isoformat())
                if start <= filed <= end or key in historical_keys:
                    events[key] = name
            elif start <= filed <= end and ("申請版本" in label or "申请版本" in label or not label):
                review.append(f"{board}/{filing_id}: {name} {filed} {label or 'missing document type'}")
        if start <= parse_hkex_date(app["d"]) <= end and not first_dates:
            review.append(f"{board}/{filing_id}: {name} annual entry without a dated first AP")
    if apps and not labeled_proofs:
        review.append(f"{board}: no recognizable first-proof labels in this annual index")
    return {"board": board, "applicants": len(apps), "updated": updated.isoformat(),
            "generated": generated.isoformat(), "window_first_proofs": len(events.keys() - set(historical_keys))}, events, review


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--from-date", type=date.fromisoformat, required=True, help="inclusive, including buffer")
    parser.add_argument("--run-date", type=date.fromisoformat, required=True)
    parser.add_argument("--runs", type=Path, default=RUNS)
    parser.add_argument("--all-differences", action="store_true")
    args = parser.parse_args()
    start, end = args.from_date, args.run_date
    if start > end:
        parser.error("--from-date must be on or before --run-date")
    public, indexes, review = {}, [], []
    csv_events = {}
    backfills = set()
    with (args.runs / end.isoformat() / "companies.csv").open(encoding="utf-8-sig", newline="") as handle:
        records = csv.DictReader(handle)
        required = {"filing_date", "detail_url", "pdf_url", "company_name", "market"}
        if not required.issubset(records.fieldnames or []):
            raise ValueError("incomplete CSV header")
        for record in records:
            filed = date.fromisoformat(record["filing_date"])
            if filed > end:
                review.append(f"CSV future date: {filed} {record['company_name']}")
                continue
            match = re.search(r"/app/(sehk|gem)/\d{4}/(\d+)/", record["detail_url"] or record["pdf_url"])
            if not match:
                review.append(f"CSV missing application ID: {record['company_name']}")
                continue
            key = (*match.groups(), filed.isoformat())
            if filed < start:
                backfills.add(key)
            if key in csv_events or record["market"].casefold() != key[0]:
                review.append(f"CSV duplicate or board mismatch: {key}")
            csv_events[key] = record["company_name"]
    years = set(range(start.year, end.year + 1)) | {date.fromisoformat(key[2]).year for key in backfills}
    for year in sorted(years):
        for board in ("sehk", "gem"):
            url = f"{BASE}/app_{year}_{board}_c.json"
            with urlopen(url, timeout=30) as source:
                summary, events, notes = check_index(json.load(source), board, start, min(end, date(year, 12, 31)), backfills)
            indexes.append(dict(year=year, **summary))
            public.update(events)
            review.extend(notes)
    for key in sorted(public.keys() | csv_events.keys()):
        if public.get(key) != csv_events.get(key):
            review.append(f"{'/'.join(key)} index={public.get(key)} csv={csv_events.get(key)}")
    print(json.dumps({"indexes": indexes, "csv_window": len(csv_events) - len(backfills), "csv_backfills": len(backfills),
                      "differences": len(review), "review": review if args.all_differences else review[:10]}, ensure_ascii=False))
    return int(bool(review))


if __name__ == "__main__":
    raise SystemExit(main())
