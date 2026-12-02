-- One row per order line, with line amounts calculated.
-- Rows with quantity <= 0 are kept here (for the data quality report) but
-- flagged is_valid = false; the fact table only takes valid rows.
with src as (
    {{ dedupe(source('shop_raw', 'order_items'), 'order_item_id') }}
),

normalised as (
    select
        *,
        {% if var('discount_is_fraction') %}
        discount_pct * 100                                       as discount_pct_raw
        {% else %}
        discount_pct                                             as discount_pct_raw
        {% endif %}
    from src
)

select
    order_item_id,
    order_id,
    product_id,
    quantity,
    case when unit_price > 0 then unit_price end                as unit_price,
    -- missing discount = no discount; impossible discount (<0 or >100) = no discount, flagged
    case when discount_pct_raw between 0 and 100 then discount_pct_raw else 0 end as discount_pct,
    discount_pct_raw is not null
        and discount_pct_raw not between 0 and 100              as is_invalid_discount,
    coalesce(quantity, 0) > 0 and coalesce(unit_price, 0) > 0   as is_valid,
    created_at,
    updated_at,
    _loaded_at
from normalised
