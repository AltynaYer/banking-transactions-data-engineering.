# Databricks deployment runbook

Status: successfully deployed to Databricks Free Edition Serverless using `workspace.banking`. Both full batches processed manually, four-task Workflow replay of batch 2 succeeded, and independent post-replay assertions passed. The commands below are a reproducible alternative; the CLI itself was not executed for the cloud deployment.

1. Use an existing workspace with Unity Catalog and Serverless compute. The Free Edition is suitable for this personal portfolio. Confirm runtime compatibility. Run `databricks/setup_free.py` once or create a schema and a volume in an authorized catalog, e.g.
   `main.banking` and `main.banking.landing`. Ensure the job identity may use
   catalog/schema, read volume and create/modify tables.
2. Generate source batches, load/export with PostgreSQL, and upload the two CSV files
   into `/Volumes/main/banking/landing/`. Do not overwrite a sealed batch.
3. Install the Databricks CLI using official instructions, authenticate to your workspace
   through OAuth, and configure variables. Do not commit credentials.
4. From repo root:
   ```bash
   export BUNDLE_VAR_namespace=main.banking
   databricks bundle validate
   databricks bundle deploy
   databricks bundle run banking --params batch_file=/Volumes/main/banking/landing/batch_0001.csv,batch_id=batch_0001
   databricks bundle run banking --params batch_file=/Volumes/main/banking/landing/batch_0002.csv,batch_id=batch_0002
   # Verify repeat of second batch leaves counts unchanged.
   databricks bundle run banking --params batch_file=/Volumes/main/banking/landing/batch_0002.csv,batch_id=batch_0002
   ```
5. Verify four task states (Bronze → Silver → Gold → Audit). Query the audit, quarantine,
   and Gold tables using `sql/analytics.sql`. Match expected full dataset counts in README.
6. Run `databricks/verify_replay.py` after the replay of the full seeded dataset. Only after audit success, refresh the Databricks dashboard or Power BI.

This template requests serverless notebook tasks without a cluster ID. For Free Edition,
create a Git folder from this repository first. In the Git folder, open setup_free.py,
choose a writable catalog, and run it. Upload the two sealed CSV files from your local PostgreSQL export. The generated
CSV files in the archive can be used for a smoke test if PostgreSQL is unavailable;
that run does not verify PostgreSQL-to-cloud transport. For a manual smoke test, open run_stage.py,
set repo_root to the absolute /Workspace/... Git-folder path, namespace to the schema,
batch_file to the Volume CSV path, batch_id to the batch name and stage to all. Run the
first batch, then the second, then repeat the second. For orchestration, create a job
with four sequential serverless notebook tasks or deploy the bundle. Free Edition execution was verified with the default `workspace.banking` namespace; no paid cluster was provisioned. For another workspace, override the namespace variable. If using the Workspace bundle editor, deploy the `dev` target and run the job with the same batch parameters.

References:
- https://docs.databricks.com/aws/en/dev-tools/bundles/job-task-types
- https://docs.databricks.com/aws/en/dev-tools/bundles/job-parameters
- https://learn.microsoft.com/power-query/connectors/databricks
