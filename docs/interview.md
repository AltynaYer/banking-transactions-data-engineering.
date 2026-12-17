# Technical interview preparation

## 90-second explanation

I built a portfolio prototype for processing synthetic CHF transaction events.
The generator creates transaction events, revisions, replayed deliveries and deliberately
invalid records. PostgreSQL stores immutable source batches; CSV exports act as the landing
contract. The Spark pipeline uses Delta tables to preserve raw events, quarantine malformed
events, and maintain the latest valid revision per transaction using a version-aware MERGE.
Gold provides a transaction fact, customer/channel/date dimensions and daily metrics.
I validated the transaction rules against a Python reference implementation and compared
the Spark aggregation with that reference. The project was deployed on Databricks Free Edition Serverless and the four-task workflow replay passed. Independent assertions confirmed 100,000 unique facts and unchanged counts. A Databricks dashboard visualizes the Gold metrics. The native Power BI model remains unverified.

## Questions

1. **Why Medallion?** Separate evidence (Bronze), trustworthy typed data (Silver) and
   consumer-oriented datasets (Gold). Keep rejected events visible.
2. **What is idempotency?** Delivering the same event twice leaves business table
   contents unchanged. Bronze insert-only MERGE on event_id; Silver updates only when the
   incoming version is higher. Gold rebuilds deterministically. This is content idempotency,
   not a promise of exactly-once orchestration or stable Delta file histories.
3. **How does incremental loading work?** Process sealed batches explicitly. Merge only
   the submitted delivery's event IDs into the raw and valid event tables. Silver compares
   versions. Historical validation currently scans Bronze; optimize that as volumes grow.
4. **How do late events work?** Arrival order and transaction date differ. Version 2
   may arrive before version 1; the latest valid revision survives regardless of order.
5. **What if the job fails after Bronze?** Retry from the same immutable batch. Bronze
   matches existing keys; Silver reads the submitted batch's event IDs from Bronze.
   Finish the current run before ingesting another. Audit verifies reconciliations.
6. **Why Spark?** Distributed transforms, SQL expressions, window functions and joins;
   this dataset is intentionally small enough for local execution, so Python could handle
   it too. Cluster cost is not justified by 100k rows alone.
7. **Why Delta?** ACID semantics per table, MERGE and transaction history. GitHub Actions Delta integration passed, and the Databricks serverless run verified Delta processing. The local Maven resolution failure remains documented.
8. **Why integer cents?** Avoid binary floating-point error. CHF-only avoids false FX
   conversion. Positive cents plus direction permits explicit debit/credit aggregates.
9. **Why a star schema?** Consistent one-transaction grain with distinct dimension keys;
   BI filters flow from dimensions to facts, reducing ambiguous joins.
10. **What tests exist?** Determinism, data contract, duplicate replay, stale revision,
    key conflicts, reconciliation, dimensions and financial sums; Spark-vs-reference
    comparison and PostgreSQL/Delta integration tests.
11. **How would you scale?** Eliminate repeated historical scan with targeted keys;
    partition or cluster based on measured workload, use incremental aggregate updates,
    monitor lag, introduce durable checkpoint/manifest, and validate access controls.
12. **What would you improve?** Transactional publication of a Gold snapshot, alerting,
    signed source manifests, change-data capture, secrets management, retention and CI
    deployment to a staging workspace. No production or fraud-detection claim.

## Hands-on exercises before adding to CV

- Regenerate a 100-row dataset and trace the first transaction across both deliveries.
- Explain why version 2 survives a replay of version 1; modify a test to prove it.
- Change a currency to EUR and predict the quarantine reason.
- Run the tests independently; deploy the job and capture screenshots of successful runs.
- Create the Power BI relationships, reconcile posted CHF totals with SQL, and explain
  the limitations in your own words.
- Be transparent about AI assistance and only claim skills you can demonstrate.

## CV wording after personal review and local execution

**Banking Transactions Data Engineering — Portfolio Project (Python, SQL, PySpark, Delta Lake)**
- Designed a batch Medallion pipeline for 100k synthetic transaction IDs with event-level
  deduplication, version-aware incremental upserts and data-quality quarantine.
- Modelled transaction facts and dimensions, reconciled key counts and monetary KPIs,
  and implemented automated Python and PySpark tests.
- Validated PostgreSQL source ingestion and a four-stage Databricks Serverless Workflow; verified idempotent replay and built a Gold-layer Databricks SQL dashboard.

Use these bullets only after reviewing the code and reproducing key checks yourself. Be transparent about AI assistance; do not claim production deployment or native Power BI verification.
