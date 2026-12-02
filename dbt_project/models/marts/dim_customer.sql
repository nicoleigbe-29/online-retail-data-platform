-- SCD Type 2 customer dimension: one row per customer VERSION.
-- A customer who moved city has two rows; facts point to the version that was
-- valid on the order date. customer_sk is the surrogate key.
-- The first version of each customer is made valid from 1900-01-01 so that
-- orders placed before the first snapshot still find a match.
with snap as (
    select * from {{ ref('snap_customers') }}
),

versions as (
    select
        dbt_scd_id                                               as customer_sk,
        customer_id,
        master_customer_id,
        first_name,
        last_name,
        full_name,
        email,
        phone,
        signup_date,
        is_active,
        is_duplicate_email,
        city,
        state,
        country,
        region,
        case when row_number() over (partition by customer_id order by dbt_valid_from) = 1
             then '{{ var("scd_start") }}'::timestamp
             else dbt_valid_from end                            as valid_from,
        dbt_valid_to                                             as valid_to,
        dbt_valid_to = '{{ var("scd_end") }}'::timestamp         as is_current
    from snap
)

select * from versions

union all

-- "Unknown" member so facts with a missing/orphan customer still join
select
    '-1', -1, -1, null, null, 'Unknown customer', null, null, null, false, false,
    null, null, null, 'Unknown',
    '{{ var("scd_start") }}'::timestamp, '{{ var("scd_end") }}'::timestamp, true
