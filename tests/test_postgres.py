import csv
import os
from pathlib import Path
import pytest
from banking.generate import batches, write_csv
from banking.postgres import load, export
import psycopg


@pytest.mark.postgres
@pytest.mark.skipif(not os.getenv("TEST_BANKING_DSN"), reason="Set TEST_BANKING_DSN to a disposable PostgreSQL database")
def test_source_roundtrip(tmp_path):
    src, dest = tmp_path / "src", tmp_path / "landing"
    for ix, rows in enumerate(batches(100), 1):
        write_csv(src / f"batch_{ix:04}.csv", rows)
    with psycopg.connect(os.environ["TEST_BANKING_DSN"]) as conn:
        # A disposable schema isolates test data from other runs.
        import uuid
        schema = "test_" + uuid.uuid4().hex
        conn.execute(f"CREATE SCHEMA {schema}")
        conn.execute(f"SET search_path TO {schema}")
        try:
            conn.execute(Path("sql/source.sql").read_text())
            for path in sorted(src.glob("*.csv")):
                load(conn, path)
                load(conn, path)
            assert conn.execute("SELECT count(*) FROM source_batch").fetchone()[0] == 2
            assert conn.execute("SELECT count(*) FROM source_event").fetchone()[0] == 103
            export(conn, dest)
            export(conn, dest)
            for path in src.glob("*.csv"):
                with path.open() as original, (dest / path.name).open() as delivered:
                    assert list(csv.DictReader(original)) == list(csv.DictReader(delivered))
            path = src / "batch_0001.csv"
            path.write_text(path.read_text().replace("CHF", "USD", 1))
            with pytest.raises(ValueError, match="sealed"):
                load(conn, path)
        finally:
            conn.execute(f"DROP SCHEMA {schema} CASCADE")
