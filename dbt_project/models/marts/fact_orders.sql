
-- Orders fact table
-- Grain: one row per order

SELECT
    o.order_id,
    dc.customer_key,
    dd.date_key,
    da.address_key,
    o.order_date,
    o.status,
    o.total_amount,
    o.created_at,
    o.updated_at

FROM {{ ref('stg_orders') }} AS o

JOIN {{ ref('dim_customer') }} AS dc
    ON o.customer_id = dc.customer_id

JOIN {{ ref('dim_date') }} AS dd
    ON o.order_date::date = dd.date_day

LEFT JOIN {{ ref('dim_address') }} AS da
    ON o.shipping_address_id = da.address_id
