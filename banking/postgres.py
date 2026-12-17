"""Load source batches into PostgreSQL and export immutable files for the lake.

One source event ID may appear in multiple deliveries. Transport sequence IDs
are intentionally not used as a high-water mark; the sealed batch ID is the unit.
"""
import argparse
import csv
import hashlib
import io
import os
from pathlib import Path
import psycopg
from psycopg import sql
from banking.generate import FIELDS

COLS = ", ".join(FIELDS)


def load(conn, path):
    path = Path(path)
    payload = path.read_bytes()
    checksum = hashlib.sha256(payload).hexdigest()
    rows = list(csv.DictReader(io.StringIO(payload.decode("utf-8"))))
    if not rows:
        raise ValueError("Empty source batch")
    with conn.transaction(), conn.cursor() as cur:
        cur.execute("SELECT sha256 FROM source_batch WHERE batch_id=%s FOR UPDATE", (path.stem,))
        existing = cur.fetchone()
        if existing:
            if existing[0] != checksum:
                raise ValueError("Attempt to alter sealed batch")
            return
        cur.execute("INSERT INTO source_batch VALUES (%s,%s,%s)", (path.stem, checksum, len(rows)))
        with cur.copy(f"COPY source_event (batch_id,row_number,{COLS}) FROM STDIN") as copy:
            for ix, row in enumerate(rows, 1):
                copy.write_row([path.stem, ix, *(row[k] or "" for k in FIELDS)])


def export(conn, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    with conn.cursor() as cur:
        cur.execute("SELECT batch_id FROM source_batch ORDER BY batch_id")
        for (batch,) in cur.fetchall():
            if not batch.startswith("batch_") or not batch[6:].isdigit():
                raise ValueError("Invalid batch ID")
            path = out / (batch + ".csv")
            buffer = io.BytesIO()
            query = sql.SQL("COPY (SELECT " + COLS + " FROM source_event WHERE batch_id = {} "
                            "ORDER BY row_number) TO STDOUT WITH (FORMAT CSV, HEADER TRUE)").format(sql.Literal(batch))
            with cur.copy(query) as copy:
                for chunk in copy:
                    buffer.write(chunk)
            payload = buffer.getvalue()
            if path.exists():
                if path.read_bytes() != payload:
                    raise ValueError(f"Existing export differs: {path}")
                continue
            tmp = path.with_suffix(".tmp")
            tmp.write_bytes(payload)
            tmp.replace(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["init", "load", "export"])
    parser.add_argument("--data", default="data/generated")
    parser.add_argument("--out", default="data/landing")
    args = parser.parse_args()
    with psycopg.connect(os.environ["BANKING_DSN"]) as conn:
        if args.command == "init":
            conn.execute(Path("sql/source.sql").read_text())
        elif args.command == "load":
            for path in sorted(Path(args.data).glob("batch_*.csv")):
                load(conn, path)
        else:
            export(conn, args.out)
