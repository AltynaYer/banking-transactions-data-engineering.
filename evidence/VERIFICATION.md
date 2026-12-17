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
| Databricks | No connected workspace/credentials detected; no bundle deployment/run |
| GitHub | Repository published; both CI jobs passed in run 50025747923. |
| Power BI | DAX definitions, CSV source and static preview created; no Power BI app/compiled PBIX verification. |

## Evidence

- reference-run.json: actual cumulative report for both full deliveries.
- spark-parity.json: actual matched counters and number of KPI rows.
- test-summary.txt: observed pytest outcomes and Delta dependency error.
- Source data and full reference exports are delivered separately from tracked Git files
  in the full project archive. Sample batches and deterministic generator are tracked.

The non-Delta PySpark verification checks business transformation semantics, not Delta
transaction behavior. The PostgreSQL integration fixture uses 100 base transactions.
No production performance benchmark, cloud execution or BI validation is claimed.

## GitHub Actions verification (17 December 2026)

Both `tests` and `delta` jobs passed in [run 50025747923](https://github.com/AltynaYer/banking-transactions-data-engineering./actions/runs/50025747923). This verifies the local/CI Delta integration, not the Databricks workspace. Serverless deployment configuration was subsequently adapted; cloud execution remains pending.
