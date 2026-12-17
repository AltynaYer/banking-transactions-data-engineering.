# Data dictionary

| Column | Bronze type | Silver type | Meaning / constraints |
|---|---|---|---|
| event_id | string | string | immutable source event key; nonblank alphanumeric, underscore, dash |
| transaction_id | string | string | business transaction key |
| version | string | int | positive revision number |
| event_time | string | timestamp | UTC; second precision; used as transaction date |
| customer_id | string | string | synthetic customer key |
| channel | string | string | CARD, ATM, TRANSFER, DIRECT_DEBIT |
| direction | string | string | DEBIT or CREDIT |
| status | string | string | POSTED, DECLINED, PENDING |
| currency | string | string | CHF only |
| amount_cents | string | bigint | positive cents, maximum 100,000,000,000 |

## Tables and grain

| Table | Grain | Key |
|---|---|---|
| bronze_events | unique raw event | event_id |
| quarantine | rejected event | event_id |
| silver_valid_events | valid revision | event_id; unique transaction_id + version |
| silver_transactions | latest valid revision | transaction_id |
| fact_transactions | one current transaction | transaction_id |
| dim_customer | one synthetic customer | customer_id |
| dim_channel | one observed channel | channel |
| dim_date | one observed calendar date | date_key |
| daily_kpis | one observed day/channel | date_key + channel |
| batch_audit | one completed delivery | batch_id |

A corrected transaction keeps the same transaction_id but gets a new event_id and higher
version. Quarantined revisions do not supersede a valid transaction.
