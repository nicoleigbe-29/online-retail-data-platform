-- One row per customer: the customer plus their "home" location, taken from the
-- default address (shipping preferred, newest first). This is the row the
-- customer snapshot tracks, so a change of city creates a new SCD2 version.
with ranked_addresses as (
    select
        *,
        row_number() over (
            partition by customer_id
            order by is_default desc, (address_type = 'shipping') desc, updated_at desc nulls last, address_id desc
        ) as rn
    from {{ ref('stg_addresses') }}
)

select
    c.customer_id,
    c.master_customer_id,
    c.first_name,
    c.last_name,
    c.full_name,
    c.email,
    c.phone,
    c.signup_date,
    c.is_active,
    c.is_duplicate_email,
    a.city,
    coalesce(r.state_name, a.state)          as state,
    coalesce(a.country, r.country)           as country,
    coalesce(r.region, 'Unknown')            as region
from {{ ref('stg_customers') }} c
left join ranked_addresses a
    on a.customer_id = c.customer_id and a.rn = 1
left join {{ ref('state_region') }} r
    on r.state_key = lower(a.state)
