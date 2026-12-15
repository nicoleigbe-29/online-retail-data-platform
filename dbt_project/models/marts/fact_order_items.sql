
-- Order items fact table
-- Grain: one row per order item

{{
    config(
        materialized='incremental',
        unique_key='order_item_id'
    )
}}

SELECT
    oi.order_item_id,
    oi.order_id,
    dp.product_key,
    dc.customer_key,
    dd.date_key,
    oi.quantity,
    oi.unit_price,
    oi.discount_pct,

    oi.quantity * oi.unit_price
        * (1 - oi.discount_pct / 100.0) AS net_amount,

    oi.created_at,
    oi.updated_at

FROM {{ ref('stg_order_items') }} AS oi

JOIN {{ ref('stg_orders') }} AS o
    ON oi.order_id = o.order_id

JOIN {{ ref('dim_product') }} AS dp
    ON oi.product_id = dp.product_id

JOIN {{ ref('dim_customer') }} AS dc
    ON o.customer_id = dc.customer_id

JOIN {{ ref('dim_date') }} AS dd
    ON o.order_date::date = dd.date_day

{% if is_incremental() %}

WHERE oi.updated_at >= (
    SELECT COALESCE(
        MAX(updated_at),
        '1900-01-01'::timestamptz
    )
    FROM {{ this }}
)

{% endif %}
