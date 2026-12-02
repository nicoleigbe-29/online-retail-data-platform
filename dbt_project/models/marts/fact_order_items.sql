{#
  FACT TABLE. Grain: one row per order line (order_item_id).

  Incremental: on each run only lines whose item row OR order row was loaded
  since the last run are rebuilt (so a status change on an order flows into
  its lines). delete+insert on order_item_id keeps it duplicate-free.
  Run with --full-refresh to rebuild everything.
#}
{{
    config(
        materialized='incremental',
        unique_key='order_item_id',
        incremental_strategy='delete+insert',
        on_schema_change='append_new_columns'
    )
}}

with items as (
    select * from {{ ref('stg_order_items') }}
    where is_valid                      -- quantity and price > 0
),

orders as (
    select * from {{ ref('stg_orders') }}
),

lines as (
    select
        i.order_item_id,
        i.order_id,
        i.product_id,
        o.customer_id,
        o.shipping_address_id,
        o.order_date,
        o.order_status,
        i.quantity,
        i.unit_price,
        i.discount_pct,
        greatest(i._loaded_at, o._loaded_at)                         as _source_loaded_at
    from items i
    join orders o on o.order_id = i.order_id
    {% if is_incremental() %}
    where greatest(i._loaded_at, o._loaded_at) > (select coalesce(max(_source_loaded_at), '1900-01-01') from {{ this }})
    {% endif %}
)

select
    l.order_item_id,
    l.order_id,                                                     -- degenerate dimension
    to_char(l.order_date, 'YYYYMMDD')::int                          as order_date_key,
    coalesce(c.customer_sk, '-1')                                   as customer_sk,
    coalesce(p.product_sk, '-1')                                    as product_sk,
    coalesce(a.address_sk, '-1')                                    as ship_address_sk,
    l.order_date,
    l.order_status,
    l.order_status in ({% for s in var('revenue_statuses') %}'{{ s }}'{% if not loop.last %}, {% endif %}{% endfor %})
                                                                    as is_revenue,
    l.quantity,
    l.unit_price,
    l.discount_pct,
    round(l.quantity * l.unit_price, 2)                             as gross_amount,
    round(l.quantity * l.unit_price * l.discount_pct / 100.0, 2)    as discount_amount,
    round(l.quantity * l.unit_price * (1 - l.discount_pct / 100.0), 2) as net_amount,
    round(l.quantity * p.cost_price, 2)                             as cost_amount,
    l._source_loaded_at
from lines l
left join {{ ref('dim_customer') }} c
    on c.customer_id = l.customer_id
   and l.order_date >= c.valid_from and l.order_date < c.valid_to
left join {{ ref('dim_product') }} p
    on p.product_id = l.product_id
   and l.order_date >= p.valid_from and l.order_date < p.valid_to
left join {{ ref('dim_address') }} a
    on a.address_id = l.shipping_address_id
