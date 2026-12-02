-- Shipping location dimension (Type 1: current values). One row per address.
with addresses as (
    select * from {{ ref('stg_addresses') }}
)

select
    md5('address-' || a.address_id::text)                        as address_sk,
    a.address_id,
    a.customer_id,
    a.address_type,
    a.city,
    coalesce(r.state_name, a.state)                              as state,
    coalesce(r.region, 'Unknown')                                as region,
    coalesce(a.country, r.country)                               as country,
    a.postal_code
from addresses a
left join {{ ref('state_region') }} r
    on r.state_key = lower(a.state)

union all

select '-1', -1, -1, 'unknown', null, null, 'Unknown', null, null
