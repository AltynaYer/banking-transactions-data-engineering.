"""Executable reference implementation for offline validation and BI exports.

This is a small-data semantic oracle, not a replacement for the Spark pipeline.
"""
import argparse
import csv
import json
import re
from collections import defaultdict
from pathlib import Path
from banking.contracts import EVENT_PATTERN, reason
from banking.generate import FIELDS, write_csv


class Reference:
    def __init__(self):
        self.bronze = {}
        self.silver = {}
        self.quarantine = {}
        self.valid_events = {}

    def ingest(self, rows):
        candidate = self.bronze.copy()
        for row in rows:
            row = {k: row.get(k) or "" for k in FIELDS}
            key = row["event_id"]
            if not re.fullmatch(EVENT_PATTERN, key):
                raise ValueError("Missing or malformed event identity")
            if key in candidate and candidate[key] != row:
                raise ValueError(f"Conflicting event identity: {key}")
            candidate[key] = row
        # Reject ambiguous revisions before committing the incoming batch.
        seen = {}
        for key, row in candidate.items():
            if reason(row) is None:
                version_key = (row["transaction_id"], int(row["version"]))
                if version_key in seen and seen[version_key] != key:
                    raise ValueError(f"Conflicting transaction revision: {version_key}")
                seen[version_key] = key
        for key in candidate.keys() - self.bronze.keys():
            row = candidate[key]
            error = reason(row)
            if error:
                self.quarantine[key] = {**row, "reason": error}
                continue
            typed = {**row, "version": int(row["version"]), "amount_cents": int(row["amount_cents"])}
            self.valid_events[key] = typed
            txn = row["transaction_id"]
            if txn not in self.silver or typed["version"] > self.silver[txn]["version"]:
                self.silver[txn] = typed
        self.bronze = candidate

    def gold(self):
        fact = []
        for row in sorted(self.silver.values(), key=lambda r: r["transaction_id"]):
            fact.append({k: row[k] for k in ("transaction_id", "customer_id", "channel", "direction",
                                             "status", "currency", "amount_cents", "version")} |
                        {"date_key": row["event_time"][:10]})
        dim_customer = [{"customer_id": item} for item in sorted({r["customer_id"] for r in fact})]
        dim_channel = [{"channel": item} for item in sorted({r["channel"] for r in fact})]
        dim_date = [{"date_key": item, "year": int(item[:4]), "month": int(item[5:7])}
                    for item in sorted({r["date_key"] for r in fact})]
        daily = defaultdict(lambda: dict(transaction_count=0, posted_count=0, declined_count=0,
                                          posted_debit_cents=0, posted_credit_cents=0))
        for row in fact:
            key = (row["date_key"], row["channel"])
            metric = daily[key]
            metric["transaction_count"] += 1
            metric["declined_count"] += row["status"] == "DECLINED"
            if row["status"] == "POSTED":
                metric["posted_count"] += 1
                metric["posted_" + row["direction"].lower() + "_cents"] += row["amount_cents"]
        return {"fact_transactions": fact, "dim_customer": dim_customer, "dim_channel": dim_channel,
                "dim_date": dim_date, "daily_kpis": [{"date_key": k[0], "channel": k[1], **v}
                                                    for k, v in sorted(daily.items())]}

    def metrics(self):
        return {"bronze_unique_events": len(self.bronze), "valid_events": len(self.valid_events),
                "quarantined_events": len(self.quarantine), "silver_transactions": len(self.silver),
                "superseded_valid_events": len(self.valid_events) - len(self.silver)}


def run(data, out):
    state = Reference()
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    history = []
    for path in sorted(Path(data).glob("batch_*.csv")):
        with path.open(newline="", encoding="utf-8") as file:
            rows = list(csv.DictReader(file))
        state.ingest(rows)
        history.append({"batch": path.name, "input_rows": len(rows), **state.metrics()})
    if not history:
        raise ValueError("No batches found")
    for name, rows in state.gold().items():
        if rows:
            write_csv(out / f"{name}.csv", rows, list(rows[0]))
    if state.quarantine:
        write_csv(out / "quarantine.csv", state.quarantine.values(), FIELDS + ["reason"])
    (out / "metrics.json").write_text(json.dumps(history, indent=2) + "\n")
    print(json.dumps(history, indent=2))
    return state


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", default="data/generated")
    parser.add_argument("--out", default="output/reference")
    args = parser.parse_args()
    run(args.data, args.out)
