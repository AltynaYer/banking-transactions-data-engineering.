# Databricks notebook source
# COMMAND ----------
from pathlib import Path
import sys

dbutils.widgets.text("repo_root", "")
dbutils.widgets.text("namespace", "")
dbutils.widgets.text("batch_file", "")
dbutils.widgets.text("batch_id", "")
dbutils.widgets.text("stage", "all")

repo_root = dbutils.widgets.get("repo_root")
if not repo_root:
    # Convenience for interactive Git-folder notebooks. Serverless tasks should
    # set repo_root explicitly to their absolute Workspace folder.
    candidate = Path.cwd().parent
    if (candidate / "banking" / "spark_pipeline.py").is_file():
        repo_root = str(candidate)
    else:
        raise ValueError("Set repo_root to the absolute /Workspace/... project folder")
if not (Path(repo_root) / "banking" / "spark_pipeline.py").is_file():
    raise ValueError("repo_root does not contain banking/spark_pipeline.py")
sys.path.insert(0, repo_root)

from banking.spark_pipeline import process

namespace = dbutils.widgets.get("namespace")
batch_file = dbutils.widgets.get("batch_file")
batch_id = dbutils.widgets.get("batch_id")
stage = dbutils.widgets.get("stage")
if not (namespace and batch_file and batch_id):
    raise ValueError("Supply namespace, batch_file and batch_id")
if stage not in ("bronze", "silver", "gold", "audit", "all"):
    raise ValueError("Invalid stage")
process(spark, namespace, batch_file, batch_id, stage)
