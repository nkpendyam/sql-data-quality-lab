"""Load synthetic payment events and run SQL reconciliation using only the stdlib."""
import argparse
import csv
import re
import sqlite3
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEFAULT_INPUT = ROOT / "data" / "orders.csv"
FIELDS = ("event_id", "order_id", "event_date", "customer_id", "event_type", "amount_cents")
# Independent fixture oracle, derived from a hand calculation in README.md.
EXPECTED = (10, 7, 3, 7200, -500, 6700, 4200, 2500)


def reason_for_rejection(row, seen):
    if not row["event_id"] or not row["order_id"]:
        return "missing_id"
    try:
        if date.fromisoformat(row["event_date"]).isoformat() != row["event_date"]:
            return "invalid_date"
    except ValueError:
        return "invalid_date"
    if not re.fullmatch(r"-?[0-9]{1,12}", row["amount_cents"]):
        return "invalid_amount"
    amount = int(row["amount_cents"])
    if not (
        row["event_type"] == "sale" and amount > 0
        or row["event_type"] == "refund" and amount < 0
    ):
        return "invalid_type_or_sign"
    if row["event_id"] in seen:
        return "duplicate_event"
    return None


def load_fixture(connection, csv_path=DEFAULT_INPUT):
    connection.executescript((ROOT / "sql" / "schema.sql").read_text(encoding="utf-8"))
    seen = set()
    source_count = 0
    with csv_path.open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        if tuple(reader.fieldnames or ()) != FIELDS:
            raise ValueError("CSV header does not match the payment-event schema")
        for source_row, raw in enumerate(reader, start=2):
            source_count += 1
            if None in raw or any(value is None for value in raw.values()):
                raise ValueError(f"Malformed CSV record on line {source_row}")
            row = {key: value.strip() for key, value in raw.items()}
            reason = reason_for_rejection(row, seen)
            if reason:
                connection.execute("INSERT INTO rejects VALUES (?, ?, ?)",
                                   (source_row, row["event_id"], reason))
                continue
            connection.execute("INSERT INTO posted VALUES (?, ?, ?, ?, ?, ?, ?)",
                               (source_row, row["event_id"], row["order_id"], row["event_date"],
                                row["customer_id"] or None, row["event_type"], int(row["amount_cents"])))
            seen.add(row["event_id"])
    connection.commit()
    return source_count


def reconcile(connection, source_count):
    sql = (ROOT / "sql" / "reconciliation.sql").read_text(encoding="utf-8")
    totals = connection.execute(sql).fetchone()
    return (source_count, *totals)


def main():
    cli = argparse.ArgumentParser(description="Check the synthetic fixture against independently worked totals.")
    cli.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    args = cli.parse_args()
    with sqlite3.connect(":memory:") as db:
        count = load_fixture(db, args.input)
        actual = reconcile(db, count)
    names = ("input", "accepted", "rejected", "gross", "refunds", "net", "known_net", "unknown_net")
    print(" | ".join(f"{name}={value}" for name, value in zip(names, actual)))
    if actual != EXPECTED or actual[0] != actual[1] + actual[2]:
        print(f"FAIL: reconciliation differs from baseline {EXPECTED}")
        return 1
    print("PASS: counts and cent totals match the fixture baseline")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
