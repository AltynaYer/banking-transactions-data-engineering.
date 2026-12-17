# Databricks notebook source
# COMMAND ----------
# Run once in an authorized Unity Catalog workspace (Serverless).
import re
dbutils.widgets.text("catalog", "")
catalog = dbutils.widgets.get("catalog").strip() or spark.sql(
    "SELECT current_catalog() AS catalog").first()["catalog"]
if catalog in ("hive_metastore", "system") or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", catalog):
    raise ValueError("Choose an existing writable Unity Catalog catalog in the catalog widget")
namespace = f"{catalog}.banking"
spark.sql(f"CREATE SCHEMA IF NOT EXISTS {namespace}")
spark.sql(f"CREATE VOLUME IF NOT EXISTS {namespace}.landing")
print("Namespace:", namespace)
print("Upload sealed CSV batches to:", f"/Volumes/{catalog}/banking/landing/")
print("Next: run databricks/run_stage.py with the namespace and each batch path.")
