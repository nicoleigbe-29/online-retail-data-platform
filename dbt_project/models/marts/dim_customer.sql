-- Customer dimension table
-- Grain: one row per customer

SELECT
    MD5(customer_id::text) AS customer_key,
    customer_id,
    first_name,
    last_name,
    email,
    phone,
    signup_date,
    is_active

FROM {{ ref('stg_customers') }}