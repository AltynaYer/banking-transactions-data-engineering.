"""Run full-volume Spark transformation parity without a Delta JVM dependency."""
import argparse
import json
from pathlib import Path
from pyspark.sql import SparkSession
from banking.spark_pipeline import read_batch, clean_batch, classify, latest, gold_frames, assert_unique
from banking.reference import run


def verify(data, out):
    reference = run(data, out)
    spark = (SparkSession.builder.master("local[2]").appName("banking-full-parity")
             .config("spark.driver.bindAddress", "127.0.0.1").config("spark.ui.enabled", "false")
             .config("spark.sql.shuffle.partitions", "4").config("spark.sql.session.timeZone", "UTC")
             .getOrCreate())
    try:
        paths = sorted(Path(data).glob("batch_*.csv"))
        raw = clean_batch(read_batch(spark, [str(path.resolve()) for path in paths])).cache()
        valid, bad = classify(raw)
        valid = valid.cache()
        assert_unique(valid, ["transaction_id", "version"], "Revision collision")
        silver = latest(valid).cache()
        metrics = {"bronze_unique_events": raw.count(), "valid_events": valid.count(),
                   "quarantined_events": bad.count(), "silver_transactions": silver.count()}
        metrics["superseded_valid_events"] = metrics["valid_events"] - metrics["silver_transactions"]
        assert metrics == reference.metrics()
        daily = []
        for row in gold_frames(silver)["daily_kpis"].collect():
            item = row.asDict()
            item["date_key"] = str(item["date_key"])
            daily.append(item)
        assert sorted(daily, key=lambda r: (r["date_key"], r["channel"])) == reference.gold()["daily_kpis"]
        print(json.dumps({"spark_metrics": metrics, "daily_kpi_rows_matched": len(daily)}, indent=2))
    finally:
        spark.stop()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", default="data/generated")
    p.add_argument("--out", default="output/reference")
    args = p.parse_args()
    verify(args.data, args.out)
