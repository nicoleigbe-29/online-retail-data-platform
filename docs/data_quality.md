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
| 1 | customers | Same person registered twice (same email, different `customer_id`) | 60 | Both ids kept (orders point to both). `master_customer_id` = oldest id with that email; LTV and new/returning are counted per master id | `stg_customers` |
| 2 | customers | Email with upper case or surrounding spaces | 185 | `lower(trim(email))`; this also exposed more of problem 1 | `stg_customers` |
| 3 | customers | Missing email | 37 | Kept; the customer is its own master id | `stg_customers` |
| 4 | customers | Missing first or last name; names in inconsistent case | 32 | Trimmed, `initcap`; empty → NULL; `full_name` built from what exists | `stg_customers` |
| 5 | customers | Phone numbers in mixed formats (`+234…`, `0…`, `234-…`) | many | Spaces, dashes and brackets stripped; the country code is not guessed | `stg_customers` |
| 6 | addresses | City in mixed case / padded (`" LAGOS "`, `lagos`) | 465 | `initcap` + trim + collapse spaces → one spelling | `stg_addresses` |
| 7 | addresses | State written several ways (`EDO`, `edo`, `Edo State`) | many | " State" suffix removed, case standardised, mapped through the `state_region` seed to one canonical name + region | `stg_addresses`, seed |
| 8 | addresses | Country as name or code (`Nigeria`, `nigeria`, `NG`, `NGA`) | many | Codes mapped to names, case standardised | `stg_addresses` |
| 9 | addresses | Missing city | 90 | Left NULL (not guessed); region still comes from state | `stg_addresses` |
| 10 | addresses | Address for a customer that does not exist (orphan) | 1 | Kept in `dim_address`; it never matches a customer | `dim_address` |
| 11 | products | Price ≤ 0 | 5 | Price set to NULL, `is_invalid_price = true`. Revenue uses the **order line** price, so it is not affected | `stg_products` |
| 12 | products | Cost above price (negative margin) | 9 | Kept, flagged `is_cost_above_price` for the business to check | `stg_products` |
| 13 | products | Missing category | 3 | Shown as `Uncategorized` | `dim_product` |
| 14 | products | SKU in mixed case | some | `upper(trim(sku))` | `stg_products` |
| 15 | orders | Status in many spellings (`Delivered`, `DELIVERED`, `delivered `) | 4,989 | Mapped to one set: pending, processing, shipped, delivered, cancelled, returned; anything else → `unknown` (visible, never silently dropped). Checked by an `accepted_values` test | `stg_orders` |
| 16 | orders | `total_amount` missing | 317 | Revenue is built from order lines, not this column | `fact_order_items` |
| 17 | orders | `total_amount` negative | 27 | Set to NULL | `stg_orders` |
| 18 | orders | `total_amount` ≠ sum of its lines | 105 | Not used for revenue; a dbt **warning** test lists these orders on every run | `assert_order_totals_reconcile` |
| 19 | order_items | Quantity 0 or negative | 269 | `is_valid = false`; kept in `stg_order_items` for audit, **excluded** from the fact | `stg_order_items` |
| 20 | order_items | `discount_pct` missing | 371 | Treated as 0 (no discount) | `stg_order_items` |
| 21 | order_items | `discount_pct` outside 0–100 | 111 | Treated as 0, flagged `is_invalid_discount` | `stg_order_items` |
| 22 | order_items | Product that does not exist (orphan) | 82 | Kept; points to the `-1 Unknown product` member so revenue totals stay complete | `fact_order_items` |
| 23 | payments | Method in many spellings (`Card`, `CARD`, `Pay On Delivery`) | most | Lower-cased, spaces → `_`, synonyms mapped (`credit_card` → `card`, …) | `stg_payments` |
| 24 | payments | Status in many spellings (`successful`, `SUCCESS`, `FAILED`) | most | Mapped to success / failed / refunded / pending / unknown. `accepted_values` test | `stg_payments` |
| 25 | payments | Same `transaction_ref` inserted twice | 77 | First `payment_id` kept; the rest flagged `is_duplicate` and excluded from `fact_payments` | `stg_payments` |
| 26 | payments | Amount ≤ 0 or missing | 443 | Set to NULL, flagged `is_invalid_amount`; the attempt still counts in success rates | `stg_payments` |
| 27 | all | Rows could have NULL `updated_at` | 0 | The incremental loader uses `coalesce(updated_at, created_at)` so such rows are not skipped forever | `src/extract.py` |

## Pipeline-level protections

| Risk | Protection |
|---|---|
| Duplicate rows on re-run | Staging has the source primary key; loads use `INSERT … ON CONFLICT DO UPDATE`. A re-run updates 0 rows |
| Same key twice in a staging table | Every `stg_*` model keeps only the latest row per key (`DISTINCT ON`) |
| Half-loaded table after a crash | Each table loads in one warehouse transaction, with its watermark; a failure rolls both back |
| Late-committing source rows | Each incremental read starts 10 minutes before the watermark (safe because loads are upserts) |
| Source schema drift | The loader warns about new or missing source columns instead of crashing |
| Rows deleted in the source | **Not handled**: cursor-based loading cannot see deletes (CDC is out of scope). A periodic `--full-refresh` would catch them |
