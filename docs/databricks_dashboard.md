# Databricks SQL dashboard

Observed in Free Edition on 17 December 2026. The dashboard is a saved draft titled Banking Transactions | Data Quality & KPIs. Its data comes from Gold `workspace.banking.daily_kpis`, after the audit passes.

## Reproduce

Create a Databricks dashboard and a dataset with the query below. This guide describes the observed chart configuration; it is not an exported dashboard definition.

```sql
SELECT *,
       posted_debit_cents / 100.0 AS posted_debit_chf,
       posted_credit_cents / 100.0 AS posted_credit_chf,
       (posted_debit_cents + posted_credit_cents) / 100.0 AS posted_turnover_chf
FROM workspace.banking.daily_kpis
```

Use four counters: SUM(transaction_count), SUM(posted_count), SUM(declined_count), SUM(posted_turnover_chf). Use a grouped bar chart by channel for SUM(posted_count) and SUM(declined_count); a daily line chart by date_key for the summed posted debit and credit CHF; and a stacked daily bar chart for SUM(transaction_count) with channel color. The dashboard grain is one date/channel pair; it describes synthetic transaction activity, not fraud or account balances.

## Captured evidence

![KPI counters and trends](../evidence/databricks-dashboard-overview.jpg)

![Daily channel volume](../evidence/databricks-dashboard-trend.jpg)

No public sharing was enabled. This is a Databricks dashboard; the Power BI instructions are separate.
