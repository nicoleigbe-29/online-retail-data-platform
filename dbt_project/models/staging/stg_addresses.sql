-- One row per address. Text standardised so "  LAGOS ", "lagos" and "Lagos"
-- become one value; "Edo State" -> "Edo"; country codes -> country names.
with src as (
    {{ dedupe(source('shop_raw', 'addresses'), 'address_id') }}
)
select
    address_id,
    customer_id,
    coalesce({{ clean_code('address_type') }}, 'unknown')       as address_type,
    nullif(trim(address_line), '')                              as address_line,
    {{ clean_name('city') }}                                    as city,
    {{ clean_name("regexp_replace(state, '\\s+state\\s*$', '', 'i')") }} as state,
    case lower(trim(country))
        when 'ng'  then 'Nigeria'
        when 'nga' then 'Nigeria'
        when 'us'  then 'United States'
        when 'usa' then 'United States'
        when 'united states of america' then 'United States'
        when 'uk'  then 'United Kingdom'
        when 'gb'  then 'United Kingdom'
        else {{ clean_name('country') }}
    end                                                         as country,
    nullif(trim(postal_code), '')                               as postal_code,
    coalesce(is_default, false)                                 as is_default,
    created_at,
    updated_at,
    _loaded_at
from src
