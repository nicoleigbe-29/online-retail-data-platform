-- One row per order. Status variants ("Delivered", "DELIVERED", "delivered ")
-- are mapped to one lower-case set; anything unrecognised becomes 'unknown'
-- so it is visible instead of silently dropped.
with src as (
    {{ dedupe(source('shop_raw', 'orders'), 'order_id') }}
),

cleaned as (
    select
        *,
        regexp_replace(lower(trim(status)), '[\s\-]+', '_', 'g') as status_raw_clean
    from src
)

select
    order_id,
    customer_id,
    shipping_address_id,
    order_date,
    case
        when status_raw_clean in ('pending', 'processing', 'shipped', 'delivered', 'cancelled', 'returned')
            then status_raw_clean
        when status_raw_clean in ('canceled', 'void')                 then 'cancelled'
        when status_raw_clean in ('complete', 'completed', 'fulfilled') then 'delivered'
        when status_raw_clean in ('in_transit', 'dispatched')         then 'shipped'
        when status_raw_clean in ('new', 'created', 'placed', 'awaiting_payment') then 'pending'
        when status_raw_clean in ('refunded', 'return')               then 'returned'
        else 'unknown'
    end                                                         as order_status,
    status                                                      as status_original,
    case when total_amount >= 0 then total_amount end           as total_amount,
    order_date > now()                                          as is_future_dated,
    created_at,
    updated_at,
    _loaded_at
from cleaned
