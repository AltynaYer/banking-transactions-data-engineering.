"""Create immutable event batches. All money is CHF integer cents."""
import argparse
import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

FIELDS = ["event_id", "transaction_id", "version", "event_time", "customer_id",
          "channel", "direction", "status", "currency", "amount_cents"]
CHANNELS = ("CARD", "TRANSFER", "ATM", "DIRECT_DEBIT")


def batches(n=100_000, seed=42):
    if n < 10:
        raise ValueError("At least 10 base transactions are required")
    rng = random.Random(seed)
    start = datetime(2025, 1, 1)
    rows = []
    for i in range(1, n + 1):
        rows.append(dict(event_id=f"E{i:08}", transaction_id=f"T{i:08}", version="1",
                         event_time=(start + timedelta(seconds=rng.randrange(90 * 86400))).isoformat(),
                         customer_id=f"C{rng.randint(1, 2500):05}", channel=rng.choice(CHANNELS),
                         direction=rng.choice(("DEBIT", "CREDIT")),
                         status=rng.choices(("POSTED", "DECLINED", "PENDING"), (90, 5, 5))[0],
                         currency="CHF", amount_cents=str(rng.randint(100, 500_000))))
    split = n * 8 // 10
    first, second = rows[:split], rows[split:]
    # Late-arriving corrections for transactions already ingested.
    for ix, row in enumerate(first[:max(1, n // 500)]):
        second.append({**row, "event_id": f"U{ix:08}", "version": "2", "status": "POSTED"})
    # Intentional malformed events; IDs remain valid for auditable quarantine.
    for ix, row in enumerate(second[:max(1, n // 1000)]):
        second.append({**row, "event_id": f"X{ix:08}", "transaction_id": f"BAD{ix:08}",
                       "amount_cents": "-50" if ix % 2 == 0 else "", "currency": "USD"})
    second.extend(first[:max(1, n // 1000)])  # exact replay across batches
    return first, second


def write_csv(path, rows, fields=FIELDS):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def generate(out, n=100_000, seed=42):
    out = Path(out)
    for number, rows in enumerate(batches(n, seed), 1):
        write_csv(out / f"batch_{number:04}.csv", rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="data/generated")
    parser.add_argument("--rows", type=int, default=100_000)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    generate(args.out, args.rows, args.seed)
