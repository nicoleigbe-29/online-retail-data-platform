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
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # Windows: copy .env.example .env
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

---

## How to run

```bash
# 1. Explore the source (day 1): writes docs/source_profile.md
python src/explore.py

# 2. Extract + load into staging (full + incremental)
python src/main.py

# 3. Transform + test: seeds, snapshots, models and tests in dependency order
python src/run_dbt.py build

# 4. Answer the business questions
psql -d retail_dw -f sql/analysis_queries.sql      # or open the file in pgAdmin / DBeaver
```

Other useful commands:

```bash
python src/main.py --tables orders payments   # only some tables
python src/main.py --full-refresh             # forget watermarks and reload everything
python src/run_dbt.py test                    # tests only
python src/run_dbt.py source freshness        # warn if staging data is > 24h old
python src/run_dbt.py docs generate           # then: python src/run_dbt.py docs serve
python -m unittest discover -s tests -v       # unit tests for the pipeline logic
```

`src/run_dbt.py` is a thin wrapper around dbt. It loads `.env` first, so the same command works on
Windows, macOS and Linux. Any arguments go straight to dbt.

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

### Evidence: incremental run after new data arrived

```
[orders]      start INCREMENTAL since 2026-11-30 11:59:10 (attempt 1)
[orders]      done: 103 rows read, 100 rows inserted/updated   <- 40 new orders + 60 status changes
[order_items] done: 89 rows read, 80 rows inserted/updated     <- only the new lines
[payments]    done: 42 rows read, 40 rows inserted/updated
```

(The extra rows read come from the 10-minute look-back window. They are skipped, not duplicated.)

### Evidence: what happens when a run fails, and how it recovers

**Wrong password:** permanent error, no pointless retries, clear message, exit code 1:

```
ERROR | Permanent error in test_source_connection, not retrying: ... password authentication failed
ERROR | Check SOURCE_DB_* in .env (session pooler host, full username, password).
INFO  | Pipeline run 20261202T120032-27021b FAILED (no tables loaded)
```

Recovery: fix `.env` and run again. Nothing was written.

**Connection dropped in the middle of `order_items`:** the warehouse transaction rolls back (no
half-loaded table, watermark unchanged), the loader waits and retries, and attempt 2 succeeds:

```
INFO    | [order_items] start INCREMENTAL (initial load) (attempt 1)
WARNING | Attempt 1/3 of load of order_items failed (server closed the connection unexpectedly). Retrying in 5s
INFO    | [order_items] start INCREMENTAL (initial load) (attempt 2)
INFO    | [order_items] done: 38862 rows read ...
```

`etl.pipeline_run_log` keeps both attempts (`failed`, 15,600 rows read, then `success`), and
staging still has exactly one row per `order_item_id`. If all 3 attempts fail, the run exits with
code 1. The next run simply starts again from the last committed watermark.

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

Lineage (my diagram; the screenshot of `dbt docs serve` goes in `docs/lineage_graph.png`):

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
│   └── lineage_diagram.png
├── sql/
│   ├── warehouse_ddl.sql        # staging + etl tables (analytics is built by dbt)
│   └── analysis_queries.sql     # 5 business questions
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
