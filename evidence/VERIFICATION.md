# Verification report — 17 December 2026

| Stage | Actual result |
|---|---|
| Python reference + PySpark unit/parity suite | 17 passed (16 contract/reference tests + 1 Spark parity test) |
| PostgreSQL integration | 1 passed, using a disposable PostgreSQL 16.2 instance; 103 rows preserved, re-load and export idempotent, changed sealed input rejected |
| Full Python reference | 100,400 delivered rows; 100,300 unique events; 100 invalid; 200 superseded; 100,000 current transactions |
| Full PySpark non-Delta transformation parity | All five event/fact counts matched reference; all 360 daily KPI rows matched, including integer money totals |
| Delta integration | Local attempt was blocked by Maven resolution; subsequent GitHub Actions Delta integration passed. |
| YAML syntax | All three YAML files parsed using PyYAML; deployment schema not validated |
| Python syntax | compileall passed |
| Databricks | Free Edition serverless deployment succeeded. Both full batches processed, four-task Workflow replay succeeded, independent post-replay assertions passed. |
| GitHub | Repository published; both CI jobs passed in run 50025747923. |
| Databricks SQL dashboard | Gold `daily_kpis` dataset queried and dashboard rendered: four KPI counters, three charts. Saved draft; no public sharing changed. |
| Power BI | DAX definitions, CSV source and static preview created; no Power BI app/compiled PBIX verification. |

## Evidence

- reference-run.json: actual cumulative report for both full deliveries.
- spark-parity.json: actual matched counters and number of KPI rows.
- test-summary.txt: observed pytest outcomes and Delta dependency error.
- Source data and full reference exports are delivered separately from tracked Git files
  in the full project archive. Sample batches and deterministic generator are tracked.

The non-Delta PySpark verification checks business transformation semantics, not Delta
transaction behavior. The PostgreSQL integration fixture uses 100 base transactions.
No production performance benchmark or native Power BI validation is claimed. Cloud processing and a Databricks SQL dashboard were verified.

## GitHub Actions verification (17 December 2026)

Both `tests` and `delta` jobs passed in [run 50025747923](https://github.com/AltynaYer/banking-transactions-data-engineering./actions/runs/50025747923). This verifies the local/CI Delta integration, not the Databricks workspace. Serverless deployment configuration was subsequently adapted and verified in Databricks as described below.

## Databricks Free Edition execution (17 December 2026)

Deployment: dev target, Serverless, Unity Catalog namespace `workspace.banking`.
Two CSVs (80,000 and 20,400 delivery rows) were exported through PostgreSQL and uploaded to the landing volume. Upload to the workspace was manual, not an automated JDBC connection.

| Metric | After batch 1 | After batch 2 | After batch 2 replay |
|---|---:|---:|---:|
| Bronze unique events | 80000 | 100300 | 100300 |
| Silver valid events | 80000 | 100200 | 100200 |
| Quarantine | 0 | 100 | 100 |
| Silver current transactions | 80000 | 100000 | 100000 |
| Superseded valid versions | 0 | 200 | 200 (derived) |
| Gold facts | 80000 | 100000 | 100000 |

Workflow replay: run ID `780210952092488`, completed successfully in 1m 26s. Bronze, Silver, Gold and Audit succeeded. The audit checks duplicate facts, dimension referential integrity, event reconciliation and daily totals. A subsequent read-only notebook cell finished in 18 seconds and printed:

```text
bronze_events: 100300
silver_valid_events: 100200
quarantine: 100
silver_transactions: 100000
fact_transactions: 100000
batch_audit: 2
PASS: post-replay row counts, unique fact keys and daily reconciliation
```

This demonstrates count-level replay idempotency (the same second batch did not add rows), not an independent byte-for-byte comparison of every table. The Delta integration test covers content-level replay on its test fixture.

Dashboard values observed in Databricks: 100K total, 90K posted, 4.94K declined, CHF 224.96M posted turnover (rounded display); three charts rendered, sourced from Gold. The native Power BI app was not available and a PBIX was not validated.
