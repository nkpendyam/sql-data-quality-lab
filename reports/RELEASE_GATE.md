# Release gate: synthetic payment reporting

Use these gates before calling the example report ready. In a real release, investigate each mismatch and rerun on the same source snapshot before approval; record a report issue with the failing row IDs or date, expected/actual values, and reproduction command.

| Gate | What must be true | If it fails |
| --- | --- | --- |
| Input disposition | All 10 rows are posted once or rejected once with an explicit reason. | Check the exported row against the posted/reject tables; do not hide an unclassified row. |
| Event and order grain | Seven posted event IDs roll up to five orders; O100 has three events. | Trace the duplicate event ID or missing order, and check whether an incorrect join or deduplication key changed the grain. |
| Money and segmentation | Gross 7,200 and refunds −500 give 6,700 net cents; 4,200 known + 2,500 unknown customer cents also give 6,700. | Identify the affected order/date and isolate the first differing event amount before changing an expected number. |
| Negative control | A one-cent fixture mutation returns exit code 1; it does not silently pass. | Treat the release gate itself as broken. Restore detection before accepting the reporting change. |

## Expected vs actual: source to persisted order rollup

Expected below is calculated from the CSV using the documented rules, independently of the query under test. Actual came from `sql/order_reconciliation.sql` against the in-memory SQLite table populated from the same fixture.

| Order | Source evidence | Expected events / net cents | Actual events / net cents |
| --- | --- | ---: | ---: |
| O100 | E01 + E03 + E09 | 3 / 500 | 3 / 500 |
| O101 | E02, anonymous customer | 1 / 2,500 | 1 / 2,500 |
| O102 | E04 once, excluding the repeated row | 1 / 700 | 1 / 700 |
| O103 | E05 accepted; positive refund E07 rejected | 1 / 1,200 | 1 / 1,200 |
| O104 | E06 rejected, invalid amount | Absent | Absent |
| O105 | E08 accepted | 1 / 1,800 | 1 / 1,800 |

**Mismatch exercise:** run `python -m unittest discover -s tests -v -k drift`. The test makes a temporary source copy, changes E01 from 1,000 to 1,001 cents, and verifies the CLI reports 6,701 against the expected baseline of 6,700, with exit code 1. Before opening the test, predict which order and day changed and by how much. No checked-in fixture data is changed.

See [actual run output](VERIFICATION.md).
