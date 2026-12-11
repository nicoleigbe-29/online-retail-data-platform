# Online Retail Data Platform

A batch data pipeline for an online retail company. It **extracts** seven tables from the shop's
PostgreSQL database (Supabase), **loads** them into a separate warehouse, and **transforms** them with
dbt into a tested **star schema** that answers five business questions.

**Extraction option chosen: Python** (pandas + SQLAlchemy). I chose it for full control over
incremental logic, chunking, retries and logging, and to show how each part works rather than
configuring it in a tool.

![Architecture](docs/architecture.png)

| Stage | Tool | Output |
|---|---|---|
| Extract + load | `python src/main.py` | `staging` schema (raw copies) + `etl` schema (watermarks, run log) |
| Transform | dbt (`python src/run_dbt.py build`) | `stg` views → `snapshots` (SCD2) → `analytics` star schema |
| Analyse | `sql/analysis_queries.sql` | Answers to the 5 business questions |

---

## Warehouse data model

Full notes: [docs/warehouse_erd.md](docs/warehouse_erd.md)

```mermaid
erDiagram
    DIM_DATE     ||--o{ FACT_ORDER_ITEMS : "order_date_key"
    DIM_CUSTOMER ||--o{ FACT_ORDER_ITEMS : "customer_sk"
    DIM_PRODUCT  ||--o{ FACT_ORDER_ITEMS : "product_sk"
    DIM_ADDRESS  ||--o{ FACT_ORDER_ITEMS : "ship_address_sk"
    DIM_DATE     ||--o{ FACT_PAYMENTS    : "payment_date_key"
    DIM_CUSTOMER ||--o{ FACT_PAYMENTS    : "customer_sk"

    FACT_ORDER_ITEMS {
        bigint  order_item_id PK "grain: one order line"
        bigint  order_id "degenerate dimension"
        int     order_date_key FK
        text    customer_sk FK
        text    product_sk FK
        text    ship_address_sk FK
        timestamptz order_date
        text    order_status
        boolean is_revenue
        int     quantity
        numeric unit_price
        numeric discount_pct
        numeric gross_amount
        numeric discount_amount
        numeric net_amount
        numeric cost_amount
    }

    FACT_PAYMENTS {
        bigint  payment_id PK "grain: one payment attempt"
        bigint  order_id "degenerate dimension"
        int     payment_date_key FK
        text    customer_sk FK
        text    payment_method
        text    payment_status
        boolean is_successful
        boolean is_completed_attempt
        numeric amount
    }

    DIM_CUSTOMER {
        text    customer_sk PK "SCD Type 2"
        bigint  customer_id "natural key"
        bigint  master_customer_id "groups duplicate accounts"
        text    full_name
        text    email
        text    phone
        date    signup_date
        boolean is_active
        text    city
        text    state
        text    country
        text    region
        timestamp valid_from
        timestamp valid_to
        boolean is_current
    }

    DIM_PRODUCT {
        text    product_sk PK "SCD Type 2"
        bigint  product_id "natural key"
        text    sku
        text    product_name
        int     category_id
        text    category_name "denormalised"
        numeric list_price
        numeric cost_price
        boolean is_active
        timestamp valid_from
        timestamp valid_to
        boolean is_current
    }

    DIM_ADDRESS {
        text    address_sk PK
        bigint  address_id "natural key"
        text    address_type
        text    city
        text    state
        text    region
        text    country
        text    postal_code
    }

    DIM_DATE {
        int     date_key PK "yyyymmdd"
        date    date_day
        int     year
        int     quarter
        int     month
        text    month_name
        text    year_month
        date    month_start
        int     day_of_week
        boolean is_weekend
    }
```

**Grain:** `fact_order_items` has **one row per order line** (one product on one order), the lowest
level the source records. `fact_payments` has one row per payment attempt. It is a separate fact so
payments are not repeated once per order line.

