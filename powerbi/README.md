# Power BI report setup

Use Power BI Desktop on Windows. The project does not contain a compiled PBIX or claim
that the report was opened in Power BI. The CSV exports and DAX measure definitions
are supplied so the report can be assembled reproducibly.

## Data connection
1. Offline: run the reference pipeline; import the four files
   `fact_transactions.csv`, `dim_date.csv`, `dim_customer.csv`, and
   `dim_channel.csv` from `output/reference`. These are reference-engine results.
2. Cloud: use Get Data → Databricks, enter your SQL warehouse hostname and HTTP path,
   authenticate, and choose the equivalent four Gold tables after the audit task passes.
3. Set date_key to Date; amount_cents and version to Whole Number; all IDs, currency,
   channel, direction and status to Text. Ensure fact date_key also uses Date.
4. Disable automatic relationships if needed; create single-direction one-to-many
   relationships from each unique dimension key to the matching fact key:
   dim_date[date_key], dim_customer[customer_id], dim_channel[channel].
5. Mark dim_date as a date table only after confirming a continuous date range.
   For the full synthetic dataset every day is observed; for small samples use a
   continuous calendar table generated with CALENDAR(MIN(...),MAX(...)).
6. Add measures from `measures.dax` individually. Format CHF measures as CHF,
   two decimals; Decline Rate as percentage. Do not sum raw cents on visuals.

## Report layout
- Overview: cards for Transactions, Posted Debit CHF, Posted Credit CHF, Decline Rate.
- Daily volumes: date axis and posted debit / credit CHF lines.
- Channel performance: bar chart of Transactions by dim_channel[channel], status legend.
- Risk/operations: declines by channel, decline rate; date and channel slicers.
- A separate quality page can import quarantine and batch_audit and show counts by
  reason; these tables are a separate event grain, so do not join them directly to facts.

The static `preview.png` demonstrates the reference output, not a Power BI screenshot. A separate Databricks SQL dashboard was created and rendered from the Gold `daily_kpis` table; this does not constitute a native Power BI report.
