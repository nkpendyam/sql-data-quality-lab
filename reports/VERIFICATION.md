# Local verification

Windows local run: Python 3.11.15 / SQLite 3.51.2. Tests were run during AI-assisted preparation.

## Fixture CLI

~~~text
> python qa_lab.py
input=10 | accepted=7 | rejected=3 | gross=7200 | refunds=-500 | net=6700 | known_net=4200 | unknown_net=2500
PASS: counts and cent totals match the fixture baseline
~~~

## Tests

~~~text
> python -m unittest discover -s tests -v
test_amount_is_stored_as_integer_cents (test_qa_lab.ReconciliationTests.test_amount_is_stored_as_integer_cents) ... ok
test_cli_reports_nonzero_exit_when_input_total_drifts_by_one_cent (test_qa_lab.ReconciliationTests.test_cli_reports_nonzero_exit_when_input_total_drifts_by_one_cent) ... ok
test_duplicate_is_not_counted_in_accepted_totals (test_qa_lab.ReconciliationTests.test_duplicate_is_not_counted_in_accepted_totals) ... ok
test_every_source_row_has_exactly_one_disposition (test_qa_lab.ReconciliationTests.test_every_source_row_has_exactly_one_disposition) ... ok
test_expected_daily_subtotals (test_qa_lab.ReconciliationTests.test_expected_daily_subtotals) ... ok
test_one_accepted_row_per_event_id_not_per_order_id (test_qa_lab.ReconciliationTests.test_one_accepted_row_per_event_id_not_per_order_id) ... ok
test_refunds_reduce_net_and_anonymous_sale_still_counts (test_qa_lab.ReconciliationTests.test_refunds_reduce_net_and_anonymous_sale_still_counts) ... ok
test_rejects_have_expected_source_lines_and_reasons (test_qa_lab.ReconciliationTests.test_rejects_have_expected_source_lines_and_reasons) ... ok
test_source_events_roll_up_to_expected_persisted_orders (test_qa_lab.ReconciliationTests.test_source_events_roll_up_to_expected_persisted_orders) ... ok

----------------------------------------------------------------------
Ran 9 tests in 0.064s

OK
~~~

## Source-to-order query

Output tuples are order ID, posted event count, net cents.

~~~text
[('O100', 3, 500), ('O101', 1, 2500), ('O102', 1, 700), ('O103', 1, 1200), ('O105', 1, 1800)]
~~~

The drift test deliberately expects the CLI to return 1 on a temporary one-cent mutation; the committed fixture still passes.

