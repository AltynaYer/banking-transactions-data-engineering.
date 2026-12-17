# Architecture & operating model

```mermaid
flowchart LR
    A[Python synthetic generator] --> B[(PostgreSQL source)]
    B --> C[Sealed batch CSV / UC Volume]
    C --> D[(Bronze: unique raw events)]
    D --> E[(Silver: valid events)]
    D --> Q[(Quarantine)]
    E --> F[(Silver: latest transaction)]
    F --> G[(Gold: facts and dimensions)]
    G --> H[Power BI / SQL warehouse]
    Q --> I[Batch audit]
    G --> I
```

## Design decisions

* **Grain:** event_id identifies an immutable event; transaction_id identifies a
  business transaction; version increments on corrections. Raw transport can repeat
  the same event; a version arriving late may be newer or older than the current state.
* **Source:** PostgreSQL records a batch ID, SHA-256 and count. Exports are atomic file
  renames on the local filesystem. Upload a sealed export to the volume without modifying it.
  Delivery row sequence is not an ingestion watermark.
* **Incremental ingestion:** choose the next immutable batch explicitly. Merge new event
  IDs into Bronze and valid event history, using matching IDs to read this batch back
  from Bronze. Update the Silver snapshot only for a strictly greater revision.
* **Quality:** deterministic rejection reason for malformed rows. Blank event IDs and
  conflicting identities/revisions fail the job because replay would otherwise be ambiguous.
  Bronze source identity conflicts are checked before merging. Classification of historical
  Bronze is a deliberate small-scale scan to check revision uniqueness; optimize at scale
  with an indexed/partitioned revision registry or a keyed validation join.
* **Gold:** latest transaction facts, customer/channel/date dimensions, daily KPI aggregate.
  Dimensions use stable natural keys; no PII or slowly changing personal attributes.
  Gold is rebuilt on every successful batch; it is not incrementally partitioned.
* **Monitoring:** audit reconciles distinct Bronze = valid history + quarantine, Silver =
  fact and daily transactions, verifies foreign keys and records cumulative counts.
  Audit row is insert-once per supplied batch ID. Replaying a completed old batch after
  later batches returns current cumulative metrics but does not rewrite its historical audit.
* **Recovery:** single writer; run stages in order and finish/retry the current batch
  before accepting a new one. Each Delta merge is atomic at table level; the entire
  pipeline is not a multi-table transaction. Gold tables can be briefly inconsistent
  during rebuild. Refresh BI only after successful audit. For production use versioned
  publication/manifest or a serving snapshot, access policies, alerting and lineage.
* **Money:** only CHF; positive integer cents for exact storage, direction separate.
  Posted debit/credit measures exclude pending/declined. Not an accounting ledger,
  fraud scoring system, or bank balance calculation.
