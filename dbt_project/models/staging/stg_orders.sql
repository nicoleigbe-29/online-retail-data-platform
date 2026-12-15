
-- Clean and standardise order data

SELECT
    o.order_id,
    o.customer_id,
    o.shipping_address_id,
    o.order_date,
    COALESCE(m.standard_status, LOWER(TRIM(o.status))) AS status,
    o.total_amount,
    o.created_at,
    o.updated_at

FROM {{ source('retail_source', 'orders') }} AS o

LEFT JOIN {{ ref('order_status_mapping') }} AS m
    ON TRIM(o.status) = m.source_status
