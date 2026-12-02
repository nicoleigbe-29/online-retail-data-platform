-- FACT TABLE. Grain: one row per payment attempt (duplicate inserts of the same
-- transaction_ref removed). Used for payment success rates.
with payments as (
    select * from {{ ref('stg_payments') }}
    where not is_duplicate
),

orders as (
    select order_id, customer_id, order_date from {{ ref('stg_orders') }}
)

select
    p.payment_id,
    p.order_id,
    to_char(coalesce(p.paid_at, p.created_at), 'YYYYMMDD')::int     as payment_date_key,
    coalesce(c.customer_sk, '-1')                                   as customer_sk,
    p.payment_method,
    p.payment_status,
    p.payment_status in ('success', 'refunded')                     as is_successful,   -- money was captured
    p.payment_status in ('success', 'refunded', 'failed')           as is_completed_attempt,
    p.amount,
    p.paid_at,
    p.created_at
from payments p
left join orders o on o.order_id = p.order_id
left join {{ ref('dim_customer') }} c
    on c.customer_id = o.customer_id
   and o.order_date >= c.valid_from and o.order_date < c.valid_to
