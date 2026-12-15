
-- Clean and standardise address data

SELECT
    address_id,
    customer_id,
    INITCAP(TRIM(address_type)) AS address_type,
    TRIM(address_line) AS address_line,
    INITCAP(TRIM(city)) AS city,
    INITCAP(TRIM(state)) AS state,
    INITCAP(TRIM(country)) AS country,
    NULLIF(TRIM(postal_code), '') AS postal_code,
    is_default,
    created_at,
    updated_at

FROM {{ source('retail_source', 'addresses') }}
