import os
import pytest
from banking.generate import batches, write_csv
from banking.reference import Reference

pytest.importorskip("pyspark")
from pyspark.sql import SparkSession
from banking.spark_pipeline import RAW_SCHEMA, classify, gold_frames, latest, clean_batch, process, local_spark


@pytest.fixture(scope="module")
def spark():
    session = (SparkSession.builder.master("local[2]").appName("banking-tests")
               .config("spark.sql.shuffle.partitions", "2").config("spark.ui.enabled", "false")
               .config("spark.sql.session.timeZone", "UTC").getOrCreate())
    yield session
    session.stop()


def test_spark_matches_reference(spark):
    first, second = batches(1000)
    reference = Reference()
    reference.ingest(first)
    reference.ingest(second)
    raw = spark.createDataFrame(first + second, RAW_SCHEMA)
    valid, bad = classify(clean_batch(raw))
    silver = latest(valid)
    assert bad.count() == reference.metrics()["quarantined_events"]
    assert valid.count() == reference.metrics()["valid_events"]
    assert silver.count() == reference.metrics()["silver_transactions"]
    actual = gold_frames(silver)["daily_kpis"].collect()
    def norm(row):
        row = row.asDict()
        row["date_key"] = str(row["date_key"])
        return row
    assert sorted(map(norm, actual), key=lambda r: (r["date_key"], r["channel"])) == reference.gold()["daily_kpis"]
