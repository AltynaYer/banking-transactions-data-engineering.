"""Incremental Spark + Delta pipeline. A single writer processes immutable batches."""
import argparse
import re
from pyspark.sql import SparkSession, Window, functions as F, types as T
from delta.tables import DeltaTable
from banking.contracts import EVENT_PATTERN, INT_PATTERN, MAX_CENTS, MAX_VERSION, TS_PATTERN
from banking.generate import FIELDS, CHANNELS

RAW_SCHEMA = T.StructType([T.StructField(name, T.StringType()) for name in FIELDS])


def read_batch(spark, filename):
    raw = spark.read.option("header", True).option("mode", "FAILFAST").option(
        "enforceSchema", False).schema(RAW_SCHEMA).csv(filename)
    return raw.select(*[F.coalesce(F.col(name), F.lit("")).alias(name) for name in FIELDS])


def classify(raw):
    """Keep the raw values for quarantine; add typed columns to valid records."""
    typed = (raw.withColumn("typed_version", F.expr("try_cast(version as int)"))
             .withColumn("typed_amount", F.expr("try_cast(amount_cents as bigint)"))
             .withColumn("typed_time", F.try_to_timestamp("event_time", F.lit("yyyy-MM-dd'T'HH:mm:ss"))))
    checks = [
        (~F.col("transaction_id").rlike(EVENT_PATTERN), "INVALID_TRANSACTION_ID"),
        (~F.col("version").rlike(INT_PATTERN) | F.col("typed_version").isNull() |
         ~F.col("typed_version").between(1, MAX_VERSION), "INVALID_VERSION"),
        (~F.col("event_time").rlike(TS_PATTERN) | F.col("typed_time").isNull(), "INVALID_EVENT_TIME"),
        (~F.col("customer_id").rlike(EVENT_PATTERN), "INVALID_CUSTOMER_ID"),
        (~F.col("channel").isin(*CHANNELS), "INVALID_CHANNEL"),
        (~F.col("direction").isin("DEBIT", "CREDIT"), "INVALID_DIRECTION"),
        (~F.col("status").isin("POSTED", "DECLINED", "PENDING"), "INVALID_STATUS"),
        (F.col("currency") != "CHF", "INVALID_CURRENCY"),
        (~F.col("amount_cents").rlike(INT_PATTERN) | F.col("typed_amount").isNull() |
         ~F.col("typed_amount").between(1, MAX_CENTS), "INVALID_AMOUNT"),
    ]
    error = F.lit(None).cast("string")
    for condition, label in reversed(checks):
        error = F.when(F.coalesce(condition, F.lit(True)), F.lit(label)).otherwise(error)
    checked = typed.withColumn("reason", error)
    bad = checked.filter(F.col("reason").isNotNull()).select(*FIELDS, "reason")
    valid = checked.filter(F.col("reason").isNull()).select(
        *[F.col({"version": "typed_version", "amount_cents": "typed_amount",
                 "event_time": "typed_time"}.get(name, name)).alias(name) for name in FIELDS])
    return valid, bad


def assert_unique(df, keys, message):
    if df.groupBy(*keys).count().where("count > 1").limit(1).count():
        raise ValueError(message)


def clean_batch(raw):
    if raw.filter(~F.col("event_id").rlike(EVENT_PATTERN)).limit(1).count():
        raise ValueError("Missing or malformed event identity")
    unique = raw.dropDuplicates()
    assert_unique(unique, ["event_id"], "Conflicting event identity within batch")
    return unique


def latest(valid):
    order = Window.partitionBy("transaction_id").orderBy(F.desc("version"))
    return valid.withColumn("_rn", F.row_number().over(order)).where("_rn = 1").drop("_rn")


def gold_frames(silver):
    fact = silver.select("transaction_id", "customer_id", "channel", "direction",
                         "status", "currency", "amount_cents", "version",
                         F.to_date("event_time").alias("date_key"))
    dates = fact.select("date_key").distinct().select(
        "date_key", F.year("date_key").alias("year"), F.month("date_key").alias("month"))
    posted = F.col("status") == "POSTED"
    daily = fact.groupBy("date_key", "channel").agg(
        F.count("*").alias("transaction_count"),
        F.sum(F.when(posted, 1).otherwise(0)).alias("posted_count"),
        F.sum(F.when(F.col("status") == "DECLINED", 1).otherwise(0)).alias("declined_count"),
        *[F.sum(F.when(posted & (F.col("direction") == d),
                       F.col("amount_cents")).otherwise(0)).alias(f"posted_{d.lower()}_cents")
          for d in ("DEBIT", "CREDIT")])
    return {"fact_transactions": fact, "dim_customer": fact.select("customer_id").distinct(),
            "dim_channel": fact.select("channel").distinct(), "dim_date": dates, "daily_kpis": daily}


class Lake:
    """Use managed Delta tables: namespace is schema or catalog.schema."""
    def __init__(self, spark, namespace):
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)?", namespace):
            raise ValueError("Invalid namespace")
        self.spark, self.namespace = spark, namespace
        spark.sql(f"CREATE SCHEMA IF NOT EXISTS {namespace}")

    def name(self, item):
        return f"{self.namespace}.{item}"

    def exists(self, item):
        return self.spark.catalog.tableExists(self.name(item))

    def read(self, item):
        return self.spark.table(self.name(item))

    def overwrite(self, item, df):
        df.write.format("delta").mode("overwrite").saveAsTable(self.name(item))

    def merge(self, item, df, keys, newer=False):
        if not self.exists(item):
            # Single-writer guard above ensures this is initial table creation.
            df.write.format("delta").mode("append").saveAsTable(self.name(item))
            return
        predicate = " AND ".join(f"t.{key} = s.{key}" for key in keys)
        operation = DeltaTable.forName(self.spark, self.name(item)).alias("t").merge(df.alias("s"), predicate)
        if newer:
            operation = operation.whenMatchedUpdateAll(condition="s.version > t.version")
        operation.whenNotMatchedInsertAll().execute()


