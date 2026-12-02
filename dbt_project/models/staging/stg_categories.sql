-- One row per category. Names trimmed and title-cased; empty description -> null.
with src as (
    {{ dedupe(source('shop_raw', 'categories'), 'category_id') }}
)
select
    category_id,
    {{ clean_name('category_name') }}            as category_name,
    nullif(trim(description), '')                as description,
    created_at,
    updated_at,
    _loaded_at
from src
