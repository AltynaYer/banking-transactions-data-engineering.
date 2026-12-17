# Databricks notebook source
# COMMAND ----------
from pathlib import Path
import sys

# Bundle places notebook under <bundle>/files/databricks.
sys.path.insert(0, str(Path.cwd().parent))
from banking.spark_pipeline import process

dbutils.widgets.text("namespace", "")
dbutils.widgets.text("batch_file", "")
dbutils.widgets.text("batch_id", "")
dbutils.widgets.text("stage", "all")

namespace = dbutils.widgets.get("namespace")
batch_file = dbutils.widgets.get("batch_file")
batch_id = dbutils.widgets.get("batch_id")
stage = dbutils.widgets.get("stage")
if not (namespace and batch_file and batch_id):
    raise ValueError("Supply namespace, batch_file and batch_id")
if stage not in ("bronze", "silver", "gold", "audit", "all"):
    raise ValueError("Invalid stage")
process(spark, namespace, batch_file, batch_id, stage)