def bronze(lake, filename):
    batch = clean_batch(read_batch(lake.spark, filename))
    if lake.exists("bronze_events"):
        overlap = batch.alias("s").join(lake.read("bronze_events").alias("t"), "event_id")
        diff = F.lit(False)
        for col in FIELDS[1:]:
            diff = diff | ~F.col(f"s.{col}").eqNullSafe(F.col(f"t.{col}"))
        if overlap.filter(diff).limit(1).count():
            raise ValueError("Conflicting event identity across batches")
    # Check transaction revision uniqueness before accepting the batch. Invalid
    # events never compete with valid revisions.
    valid, _ = classify(batch)
    if lake.exists("bronze_events"):
        previous, _ = classify(lake.read("bronze_events"))
        valid = previous.unionByName(valid).dropDuplicates(["event_id"])
    assert_unique(valid, ["transaction_id", "version"], "Conflicting transaction revision")
    lake.merge("bronze_events", batch, ["event_id"])


def silver(lake, filename):
    # Read only this delivery's event IDs from Bronze; old events can safely
    # replay. A version comparison prevents stale events overwriting corrections.
    ids = read_batch(lake.spark, filename).select("event_id").distinct()
    raw = lake.read("bronze_events").join(ids, "event_id", "inner")
    valid, bad = classify(raw)
    lake.merge("quarantine", bad, ["event_id"])
    lake.merge("silver_valid_events", valid, ["event_id"])
    lake.merge("silver_transactions", latest(valid), ["transaction_id"], newer=True)


def gold(lake):
    silver_df = lake.read("silver_transactions")
    for name, frame in gold_frames(silver_df).items():
        lake.overwrite(name, frame)


def audit(lake, batch_id):
    bronze_count = lake.read("bronze_events").count()
    bad_count = lake.read("quarantine").count()
    valid_count = lake.read("silver_valid_events").count()
    silver_count = lake.read("silver_transactions").count()
    fact = lake.read("fact_transactions")
    assert_unique(fact, ["transaction_id"], "Duplicate fact transaction")
    if bronze_count != bad_count + valid_count or fact.count() != silver_count:
        raise RuntimeError("Event or fact reconciliation failure")
    if fact.join(lake.read("dim_customer"), "customer_id", "left_anti").limit(1).count():
        raise RuntimeError("Orphan customer key")
    if fact.join(lake.read("dim_date"), "date_key", "left_anti").limit(1).count():
        raise RuntimeError("Orphan date key")
    if fact.join(lake.read("dim_channel"), "channel", "left_anti").limit(1).count():
        raise RuntimeError("Orphan channel key")
    daily_count = lake.read("daily_kpis").agg(F.sum("transaction_count")).first()[0] or 0
    if daily_count != silver_count:
        raise RuntimeError("Daily count mismatch")
    metrics = {"batch_id": batch_id, "bronze_unique_events": bronze_count,
               "valid_events": valid_count, "quarantined_events": bad_count,
               "silver_transactions": silver_count, "superseded_valid_events": valid_count - silver_count}
    lake.merge("batch_audit", lake.spark.createDataFrame([metrics]), ["batch_id"])
    print(metrics)
    return metrics


def process(spark, namespace, filename, batch_id, stage="all"):
    spark.conf.set("spark.sql.session.timeZone", "UTC")
    lake = Lake(spark, namespace)
    if stage in ("bronze", "all"):
        bronze(lake, filename)
    if stage in ("silver", "all"):
        silver(lake, filename)
    if stage in ("gold", "all"):
        gold(lake)
    if stage in ("audit", "all"):
        return audit(lake, batch_id)


def local_spark(warehouse):
    from delta import configure_spark_with_delta_pip
    from pathlib import Path
    metastore = Path(warehouse).resolve().parent / "metastore_db"
    return configure_spark_with_delta_pip(
        SparkSession.builder.master("local[2]").appName("banking")
        .config("spark.sql.warehouse.dir", warehouse)
        .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
        .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")
        .config("spark.sql.shuffle.partitions", "4")
        .config("spark.hadoop.javax.jdo.option.ConnectionURL", f"jdbc:derby:;databaseName={metastore};create=true")
        .config("spark.driver.bindAddress", "127.0.0.1")
        .config("spark.ui.enabled", "false").enableHiveSupport()).getOrCreate()


if __name__ == "__main__":
    from pathlib import Path
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", default="data/landing")
    parser.add_argument("--warehouse", default="output/warehouse")
    parser.add_argument("--namespace", default="banking")
    args = parser.parse_args()
    paths = sorted(Path(args.data).glob("batch_*.csv"))
    if not paths:
        parser.error("No batch CSVs found")
    spark = local_spark(str(Path(args.warehouse).resolve()))
    try:
        for path in paths:
            process(spark, args.namespace, str(path.resolve()), path.stem)
    finally:
        spark.stop()
