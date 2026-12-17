# Databricks deployment runbook

Status: configuration supplied; workspace deployment and execution not yet verified.

1. Use an existing workspace with Unity Catalog and compatible compute (Spark 3.5+
   `try_to_timestamp` support, Delta included; confirm package compatibility on your
   runtime). Create a schema and a volume in an authorized catalog, e.g.
   `main.banking` and `main.banking.landing`. Ensure the job identity may use
   catalog/schema, read volume and create/modify tables.
2. Generate source batches, load/export with PostgreSQL, and upload the two CSV files
   into `/Volumes/main/banking/landing/`. Do not overwrite a sealed batch.
3. Install the Databricks CLI using official instructions, authenticate to your workspace
   through OAuth, and configure variables. Do not commit credentials.
4. From repo root:
   ```bash
   export BUNDLE_VAR_namespace=main.banking
   export BUNDLE_VAR_cluster_id=<existing-compatible-cluster-id>
   databricks bundle validate
   databricks bundle deploy
   databricks bundle run banking --params batch_file=/Volumes/main/banking/landing/batch_0001.csv,batch_id=batch_0001
   databricks bundle run banking --params batch_file=/Volumes/main/banking/landing/batch_0002.csv,batch_id=batch_0002
   # Verify repeat of second batch leaves counts unchanged.
   databricks bundle run banking --params batch_file=/Volumes/main/banking/landing/batch_0002.csv,batch_id=batch_0002
   ```
5. Verify four task states (Bronze → Silver → Gold → Audit). Query the audit, quarantine,
   and Gold tables using `sql/analytics.sql`. Match expected full dataset counts in README.
6. Only after audit success, refresh Power BI. Do not claim cloud deployment until these
   runs and results are recorded.

This template targets existing compute and may need adjustment for a serverless-only
workspace (including Free Edition restrictions). The notebook can also be run manually
from a cloned Git folder by selecting the correct namespace and parameters. Check the
working directory/import path on the chosen runtime. No cloud resources have been created
or charges incurred as part of the local build.

References:
- https://docs.databricks.com/aws/en/dev-tools/bundles/job-task-types
- https://docs.databricks.com/aws/en/dev-tools/bundles/job-parameters
- https://learn.microsoft.com/power-query/connectors/databricks
