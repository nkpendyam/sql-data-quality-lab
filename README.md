# SQL data quality lab: payment-event reconciliation

A beginner QA portfolio project for testing an analytics report. It uses fabricated CSV data and a fresh in-memory SQLite database. Neither the data nor the test environment connects to a real payment service.

**Attribution:** This example was prepared with AI assistance. The recorded run verifies the repository, not personal authorship, work experience, or independent testing by the portfolio owner.

## Run from a fresh clone

Python 3.11+ with SQLite 3.37+ (standard builds are sufficient). No packages to install. Run these commands at the repo root (on Windows, use `python`; on macOS/Linux, use `python3` if needed):

```text
python qa_lab.py
python -m unittest discover -s tests -v
```

The CLI returns 0 when results match the fixture baseline and 1 when they differ. `--input PATH` compares a compatible CSV to that same baseline, not to an automatically recalculated oracle.

## Rules and independent calculation

- Raw grain: one CSV row. Report grain: a uniquely identified **payment event**, not an order. O100 has one sale and two separate refund events, so deduplicating by order would silently lose valid activity.
- Keep the first **valid** occurrence of each event ID in file order. Invalid rows do not claim their event ID. Record the input line and reason for each rejected row.
- Sales are positive; refunds are negative. Empty customer ID becomes SQL NULL and affects only the known-customer subtotal, not the overall ledger.
- Sum money in integer cents, then compare the SQL output to a hand-worked expected result.

| Check | Worked expectation |
| --- | --- |
| Rows | 10 input = 7 accepted + 3 rejected |
| Rejected lines | 6 repeated E04; 8 invalid E06 amount; 9 positive E07 refund |
| Gross cents | 1000 + 2500 + 700 + 1200 + 1800 = 7200 |
| Signed refund cents | −300 − 200 = −500 |
| Net cents | 7200 − 500 = 6700 |
| Known / unknown customer net | 4200 / 2500 |
| Posting dates | 2026-01-01: 3900; 2026-01-02: 2800 |

## Test matrix

| ID | Question | Verified behavior |
| --- | --- | --- |
| DQ-01 | Can a source row be lost or counted twice? | Each input line appears exactly once across accepted and rejected tables. |
| DQ-02 | What is the right deduplication key? | Event IDs are unique; an order can have multiple accepted events. |
| DQ-03 | Can I explain each exclusion? | Rejected row number, event ID, and reason match expectations. |
| DQ-04 | Was the duplicate added to revenue? | E04 is posted once with its original row and amount. |
| DQ-05 | Do refunds and anonymous events reconcile? | Overall and customer subtotals equal the manual baseline. |
| DQ-06 | Are dates assigned correctly in the report? | Daily totals equal independently calculated values. |
| DQ-07 | Is currency stored as a float? | SQLite stores every accepted amount as an integer. |
| DQ-08 | Can the quality gate detect drift? | A temporary one-cent change is rejected with exit code 1 and the observed wrong net is printed. |

See [verification evidence](reports/VERIFICATION.md) for an actual local run and the [release gate checklist](reports/RELEASE_GATE.md) for the source-to-order expected versus actual evidence. CI uses the same two commands on GitHub Actions.

## Interview drill

1. Explain the event grain and why an order is the wrong duplicate key, using O100.
2. Recompute net cents and why the blank customer does not lower company-wide revenue.
3. Run just the drift check: `python -m unittest discover -s tests -v -k drift`. Explain why a successful test means the tested CLI failed as expected.
4. Name one next test: define a policy for conflicting duplicates, unmatched refunds, currency, or time zones.

Limitations: single-currency fixture, no refund-to-sale balance check, no deduplication across separately loaded files, no concurrency and no production claims.
