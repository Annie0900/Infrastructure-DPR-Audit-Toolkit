# Infrastructure DPR Audit Toolkit

A small, early-stage Python tool to help civil engineers compare daily progress report (DPR) quantities with contractor bill quantities. It is a standalone demonstration, not a release of any employer's internal application.

## What works today

- Group quantities by zone, pipe diameter, pipe number, item and unit.
- Compare DPR and bill totals using decimal arithmetic.
- Flag over-claims, under-claims and missing items.
- Reject repeated entry IDs and flag possible repeated measurements for manual review.
- Keep separate work dates and different items distinct.

## Try it

Requires Python 3.10 or later; no third-party libraries.

```sh
python audit.py examples/dpr.csv examples/bill.csv
python -m unittest discover -s tests -v
```

The example uses fictional data: two items match and the 150 mm laying item has a 3 m over-claim. The command prints JSON. Exit codes: 0 = no differences or warnings; 1 = review required; 2 = invalid input.

## Input CSV

Export only authorized, non-confidential data from spreadsheets. Use the same reporting period in both CSVs. The DPR CSV needs entry_id, work_date (YYYY-MM-DD), zone, diameter_mm, pipe_no, item, unit and quantity. The bill CSV needs zone, diameter_mm, pipe_no, item, unit and quantity. Identifiers are case-sensitive text; use consistent spelling, diameter format and units. Each DPR entry ID must be unique. The bill can contain multiple rows per item, which are summed. Quantities must be non-negative finite decimals.

## Limitations

This is an initial prototype, not certified billing software. It assumes the input files are already filtered to the same project and reporting period; it does not check project identity, date cutoffs, unit conversions, pipe completion, rates, taxes, fittings payment rules or Excel formulas. It does not remove suspected duplicates automatically. It compares exact quantities, with no rounding tolerance. Review every result with source measurements before use.

## Future plans

Add Excel import, configurable validation rules, and improved reporting after testing and feedback. No public adoption or production deployment is claimed.

## Privacy and contributions

Only submit fictional examples or data you have permission to share. Do not upload employer code, actual contractor bills, private project records or credentials. Feedback and small improvements are welcome.

License: MIT (see LICENSE in the repository).
