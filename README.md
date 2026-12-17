# Banking Transactions | Data Engineering

An end-to-end portfolio prototype for synthetic CHF transaction events. It demonstrates
a sealed batch source, incremental Spark/Delta processing, quality quarantine, versioned
transaction snapshots and a dimensional analytics layer.

**Verification status:** PostgreSQL round-trip and Python/PySpark checks passed locally.
Both GitHub Actions jobs passed (including Delta integration). The pipeline was deployed to Databricks Free Edition Serverless, both full batches processed, and a four-task Workflow replay succeeded. Post-replay assertions confirmed unchanged event/fact counts, unique fact keys and reconciled daily KPIs. A Databricks SQL dashboard was built and viewed with Gold data. Native Power BI execution remains unverified.
See [verification](evidence/VERIFICATION.md) for the exact test scope.

## Architecture

```mermaid
flowchart LR
    A[Python generator] --> B[(PostgreSQL)]
    B --> C[Sealed CSV batches]
    subgraph Databricks / Delta Lake
        C --> D[(Bronze events)]
        D --> E[(Silver valid events)]
        D --> Q[(Quarantine)]
        E --> S[(Silver current transactions)]
        S --> G[(Gold star schema)]
        G --> M[Audit]
        Q --> M
    end
    G --> P[Databricks SQL dashboard]
    G -.-> R[Power BI model template]
```

The source uses batch IDs and immutable event identities rather than event-time watermarks.
Silver retains the latest valid version of each transaction, even when changes arrive out of order.
See [architecture and limitations](docs/architecture.md) and [data dictionary](docs/data_dictionary.md).

## Dataset and reference output

Generated deterministically using seed 42: 100,000 transaction IDs, all synthetic, two batches,
200 corrections, 100 deliberate invalid events and 100 replayed events.

| Metric | After batch 1 | After batch 2 |
|---|---:|---:|
| Incoming rows in this delivery | 80,000 | 20,400 |
| Unique raw events | 80,000 | 100,300 |
| Valid events | 80,000 | 100,200 |
| Quarantined events | 0 | 100 |
| Current transactions | 80,000 | 100,000 |
| Superseded valid versions | 0 | 200 |

The counts above were produced by the executed Python reference engine and independently confirmed in Databricks. The pipeline
does not treat rejected transactions, duplicate deliveries, and valid corrections as the same thing.
No personal or bank customer data was used.

## Quick start

Python 3.12, Java 17 or 21, Git, Docker (optional for local PostgreSQL).
Maven access is required to download the Delta JVM dependencies.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m banking.generate --rows 100000
python -m banking.reference
SPARK_LOCAL_IP=127.0.0.1 python -m pytest -q -m 'not delta and not postgres'
SPARK_LOCAL_IP=127.0.0.1 python -m banking.verify_spark
```

The reference engine writes CSV files and quality metrics to output/reference. It is
an executable correctness oracle and offline BI data source, separate from Spark/Delta.

### PostgreSQL source

```bash
docker compose up -d --wait
export BANKING_DSN='postgresql://banking:banking_local_only@localhost:5432/banking'
python -m banking.postgres init
python -m banking.postgres load
python -m banking.postgres export
TEST_BANKING_DSN="$BANKING_DSN" python -m pytest -q tests/test_postgres.py
```

The Docker password is for disposable local development only. Source batch checksum
prevents changing an already sealed input. No credentials are required for the generator.

### Delta Lake (local) and Databricks

```bash
SPARK_LOCAL_IP=127.0.0.1 python -m banking.spark_pipeline --data data/landing
SPARK_LOCAL_IP=127.0.0.1 RUN_DELTA_TESTS=1 python -m pytest -q tests/test_delta.py
```

The local pipeline uses managed Delta tables and an embedded metastore. Follow the
[Databricks deployment runbook](docs/databricks_deployment.md) to deploy the four-task job
and verify batch replay in an authorized workspace. The supplied bundle targets Serverless compute and requires the authorized catalog/schema.

### Databricks execution evidence

- Full batches: 80,000 + 20,400 deliveries, 100,000 current transactions, 100 quarantined events, 200 superseded versions and 100 duplicate deliveries.
- Serverless Workflow: Bronze → Silver → Gold → Audit; all four tasks succeeded on the second-batch replay (run ID `780210952092488`, 1m 26s).
- Independent post-replay assertion cell passed: 100,300 Bronze events, 100,200 valid events, 100 quarantine rows, 100,000 Silver and Gold fact rows, two audit rows, 100,000 unique fact keys, 100,000 reconciled daily count.
- Databricks dashboard **Banking Transactions | Data Quality & KPIs**: four KPI cards and three charts, sourced from `daily_kpis`.

![Databricks SQL dashboard, captured from the executed Gold dataset](evidence/databricks-dashboard-overview.jpg)

[Daily trend screenshot](evidence/databricks-dashboard-trend.jpg) · [Dashboard reproduction guide](docs/databricks_dashboard.md)

See the [cloud verification record](evidence/VERIFICATION.md) and the reusable [post-replay verification notebook](databricks/verify_replay.py).

### Analytics

The Gold schema includes one fact per current transaction, date/customer/channel dimensions,
and daily channel KPIs. [SQL](sql/analytics.sql) and [Power BI setup](powerbi/README.md)
include DAX, relationships and report layout.

![Static dashboard preview generated from reference output](powerbi/preview.png)

Preview is generated with matplotlib from verified reference CSVs, not a Power BI screenshot.
To regenerate it, install pandas and matplotlib and execute
`python powerbi/preview.py`. The PBIX itself has not been built or validated.

## Repository layout

| Path | Purpose |
|---|---|
| banking/ | generator, source adapter, reference oracle, Spark/Delta transforms |
| sql/ | PostgreSQL DDL and analytics checks |
| tests/ | contract, replay, Spark parity, source and Delta integration |
| databricks.yml, databricks/ | job definition and notebook task |
| .github/workflows/ | CI jobs for Spark/PostgreSQL and Delta |
| data/sample/ | committed 100-transaction sample; regenerate full input locally |
| powerbi/ | DAX definitions, model instructions and reference preview |
| docs/ | architecture, data contract, deployment and interview guide |
| evidence/ | observed test scope and results |

## Operational boundary

Single writer; immutable batches; no production PII. Gold rebuilds after each delivery and
is not atomically published across multiple tables. Process the next batch only after the
current one finishes, and refresh BI after audit. This is a portfolio prototype with
documented scope and limitations, not a production banking platform.
