-- SCD Type 2 product dimension: one row per product VERSION, so a price change
-- keeps the old price for old orders. Category is denormalised in (star schema,
-- not snowflake) because analysts always slice products by category.
with snap as (
    select * from {{ ref('snap_products') }}
)

select
    s.dbt_scd_id                                                 as product_sk,
    s.product_id,
    s.sku,
    s.product_name,
    s.category_id,
    coalesce(c.category_name, 'Uncategorized')                   as category_name,
    s.unit_price                                                 as list_price,
    s.cost_price,
    s.is_invalid_price,
    s.is_cost_above_price,
    s.is_active,
    case when row_number() over (partition by s.product_id order by s.dbt_valid_from) = 1
         then '{{ var("scd_start") }}'::timestamp
         else s.dbt_valid_from end                               as valid_from,
    s.dbt_valid_to                                               as valid_to,
    s.dbt_valid_to = '{{ var("scd_end") }}'::timestamp           as is_current
from snap s
left join {{ ref('stg_categories') }} c
    on c.category_id = s.category_id

union all

select
    '-1', -1, null, 'Unknown product', null, 'Uncategorized', null, null, true, false, false,
    '{{ var("scd_start") }}'::timestamp, '{{ var("scd_end") }}'::timestamp, true
