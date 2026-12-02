-- One row per customer_id, cleaned.
-- Duplicate people (same email registered under several customer_ids) are kept,
-- but all of them point to one master_customer_id (the oldest id) so that
-- lifetime value and new-vs-returning are counted per PERSON, not per account.
with src as (
    {{ dedupe(source('shop_raw', 'customers'), 'customer_id') }}
),

cleaned as (
    select
        customer_id,
        {{ clean_name('first_name') }}                          as first_name,
        {{ clean_name('last_name') }}                           as last_name,
        nullif(lower(trim(email)), '')                          as email,
        -- keep digits and a leading +, drop spaces / dashes / brackets
        nullif(regexp_replace(trim(phone), '[^0-9+]', '', 'g'), '') as phone,
        case when signup_date > current_date then null
             else coalesce(signup_date, created_at::date) end   as signup_date,
        coalesce(is_active, true)                               as is_active,
        created_at,
        updated_at,
        _loaded_at
    from src
)

select
    *,
    case when email is null then customer_id
         else min(customer_id) over (partition by email) end   as master_customer_id,
    email is not null
        and count(*) over (partition by email) > 1              as is_duplicate_email,
    trim(concat_ws(' ', first_name, last_name))                 as full_name
from cleaned
