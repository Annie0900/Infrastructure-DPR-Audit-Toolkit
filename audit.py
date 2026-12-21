"""Small, offline quantity reconciliation utility for fictional or authorized CSV data."""
import argparse
import csv
import json
from collections import defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path
import sys

KEY = ("zone", "diameter_mm", "pipe_no", "item", "unit")
DPR_FIELDS = ("entry_id", "work_date", *KEY, "quantity")
BILL_FIELDS = KEY + ("quantity",)

def quantity(raw):
    try:
        value = Decimal(raw.strip())
    except (AttributeError, InvalidOperation):
        raise ValueError("quantity must be a decimal number")
    if not value.is_finite() or value < 0:
        raise ValueError("quantity must be finite and non-negative")
    return value

def load(path, fields, detailed=False):
    totals = defaultdict(Decimal)
    seen = set()
    signatures = {}
    warnings = []
    with open(path, encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames is None or len(set(reader.fieldnames)) != len(reader.fieldnames):
            raise ValueError(f"{path}: missing or duplicate column headers")
        if not set(fields).issubset(reader.fieldnames):
            raise ValueError(f"{path}: required columns: {', '.join(fields)}")
        for n, row in enumerate(reader, 2):
            try:
                if None in row or any(not (row.get(f) or "").strip() for f in fields):
                    raise ValueError("missing or extra field")
                val = quantity(row["quantity"])
                k = tuple(row[f].strip() for f in KEY)
                if detailed:
                    from datetime import date
                    day = date.fromisoformat(row["work_date"].strip()).isoformat()
                    eid = row["entry_id"].strip()
                    if eid in seen:
                        raise ValueError(f"duplicate entry ID: {eid}")
                    seen.add(eid)
                    sig = (day, k, val)
                    if sig in signatures:
                        warnings.append({"line": n, "possible_duplicate_of_line": signatures[sig],
                                         "entry_id": eid})
                    else:
                        signatures[sig] = n
                totals[k] += val
            except ValueError as exc:
                raise ValueError(f"{path}:{n}: {exc}") from exc
    return totals, warnings

def reconcile(dpr, bill):
    actual, warnings = load(dpr, DPR_FIELDS, True)
    claimed, _ = load(bill, BILL_FIELDS)
    rows = []
    for key in sorted(actual.keys() | claimed.keys()):
        d, b = actual.get(key, Decimal(0)), claimed.get(key, Decimal(0))
        if key not in actual:
            status = "BILL_ONLY"
        elif key not in claimed:
            status = "DPR_ONLY"
        elif b == d:
            status = "MATCH"
        elif b > d:
            status = "OVER_CLAIM"
        else:
            status = "UNDER_CLAIM"
        rows.append(dict(zip(KEY, key)) | {"dpr_quantity": str(d), "bill_quantity": str(b),
                      "difference_bill_minus_dpr": str(b-d), "status": status})
    return {"rows": rows, "possible_duplicate_entries": warnings,
            "review_required": bool(warnings or any(r["status"] != "MATCH" for r in rows))}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("dpr", type=Path)
    p.add_argument("bill", type=Path)
    args = p.parse_args()
    try:
        result = reconcile(args.dpr, args.bill)
    except (OSError, ValueError, csv.Error) as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 1 if result["review_required"] else 0

if __name__ == "__main__":
    sys.exit(main())
