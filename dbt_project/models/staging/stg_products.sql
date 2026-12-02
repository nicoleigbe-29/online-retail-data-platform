-- One row per product. Prices that cannot be right (<= 0) are set to NULL and
-- flagged rather than guessed; cost above price is flagged but kept.
with src as (
    {{ dedupe(source('shop_raw', 'products'), 'product_id') }}
)
select
    product_id,
    category_id,
    upper(trim(sku))                                            as sku,
    {{ clean_name('product_name') }}                            as product_name,
    case when unit_price > 0 then unit_price end                as unit_price,
    case when cost_price > 0 then cost_price end                as cost_price,
    coalesce(unit_price, 0) <= 0                                as is_invalid_price,
    cost_price > unit_price                                     as is_cost_above_price,
    coalesce(is_active, true)                                   as is_active,
    created_at,
    updated_at,
    _loaded_at
from src
