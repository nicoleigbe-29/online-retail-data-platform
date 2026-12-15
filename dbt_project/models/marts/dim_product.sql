-- Product dimension table
-- Grain: one row per product

SELECT
    MD5(product_id::text) AS product_key,
    product_id,
    category_id,
    sku,
    product_name,
    unit_price,
    cost_price,
    is_active

FROM {{ ref('stg_products') }}