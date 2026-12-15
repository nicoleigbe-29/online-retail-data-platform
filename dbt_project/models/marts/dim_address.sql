-- Address dimension table
-- Grain: one row per address

SELECT
    MD5(address_id::text) AS address_key,
    address_id,
    customer_id,
    address_type,
    address_line,
    city,
    state,
    country,
    postal_code,
    is_default

FROM {{ ref('stg_addresses') }}