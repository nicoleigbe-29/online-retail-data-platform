# Data Quality Report

How each problem was **found**, how it is **handled**, and **where** in the code that happens.

> **Before you submit:** the "Rows affected" column below holds counts from the **local test copy** of
> the source (`tests/mock_source/`). Run `python src/explore.py` against the real Supabase source. It
> writes every count to [`source_profile.md`](source_profile.md). Then copy the real numbers here, delete
> rows for problems the real data does not have, and add any new ones it shows.

## How problems were found

1. `python src/explore.py` profiles every source table: row counts, nulls and distinct values per
   column, min/max, every distinct value of low-cardinality text columns, and 30 targeted checks
   (duplicates, orphans, invalid numbers). Output: `docs/source_profile.md`.
2. dbt tests (`python src/run_dbt.py test`) keep checking the cleaned data on every run.

## Problems and how they are handled

| # | Table | Problem | Rows affected (test data) | Handling | Where |
|---|---|---|---|---|---|
| 1 | customers | Same person registered twice (same email, different `customer_id`) | 10 | Both ids kept (orders point to both). `master_customer_id` = oldest id with that email; LTV and new/returning are counted per master id | `stg_customers` |
| 2 | customers | Email with upper case or surrounding spaces | 18 | `lower(trim(email))`; this also exposed more of problem 1 | `stg_customers` |
| 3 | customers | Missing email | 15 | Kept; the customer is its own master id | `stg_customers` |
| 5 | customers | Phone number  | 12 | kept; phone stays NULL (not guessed ). Other phones are stripped to digits and ' + ' |   'stg_customers' |
| 15 | orders | Status in many spellings (`Delivered`, `DELIVERED`, `delivered `) |137 | Mapped to one set: pending, processing, shipped, delivered, cancelled, returned; anything else → `unknown` (visible, never silently dropped). Checked by an `accepted_values` test | `stg_orders` |
| 17 | orders | `total_amount` negative | 1 | Set to NULL | `stg_orders` |
| 18 | orders | `total_amount` ≠ sum of its lines | 7 | Not used for revenue; a dbt **warning** test lists these orders on every run | `assert_order_totals_reconcile` |
| 19 | order_items | Quantity 0 or negative | 5 | `is_valid = false`; kept in `stg_order_items` for audit, **excluded** from the fact | `stg_order_items` |
| 25 | payments | Same `transaction_ref` inserted twice | 6 | First `payment_id` kept; the rest flagged `is_duplicate` and excluded from `fact_payments` | `stg_payments` |

 
| 27 | all | Rows could have NULL `updated_at` | 0 | The incremental loader uses `coalesce(updated_at, created_at)` so such rows are not skipped forever | `src/extract.py` |  
| 28 | orders | Orders date in the future | 6  | Flagged  'is_future_dated'  |  'stg_orders'  |
| 29 | orders | Order  with no line items | 15 | Not in the fact table    | 'fact_order_items'   |
| 30 | products |  Missing cost price |  5  | Left NULL | 'stg_products'  |
| 31 | payments |  Missing transaction ref   | 85 |  Kept; not checked for duplicates |  'stg_payments'  |
| 32 | payments |  Missing paid date | 302   | Expected for pending and faid    | 'stg_payments'   |

## Pipeline-level protections

| Risk | Protection |
|---|---|
| Duplicate rows on re-run | Staging has the source primary key; loads use `INSERT … ON CONFLICT DO UPDATE`. A re-run updates 0 rows |
| Same key twice in a staging table | Every `stg_*` model keeps only the latest row per key (`DISTINCT ON`) |
| Half-loaded table after a crash | Each table loads in one warehouse transaction, with its watermark; a failure rolls both back |
| Late-committing source rows | Each incremental read starts 10 minutes before the watermark (safe because loads are upserts) |
| Source schema drift | The loader warns about new or missing source columns instead of crashing |
| Rows deleted in the source | **Not handled**: cursor-based loading cannot see deletes (CDC is out of scope). A periodic `--full-refresh` would catch them |
