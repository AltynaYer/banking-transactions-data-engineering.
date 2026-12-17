# Databricks notebook source
# Read-only verification for the full default seeded dataset after batch 2 replay.
from pyspark.sql import functions as F
import re

dbutils.widgets.text("namespace", "workspace.banking")
ns = dbutils.widgets.get("namespace")
if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*\.[A-Za-z_][A-Za-z0-9_]*", ns):
    raise ValueError("Use catalog.schema")
expected = {"bronze_events": 100300, "silver_valid_events": 100200,
            "quarantine": 100, "silver_transactions": 100000,
            "fact_transactions": 100000, "batch_audit": 2}
for table, target in expected.items():
    actual = spark.table(f"{ns}.{table}").count()
    print(f"{table}: {actual}")
    assert actual == target, (table, actual, target)
assert spark.table(f"{ns}.fact_transactions").select("transaction_id").distinct().count() == 100000
assert spark.table(f"{ns}.daily_kpis").agg(F.sum("transaction_count")).first()[0] == 100000
print("PASS: post-replay row counts, unique fact keys and daily reconciliation")
display(spark.table(f"{ns}.batch_audit").orderBy("batch_id"))
