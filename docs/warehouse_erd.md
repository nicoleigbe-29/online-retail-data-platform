# Warehouse data model (star schema)

The `analytics` schema is a star schema built by dbt from the cleaned staging data.
It has **two fact tables** and **four dimensions**. Every dimension has a surrogate key (`*_sk`).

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

## Grain

**`fact_order_items`: one row per order line** (one product on one order). This is the lowest level
the source records, so every question can be answered by adding rows up: revenue by month, by product,
by category, by customer, by region. Order-level facts (an order's status and date) are copied onto each
of its lines, and `order_id` is kept as a degenerate dimension so orders can still be counted
(`count(distinct order_id)`).

**`fact_payments`: one row per payment attempt.** Payments belong to the order, not to a line, and one
order can have several attempts (a failure, then a success). Putting them in the line-level fact would
repeat each payment once per line and inflate the totals, so they get their own fact table.

## Layers

| Layer | Schema | Built by | What it holds |
|---|---|---|---|
| Raw staging | `staging` | `src/main.py` | Exact copies of the 7 source tables + `_loaded_at`, `_batch_id` |
| Control | `etl` | `src/main.py` | `watermarks` (last loaded `updated_at` per table), `pipeline_run_log` (every run) |
| Cleaned staging | `stg` | dbt views | `stg_*`: trimmed, standardised, de-duplicated, flagged |
| History | `snapshots` | dbt snapshots | SCD2 history of customers (location) and products (price) |
| Analytics | `analytics` | dbt tables | The star schema above + the `state_region` seed |

## Design decisions

1. **SCD Type 2 for customer location and product price.** A customer's city and a product's price change
   over time. With Type 1 (overwrite), last year's sales would move to the customer's new city, and old
   orders would show today's price and margin. dbt snapshots keep every version with `valid_from` /
   `valid_to`, and the fact joins to the version valid **on the order date**. The first version of each
   row is made valid from 1900-01-01, so orders placed before the first snapshot still find a match.
2. **Hash surrogate keys** (`dbt_scd_id`, `md5(...)`) instead of auto-increment integers. The fact table
   is incremental, so keys must stay the same when dimensions are rebuilt. A hash of the natural key and
   version start always gives the same key. An auto-increment number could change on every rebuild.
3. **"Unknown" members (`-1`)** in every dimension. Facts whose customer, product or address is missing
   or orphaned point to `-1` instead of being dropped, so revenue totals stay complete and the
   `relationships` tests can still be strict.
4. **Category is denormalised into `dim_product`** (star, not snowflake). Analysts always slice products
   by category, and this saves a join.
5. **Duplicate customers are kept, but grouped.** Some people registered twice with the same email. Each
   `customer_id` stays (orders point to both), and `master_customer_id` (the oldest id) is used to count
   people for lifetime value and new-vs-returning customers.
6. **Revenue = sum of line `net_amount` for non-cancelled, non-returned orders.** The order header's
   `total_amount` is not used, because it is sometimes missing or does not match its lines (see
   [data_quality.md](data_quality.md)).
