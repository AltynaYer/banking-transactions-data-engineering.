# Verification report — 17 December 2026

| Stage | Actual result |
|---|---|
| Python reference + PySpark unit/parity suite | 17 passed (16 contract/reference tests + 1 Spark parity test) |
| PostgreSQL integration | 1 passed, using a disposable PostgreSQL 16.2 instance; 103 rows preserved, re-load and export idempotent, changed sealed input rejected |
| Full Python reference | 100,400 delivered rows; 100,300 unique events; 100 invalid; 200 superseded; 100,000 current transactions |
| Full PySpark non-Delta transformation parity | All five event/fact counts matched reference; all 360 daily KPI rows matched, including integer money totals |
| Delta integration | Attempted; failed to resolve the Delta Spark 4.0.0 JVM artifact from Maven/Spark Packages. No Delta MERGE execution verified. |
| YAML syntax | All three YAML files parsed using PyYAML; deployment schema not validated |
| Python syntax | compileall passed |
| Databricks | No connected workspace/credentials detected; no bundle deployment/run |
| GitHub | Authenticated connector confirmed account AltynaYer; no new remote repository created. CI is authored but not run. |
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
