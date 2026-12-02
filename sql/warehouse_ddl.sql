-- =====================================================================
-- Warehouse DDL (retail_dw)
--
-- Layers
--   staging    raw copies of the 7 source tables, loaded by src/main.py
--   etl        pipeline control tables (watermarks + run log)
--   analytics  star schema, BUILT BY dbt (see dbt_project/). No hand DDL
--              here on purpose: dbt is the single source of truth for it.
--   snapshots  SCD Type 2 history tables, built by `dbt snapshot`
--
-- Every statement is idempotent, so the pipeline runs this file on start.
-- Staging tables keep the SOURCE data types and the source primary key,
-- so that INSERT ... ON CONFLICT (pk) makes re-runs duplicate-free.
-- =====================================================================

create schema if not exists staging;
create schema if not exists etl;
create schema if not exists analytics;
create schema if not exists snapshots;

-- ---------------------------------------------------------------------
-- Staging: one table per source table + two load-audit columns
--   _loaded_at  when this row was last written by the pipeline
--   _batch_id   which pipeline run wrote it (joins to etl.pipeline_run_log)
-- ---------------------------------------------------------------------
create table if not exists staging.categories (
    category_id     int primary key,
    category_name   text,
    description     text,
    created_at      timestamptz,
    updated_at      timestamptz,
    _loaded_at      timestamptz not null default now(),
    _batch_id       text
);

create table if not exists staging.customers (
    customer_id     bigint primary key,
    first_name      text,
    last_name       text,
    email           text,
    phone           text,
    signup_date     date,
    is_active       boolean,
    created_at      timestamptz,
    updated_at      timestamptz,
    _loaded_at      timestamptz not null default now(),
    _batch_id       text
);

create table if not exists staging.addresses (
    address_id      bigint primary key,
    customer_id     bigint,
    address_type    text,
    address_line    text,
    city            text,
    state           text,
    country         text,
    postal_code     text,
    is_default      boolean,
    created_at      timestamptz,
    updated_at      timestamptz,
    _loaded_at      timestamptz not null default now(),
    _batch_id       text
);

create table if not exists staging.products (
    product_id      bigint primary key,
    category_id     int,
    sku             text,
    product_name    text,
    unit_price      numeric,
    cost_price      numeric,
    is_active       boolean,
    created_at      timestamptz,
    updated_at      timestamptz,
    _loaded_at      timestamptz not null default now(),
    _batch_id       text
);

create table if not exists staging.orders (
    order_id            bigint primary key,
    customer_id         bigint,
    shipping_address_id bigint,
    order_date          timestamptz,
    status              text,
    total_amount        numeric,
    created_at          timestamptz,
    updated_at          timestamptz,
    _loaded_at          timestamptz not null default now(),
    _batch_id           text
);

create table if not exists staging.order_items (
    order_item_id   bigint primary key,
    order_id        bigint,
    product_id      bigint,
    quantity        int,
    unit_price      numeric,
    discount_pct    numeric,
    created_at      timestamptz,
    updated_at      timestamptz,
    _loaded_at      timestamptz not null default now(),
    _batch_id       text
);

create table if not exists staging.payments (
    payment_id      bigint primary key,
    order_id        bigint,
    payment_method  text,
    payment_status  text,
    amount          numeric,
    transaction_ref text,
    paid_at         timestamptz,
    created_at      timestamptz,
    updated_at      timestamptz,
    _loaded_at      timestamptz not null default now(),
    _batch_id       text
);

-- Helps dbt incremental models find recently loaded rows quickly
create index if not exists ix_stg_order_items_loaded on staging.order_items (_loaded_at);
create index if not exists ix_stg_orders_loaded      on staging.orders (_loaded_at);
create index if not exists ix_stg_payments_loaded    on staging.payments (_loaded_at);

-- ---------------------------------------------------------------------
-- ETL control tables
-- ---------------------------------------------------------------------

-- "Last successful run" watermark per incremental table.
-- Written in the SAME transaction as the data, so data and watermark
-- either both commit or both roll back.
create table if not exists etl.watermarks (
    table_name      text primary key,
    last_cursor     timestamptz,          -- max(coalesce(updated_at, created_at)) loaded
    last_success_at timestamptz not null default now(),
    last_run_id     text
);

-- One row per table per run: the run record the brief asks for.
create table if not exists etl.pipeline_run_log (
    id              bigserial primary key,
    run_id          text not null,
    table_name      text not null,
    load_type       text not null check (load_type in ('full', 'incremental')),
    status          text not null check (status in ('running', 'success', 'failed')),
    attempt         int  not null default 1,
    started_at      timestamptz not null default now(),
    finished_at     timestamptz,
    rows_read       bigint default 0,
    rows_loaded     bigint default 0,
    watermark_from  timestamptz,
    watermark_to    timestamptz,
    error_message   text
);
create index if not exists ix_run_log_run on etl.pipeline_run_log (run_id);