**Key design decision: SCD Type 2 for customer location and product price.** When a customer moves or a
price changes, dbt snapshots keep the old version. Each fact row joins to the version that was valid on
its order date, so last year's revenue stays in last year's city and at last year's price. Other
decisions: hash surrogate keys, stable across incremental runs; `-1` "unknown" members, so no fact row is
lost; duplicate accounts grouped by `master_customer_id`. See [warehouse_erd.md](docs/warehouse_erd.md#design-decisions).

---

## Setup

**You need:** Python 3.10+, Git, and a local PostgreSQL server (the warehouse), plus the read-only
source credentials from the instructor.

```bash
git clone <your-repo-url> retail-data-platform
cd retail-data-platform
python3 -m venv .venv
source .venv/bin/activate           #        
pip install -r requirements.txt
cp .env.example .env                #           
```

Create the warehouse database (once), e.g. in `psql` or pgAdmin:

```sql
create database retail_dw;
```

Fill in `.env`:

| Setting | Value |
|---|---|
| `SOURCE_DB_HOST` | the **session pooler** host, e.g. `aws-1-eu-central-1.pooler.supabase.com` |
| `SOURCE_DB_PORT` | `5432` (session pooler) |
| `SOURCE_DB_NAME` | `postgres` |
| `SOURCE_DB_USER` | the full read-only user **including** the project ref, e.g. `usr_readonly.<project-ref>` |
| `SOURCE_DB_PASSWORD` | from the instructor |
| `SOURCE_DB_SSLMODE` | `require` |
| `WAREHOUSE_DB_*` | your local Postgres (`localhost`, `5432`, `retail_dw`, your user/password) |

`.env` is in `.gitignore` and must never be committed. `dbt_project/profiles.yml` contains no secrets:
it reads the same variables.

**Test the connection first** (runs `select count(*) from shop.customers`):

```bash
python src/main.py --check
```
## How to run

```bash
# 1. Explore the source (writes docs/source_profile.md)
python src/explore.py

# 2. Extract and load into staging
python src/main.py

# 3. Transform and test with dbt
python src/run_dbt.py build

# 4. Answer the business questions
psql -d retail_dw -f sql/analysis_queries.sql

```

### Other useful commands

```bash
# Load only selected tables
python src/main.py --tables orders payments

# Forget watermarks and reload everything
python src/main.py --full-refresh

# Check source freshness
python src/run_dbt.py source freshness

# Generate dbt documentation
python src/run_dbt.py docs generate

# Run dbt documentation locally
python src/run_dbt.py docs serve

# Run the pipeline unit tests
python -m pytest tests/ -v
```

`src/run_dbt.py` is a thin wrapper around dbt. It loads `.env` first, so the same command works on Windows, macOS and Linux. Any arguments go straight to dbt.
---


## Extract and load (Part C)

| Table | Load type | How |
|---|---|---|
| `categories`, `products` | **Full** | `TRUNCATE` + insert in **one transaction**; readers never see an empty table |
| `customers`, `addresses`, `orders`, `order_items`, `payments` | **Incremental** | Only rows with `coalesce(updated_at, created_at) >= watermark − 10 min` |

- **Watermark:** `etl.watermarks` stores the highest `updated_at` loaded per table. It is written **in
  the same transaction as the data**, so the data and the watermark always commit or roll back together.
- **No duplicates:** staging tables keep the source primary key, and every load is
  `INSERT … ON CONFLICT (pk) DO UPDATE … WHERE updated_at IS DISTINCT FROM excluded.updated_at`.
  A re-run of the same window inserts nothing and updates nothing.
- **Chunks:** every table, including `order_items` (the largest), is read with a server-side cursor in
  chunks of `CHUNK_SIZE` rows (default 10,000). It is never held in memory all at once.
- **Read-only:** the extract transaction is `SET TRANSACTION READ ONLY`, on top of the read-only user.
- **One connection, sequential tables:** the shared source has a small connection limit.
- **Retries:** connection errors are retried 3 times with a growing wait (5s, 10s). Permanent errors
  such as a wrong password **fail fast**, because retrying would not help.

### Run records

Every run is recorded in two places:

1. **Log file** `logs/pipeline_YYYYMMDD.log`: start, end, rows read, rows inserted/updated, watermark,
   errors and retries.
2. **Table** `etl.pipeline_run_log`: one row per table per attempt.

```sql
select run_id, table_name, load_type, status, attempt, rows_read, rows_loaded,
       finished_at - started_at as duration, error_message
from etl.pipeline_run_log
order by id desc
limit 20;
```

### Evidence: incremental re-run with no new data

```
[categories]  done:   8  rows read, 8 rows inserted/updated    <- full reload
[products]    done:  48 rows read, 48 rows inserted/updated   <- full reload
[customers]   done:  1 rows read, 0 rows inserted/updated     
[addresses]   done:  1 rows read, 0 rows inserted/updated
[orders]      done:  10 rows read, 0 rows inserted/updated
[order_items] done: 15 rows read, 0 rows inserted/updated
[payments]    done: 11 rows read, 0 rows inserted/updated

```

The first run loaded all 7,565 rows. This second run, with no new data in the source, inserted nothing into the five incremental tables. The few rows read come from the 10-minute look-back window and are skipped, not duplicated.

### Evidence: what happens when a run fails, and how it recovers

**Wrong password:** permanent error, no pointless retries, clear message, exit code 1:

```
ERROR | Permanent error in test_source_connection, not retrying: ... password authentication failed
ERROR | Check SOURCE_DB_* in .env (session pooler host, full username, password).
INFO  | Pipeline run 20261202T120032-27021b FAILED (no tables loaded)
```

Recovery: fix `.env` and run again. Nothing was written.



---

## Transformations with dbt (Part D)

| Requirement | Where |
|---|---|
| Sources | `models/staging/_sources.yml`: the 7 `staging` tables, with freshness checks on `_loaded_at` |
| Staging models | `stg_*` (views): trim, standardise case and codes, map status variants, de-duplicate, flag invalid values |
| Marts | `dim_date`, `dim_customer` (SCD2), `dim_product` (SCD2), `dim_address`, `fact_order_items`, `fact_payments` |
| Incremental model | `fact_order_items`: `delete+insert` on `order_item_id`; rebuilds only lines whose item **or order** was loaded since the last run, so status changes flow through |
| Seed | `seeds/state_region.csv`: state name → canonical name + region |
| Snapshots | `snap_customers` (location), `snap_products` (price): SCD Type 2 |
| Tests | **66 tests**: `unique`, `not_null`, `relationships`, `accepted_values`, plus singular tests for valid amounts, non-overlapping SCD2 versions, and an order-total reconciliation **warning** |

Lineage (my diagram; the screenshot of `dbt docs serve` is in `docs/lineage_graph.png`):

![Lineage](docs/lineage_diagram.png)

---

## SQL analysis (Part E)

[`sql/analysis_queries.sql`](sql/analysis_queries.sql) answers, using only the `analytics` schema:

1. Monthly revenue vs the previous month (CTE + `LAG`; the current, partial month is flagged)
2. Top 5 products by revenue within each category (`DENSE_RANK`)
3. Customer lifetime value and Gold / Silver / Bronze tier (`NTILE(3)`, per person, not per account)
4. Payment success rate by payment method
5. New vs returning customers per month

---

## Data quality

[docs/data_quality.md](docs/data_quality.md) lists every problem found in the source (duplicates,
missing values, inconsistent text, invalid numbers, orphans) and how each one is handled.
The evidence comes from `python src/explore.py` → [docs/source_profile.md](docs/source_profile.md).

---

## Testing without the real source

`tests/mock_source/` builds a local imitation of the `shop` schema with deliberately messy data. You can
then develop and demo even when the shared database is busy:

```bash
createdb mock_source
python tests/mock_source/create_mock_source.py "postgresql://user:pass@localhost:5432/mock_source"
python tests/mock_source/simulate_changes.py   "postgresql://user:pass@localhost:5432/mock_source"   # new day of data
```

Point `SOURCE_DB_*` at it with `SOURCE_DB_SSLMODE=disable`. **Never** point these scripts at Supabase.

---

## Project structure

```
retail-data-platform/
├── README.md
├── .env.example                 # template; real .env is git-ignored
├── requirements.txt
├── docs/
│   ├── warehouse_erd.md         # star schema ERD, grain, design decisions
│   ├── data_quality.md          # problems found + handling
│   ├── source_profile.md        # generated by src/explore.py
│   ├── architecture.png
        lineage_diagram.png
│   └── lineage_graph.png
    
├── sql/
│   ├── warehouse_ddl.sql        # staging + etl tables (analytics is built by dbt)
│   └── analysis_queries.sql     # 5 business questionsapple@MacBooks-MacBook-Air retail-data-platform % source .venv/bin/activate
(.venv) apple@MacBooks-MacBook-Air retail-data-platform %  python src/run_dbt.py build
16:32:33  Running with dbt=1.10.23
16:32:33  This version of dbt is deprecated and no longer receives regular patches, including for known bugs. We recommend upgrading to a newer supported version of dbt: https://docs.getdbt.com/docs/dbt-versions
16:32:33  Registered adapter: postgres=1.9.1
16:32:34  Found 14 models, 66 data tests, 1 seed, 2 snapshots, 7 sources, 482 macros
16:32:34  
16:32:34  Concurrency: 4 threads (target='dev')
16:32:34  
16:32:35  1 of 83 START seed file analytics.state_region ................................. [RUN]
16:32:35  2 of 83 START test source_not_null_shop_raw_addresses_address_id ............... [RUN]
16:32:35  3 of 83 START test source_not_null_shop_raw_categories_category_id ............. [RUN]
16:32:35  4 of 83 START test source_not_null_shop_raw_customers_customer_id .............. [RUN]
16:32:35  2 of 83 PASS source_not_null_shop_raw_addresses_address_id ..................... [PASS in 0.41s]
16:32:35  4 of 83 PASS source_not_null_shop_raw_customers_customer_id .................... [PASS in 0.40s]
16:32:35  3 of 83 PASS source_not_null_shop_raw_categories_category_id ................... [PASS in 0.41s]
16:32:35  5 of 83 START test source_not_null_shop_raw_order_items_order_item_id .......... [RUN]
16:32:35  6 of 83 START test source_not_null_shop_raw_orders_order_id .................... [RUN]
16:32:35  7 of 83 START test source_not_null_shop_raw_payments_payment_id ................ [RUN]
16:32:35  1 of 83 OK loaded seed file analytics.state_region ............................. [INSERT 90 in 0.64s]
16:32:35  8 of 83 START test source_not_null_shop_raw_products_product_id ................ [RUN]
16:32:36  7 of 83 PASS source_not_null_shop_raw_payments_payment_id ...................... [PASS in 0.30s]
16:32:36  9 of 83 START test source_unique_shop_raw_addresses_address_id ................. [RUN]
16:32:36  5 of 83 PASS source_not_null_shop_raw_order_items_order_item_id ................ [PASS in 0.40s]
16:32:36  10 of 83 START test source_unique_shop_raw_categories_category_id .............. [RUN]
16:32:36  6 of 83 PASS source_not_null_shop_raw_orders_order_id .......................... [PASS in 0.42s]
16:32:36  11 of 83 START test source_unique_shop_raw_customers_customer_id ............... [RUN]
16:32:36  8 of 83 PASS source_not_null_shop_raw_products_product_id ...................... [PASS in 0.40s]
16:32:36  12 of 83 START test source_unique_shop_raw_order_items_order_item_id ........... [RUN]
16:32:36  10 of 83 PASS source_unique_shop_raw_categories_category_id .................... [PASS in 0.30s]
16:32:36  13 of 83 START test source_unique_shop_raw_orders_order_id ..................... [RUN]
16:32:36  9 of 83 PASS source_unique_shop_raw_addresses_address_id ....................... [PASS in 0.42s]
16:32:36  14 of 83 START test source_unique_shop_raw_payments_payment_id ................. [RUN]
16:32:36  11 of 83 PASS source_unique_shop_raw_customers_customer_id ..................... [PASS in 0.31s]
16:32:36  15 of 83 START test source_unique_shop_raw_products_product_id ................. [RUN]
16:32:36  12 of 83 PASS source_unique_shop_raw_order_items_order_item_id ................. [PASS in 0.26s]
16:32:36  16 of 83 START test not_null_state_region_region ............................... [RUN]
16:32:36  13 of 83 PASS source_unique_shop_raw_orders_order_id ........................... [PASS in 0.30s]
16:32:36  17 of 83 START test not_null_state_region_state_key ............................ [RUN]
16:32:36  14 of 83 PASS source_unique_shop_raw_payments_payment_id ....................... [PASS in 0.34s]
16:32:36  15 of 83 PASS source_unique_shop_raw_products_product_id ....................... [PASS in 0.30s]
16:32:36  18 of 83 START test unique_state_region_state_key .............................. [RUN]
16:32:36  19 of 83 START sql view model stg.stg_categories ............................... [RUN]
16:32:36  16 of 83 PASS not_null_state_region_region ..................................... [PASS in 0.25s]
16:32:36  20 of 83 START sql view model stg.stg_addresses ................................ [RUN]
16:32:37  17 of 83 PASS not_null_state_region_state_key .................................. [PASS in 0.28s]
16:32:37  18 of 83 PASS unique_state_region_state_key .................................... [PASS in 0.20s]
16:32:37  21 of 83 START sql view model stg.stg_customers ................................ [RUN]
16:32:37  22 of 83 START sql view model stg.stg_order_items .............................. [RUN]
16:32:37  21 of 83 OK created sql view model stg.stg_customers ........................... [CREATE VIEW in 0.33s]
16:32:37  23 of 83 START sql view model stg.stg_orders ................................... [RUN]
16:32:37  22 of 83 OK created sql view model stg.stg_order_items ......................... [CREATE VIEW in 0.37s]
16:32:37  20 of 83 OK created sql view model stg.stg_addresses ........................... [CREATE VIEW in 0.52s]
16:32:37  19 of 83 OK created sql view model stg.stg_categories .......................... [CREATE VIEW in 0.58s]
16:32:37  24 of 83 START sql view model stg.stg_payments ................................. [RUN]
16:32:37  25 of 83 START sql view model stg.stg_products ................................. [RUN]
16:32:37  26 of 83 START test not_null_stg_customers_customer_id ......................... [RUN]
16:32:37  23 of 83 OK created sql view model stg.stg_orders .............................. [CREATE VIEW in 0.25s]
16:32:37  27 of 83 START test not_null_stg_customers_master_customer_id .................. [RUN]
16:32:37  26 of 83 PASS not_null_stg_customers_customer_id ............................... [PASS in 0.39s]
16:32:37  28 of 83 START test unique_stg_customers_customer_id ........................... [RUN]
16:32:37  27 of 83 PASS not_null_stg_customers_master_customer_id ........................ [PASS in 0.29s]
16:32:38  29 of 83 START test not_null_stg_order_items_order_item_id ..................... [RUN]
16:32:38  25 of 83 OK created sql view model stg.stg_products ............................ [CREATE VIEW in 0.51s]
16:32:38  24 of 83 OK created sql view model stg.stg_payments ............................ [CREATE VIEW in 0.52s]
16:32:38  30 of 83 START test unique_stg_order_items_order_item_id ....................... [RUN]
16:32:38  31 of 83 START test not_null_stg_addresses_address_id .......................... [RUN]
16:32:38  28 of 83 PASS unique_stg_customers_customer_id ................................. [PASS in 0.21s]
16:32:38  32 of 83 START test unique_stg_addresses_address_id ............................ [RUN]
16:32:38  29 of 83 PASS not_null_stg_order_items_order_item_id ........................... [PASS in 0.25s]
16:32:38  31 of 83 PASS not_null_stg_addresses_address_id ................................ [PASS in 0.20s]
16:32:38  30 of 83 PASS unique_stg_order_items_order_item_id ............................. [PASS in 0.21s]
16:32:38  33 of 83 START test not_null_stg_categories_category_id ........................ [RUN]
16:32:38  34 of 83 START test unique_stg_categories_category_id .......................... [RUN]
16:32:38  35 of 83 START test accepted_values_stg_orders_order_status__pending__processing__shipped__delivered__cancelled__returned__unknown  [RUN]
16:32:38  32 of 83 PASS unique_stg_addresses_address_id .................................. [PASS in 0.25s]
16:32:38  36 of 83 START test not_null_stg_orders_order_id ............................... [RUN]
16:32:38  33 of 83 PASS not_null_stg_categories_category_id .............................. [PASS in 0.23s]
16:32:38  37 of 83 START test unique_stg_orders_order_id ................................. [RUN]
16:32:38  34 of 83 PASS unique_stg_categories_category_id ................................ [PASS in 0.24s]
16:32:38  38 of 83 START test not_null_stg_products_product_id ........................... [RUN]
16:32:38  35 of 83 PASS accepted_values_stg_orders_order_status__pending__processing__shipped__delivered__cancelled__returned__unknown  [PASS in 0.28s]
16:32:38  36 of 83 PASS not_null_stg_orders_order_id ..................................... [PASS in 0.18s]
16:32:38  39 of 83 START test unique_stg_products_product_id ............................. [RUN]
16:32:38  40 of 83 START test accepted_values_stg_payments_payment_status__success__failed__refunded__pending__unknown  [RUN]
16:32:38  37 of 83 PASS unique_stg_orders_order_id ....................................... [PASS in 0.21s]
16:32:38  41 of 83 START test not_null_stg_payments_payment_id ........................... [RUN]
16:32:38  38 of 83 PASS not_null_stg_products_product_id ................................. [PASS in 0.20s]
16:32:38  42 of 83 START test unique_stg_payments_payment_id ............................. [RUN]
16:32:38  39 of 83 PASS unique_stg_products_product_id ................................... [PASS in 0.23s]
16:32:38  43 of 83 START sql table model analytics.dim_address ........................... [RUN]
16:32:38  40 of 83 PASS accepted_values_stg_payments_payment_status__success__failed__refunded__pending__unknown  [PASS in 0.25s]
16:32:38  41 of 83 PASS not_null_stg_payments_payment_id ................................. [PASS in 0.18s]
16:32:38  44 of 83 START sql view model stg.int_customer_profile ......................... [RUN]
16:32:39  45 of 83 START sql table model analytics.dim_date .............................. [RUN]
16:32:39  42 of 83 PASS unique_stg_payments_payment_id ................................... [PASS in 0.27s]
16:32:39  46 of 83 START snapshot snapshots.snap_products ................................ [RUN]
16:32:39  44 of 83 OK created sql view model stg.int_customer_profile .................... [CREATE VIEW in 0.35s]
16:32:39  47 of 83 START snapshot snapshots.snap_customers ............................... [RUN]
16:32:39  45 of 83 OK created sql table model analytics.dim_date ......................... [SELECT 730 in 0.46s]
16:32:39  43 of 83 OK created sql table model analytics.dim_address ...................... [SELECT 466 in 0.59s]
16:32:39  48 of 83 START test not_null_dim_date_date_key ................................. [RUN]
16:32:39  49 of 83 START test unique_dim_date_date_key ................................... [RUN]
16:32:39  48 of 83 PASS not_null_dim_date_date_key ....................................... [PASS in 0.36s]
16:32:39  49 of 83 PASS unique_dim_date_date_key ......................................... [PASS in 0.37s]
16:32:39  50 of 83 START test not_null_dim_address_address_sk ............................ [RUN]
16:32:39  51 of 83 START test unique_dim_address_address_sk .............................. [RUN]
16:32:40  51 of 83 PASS unique_dim_address_address_sk .................................... [PASS in 0.21s]
16:32:40  50 of 83 PASS not_null_dim_address_address_sk .................................. [PASS in 0.22s]
16:32:40  46 of 83 OK snapshotted snapshots.snap_products ................................ [INSERT 0 0 in 1.08s]
16:32:40  52 of 83 START sql table model analytics.dim_product ........................... [RUN]
16:32:40  47 of 83 OK snapshotted snapshots.snap_customers ............................... [INSERT 0 0 in 0.87s]
16:32:40  53 of 83 START sql table model analytics.dim_customer .......................... [RUN]
16:32:40  52 of 83 OK created sql table model analytics.dim_product ...................... [SELECT 49 in 0.16s]
16:32:40  54 of 83 START test not_null_dim_product_category_name ......................... [RUN]
16:32:40  55 of 83 START test not_null_dim_product_product_sk ............................ [RUN]
16:32:40  56 of 83 START test unique_dim_product_product_id .............................. [RUN]
16:32:40  53 of 83 OK created sql table model analytics.dim_customer ..................... [SELECT 311 in 0.22s]
16:32:40  57 of 83 START test unique_dim_product_product_sk .............................. [RUN]
16:32:40  54 of 83 PASS not_null_dim_product_category_name ............................... [PASS in 0.19s]
16:32:40  55 of 83 PASS not_null_dim_product_product_sk .................................. [PASS in 0.19s]
16:32:40  56 of 83 PASS unique_dim_product_product_id .................................... [PASS in 0.19s]
16:32:40  58 of 83 START test assert_scd_versions_do_not_overlap ......................... [RUN]
16:32:40  59 of 83 START test not_null_dim_customer_customer_sk .......................... [RUN]
16:32:40  60 of 83 START test not_null_dim_customer_master_customer_id ................... [RUN]
16:32:40  57 of 83 PASS unique_dim_product_product_sk .................................... [PASS in 0.16s]
16:32:40  61 of 83 START test not_null_dim_customer_region ............................... [RUN]
16:32:40  58 of 83 PASS assert_scd_versions_do_not_overlap ............................... [PASS in 0.16s]
16:32:40  59 of 83 PASS not_null_dim_customer_customer_sk ................................ [PASS in 0.18s]
16:32:40  62 of 83 START test unique_dim_customer_customer_id ............................ [RUN]
16:32:40  63 of 83 START test unique_dim_customer_customer_sk ............................ [RUN]
16:32:40  60 of 83 PASS not_null_dim_customer_master_customer_id ......................... [PASS in 0.21s]
16:32:40  61 of 83 PASS not_null_dim_customer_region ..................................... [PASS in 0.15s]
16:32:40  63 of 83 PASS unique_dim_customer_customer_sk .................................. [PASS in 0.11s]
16:32:40  62 of 83 PASS unique_dim_customer_customer_id .................................. [PASS in 0.14s]
16:32:40  64 of 83 START sql incremental model analytics.fact_order_items ................ [RUN]
16:32:40  65 of 83 START sql table model analytics.fact_payments ......................... [RUN]
16:32:41  65 of 83 OK created sql table model analytics.fact_payments .................... [SELECT 1577 in 0.32s]
16:32:41  66 of 83 START test accepted_values_fact_payments_payment_status__success__failed__refunded__pending__unknown  [RUN]
16:32:41  67 of 83 START test not_null_fact_payments_payment_id .......................... [RUN]
16:32:41  68 of 83 START test relationships_fact_payments_customer_sk__customer_sk__ref_dim_customer_  [RUN]
16:32:41  64 of 83 OK created sql incremental model analytics.fact_order_items ........... [INSERT 0 0 in 0.39s]
16:32:41  69 of 83 START test relationships_fact_payments_payment_date_key__date_key__ref_dim_date_  [RUN]
16:32:41  67 of 83 PASS not_null_fact_payments_payment_id ................................ [PASS in 0.19s]
16:32:41  66 of 83 PASS accepted_values_fact_payments_payment_status__success__failed__refunded__pending__unknown  [PASS in 0.19s]
16:32:41  68 of 83 PASS relationships_fact_payments_customer_sk__customer_sk__ref_dim_customer_  [PASS in 0.19s]
16:32:41  70 of 83 START test unique_fact_payments_payment_id ............................ [RUN]
16:32:41  71 of 83 START test accepted_values_fact_order_items_order_status__pending__processing__shipped__delivered__cancelled__returned__unknown  [RUN]
16:32:41  72 of 83 START test assert_fact_amounts_are_valid .............................. [RUN]
16:32:41  69 of 83 PASS relationships_fact_payments_payment_date_key__date_key__ref_dim_date_  [PASS in 0.17s]
16:32:41  73 of 83 START test assert_order_totals_reconcile .............................. [RUN]
16:32:41  70 of 83 PASS unique_fact_payments_payment_id .................................. [PASS in 0.18s]
16:32:41  74 of 83 START test not_null_fact_order_items_customer_sk ...................... [RUN]
16:32:41  72 of 83 PASS assert_fact_amounts_are_valid .................................... [PASS in 0.19s]
16:32:41  71 of 83 PASS accepted_values_fact_order_items_order_status__pending__processing__shipped__delivered__cancelled__returned__unknown  [PASS in 0.20s]
16:32:41  75 of 83 START test not_null_fact_order_items_net_amount ....................... [RUN]
16:32:41  76 of 83 START test not_null_fact_order_items_order_date_key ................... [RUN]
16:32:41  73 of 83 WARN 9 assert_order_totals_reconcile .................................. [WARN 9 in 0.19s]
16:32:41  77 of 83 START test not_null_fact_order_items_order_item_id .................... [RUN]
16:32:41  74 of 83 PASS not_null_fact_order_items_customer_sk ............................ [PASS in 0.17s]
16:32:41  78 of 83 START test not_null_fact_order_items_product_sk ....................... [RUN]
16:32:41  75 of 83 PASS not_null_fact_order_items_net_amount ............................. [PASS in 0.20s]
16:32:41  79 of 83 START test relationships_fact_order_items_customer_sk__customer_sk__ref_dim_customer_  [RUN]
16:32:41  76 of 83 PASS not_null_fact_order_items_order_date_key ......................... [PASS in 0.25s]
16:32:42  77 of 83 PASS not_null_fact_order_items_order_item_id .......................... [PASS in 0.24s]
16:32:42  80 of 83 START test relationships_fact_order_items_order_date_key__date_key__ref_dim_date_  [RUN]
16:32:42  78 of 83 PASS not_null_fact_order_items_product_sk ............................. [PASS in 0.18s]
16:32:42  81 of 83 START test relationships_fact_order_items_product_sk__product_sk__ref_dim_product_  [RUN]
16:32:42  82 of 83 START test relationships_fact_order_items_ship_address_sk__address_sk__ref_dim_address_  [RUN]
16:32:42  79 of 83 PASS relationships_fact_order_items_customer_sk__customer_sk__ref_dim_customer_  [PASS in 0.23s]
16:32:42  83 of 83 START test unique_fact_order_items_order_item_id ...................... [RUN]
16:32:42  80 of 83 PASS relationships_fact_order_items_order_date_key__date_key__ref_dim_date_  [PASS in 0.21s]
16:32:42  82 of 83 PASS relationships_fact_order_items_ship_address_sk__address_sk__ref_dim_address_  [PASS in 0.21s]
16:32:42  81 of 83 PASS relationships_fact_order_items_product_sk__product_sk__ref_dim_product_  [PASS in 0.25s]
16:32:42  83 of 83 PASS unique_fact_order_items_order_item_id ............................ [PASS in 0.20s]
16:32:42  
16:32:42  Finished running 1 incremental model, 1 seed, 2 snapshots, 5 table models, 66 data tests, 8 view models in 0 hours 0 minutes and 7.77 seconds (7.77s).
16:32:42  
16:32:42  Completed with 1 warning:
16:32:42  
16:32:42  Warning in test assert_order_totals_reconcile (tests/assert_order_totals_reconcile.sql)
16:32:42  Got 9 results, configured to warn if != 0
16:32:42  
16:32:42    compiled code at target/compiled/retail_dw/tests/assert_order_totals_reconcile.sql
16:32:42  
16:32:42  Done. PASS=82 WARN=1 ERROR=0 SKIP=0 NO-OP=0 TOTAL=83
(.venv) apple@MacBooks-MacBook-Air retail-data-platform % 
├── src/
│   ├── config.py                # settings from .env + table list
│   ├── db.py                    # engines, retry decorator, connection test
│   ├── extract.py               # chunked, read-only extraction
│   ├── load.py                  # idempotent upserts, watermarks, run log
│   ├── logger.py                # console + logs/ file
│   ├── main.py                  # pipeline entrypoint
│   ├── explore.py               # source profiling
│   └── run_dbt.py               # runs dbt with .env loaded
├── dbt_project/
│   ├── dbt_project.yml
│   ├── profiles.yml             # env vars only, no secrets
│   ├── models/{staging,intermediate,marts}/
│   ├── snapshots/
│   ├── seeds/
│   ├── macros/
│   └── tests/
├── logs/                        # git-ignored run logs
└── tests/
    ├── test_pipeline_logic.py
    └── mock_source/
```

## Known limitations

- **Deletes** in the source are not detected (cursor-based loading only sees inserts and updates; CDC is
  out of scope). `--full-refresh` reloads everything if needed.
- SCD2 versions start when the pipeline **detects** a change (snapshot time), not at the exact moment it
  happened in the source. With a daily run this is at most a day late.
