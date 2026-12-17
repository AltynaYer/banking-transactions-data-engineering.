-- Execute in Databricks SQL after USE CATALOG / USE SCHEMA.
SELECT date_key, channel, transaction_count, posted_count, declined_count,
       posted_debit_cents / 100.0 AS posted_debit_chf,
       posted_credit_cents / 100.0 AS posted_credit_chf
FROM daily_kpis
ORDER BY date_key, channel;

SELECT status, COUNT(*) AS transactions, SUM(amount_cents) / 100.0 AS attempted_chf
FROM fact_transactions
GROUP BY status
ORDER BY transactions DESC;

SELECT reason, COUNT(*) AS rejected_events FROM quarantine GROUP BY reason;
SELECT * FROM batch_audit ORDER BY batch_id;

-- Expected zero rows: neither duplicate transactions nor orphan dim keys.
SELECT transaction_id, COUNT(*) AS copies
FROM fact_transactions GROUP BY transaction_id HAVING COUNT(*) > 1;
SELECT f.transaction_id
FROM fact_transactions f LEFT ANTI JOIN dim_customer d ON f.customer_id = d.customer_id;
