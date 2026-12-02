-- SCD2 sanity: two versions of the same product (or customer) must never be
-- valid at the same moment, otherwise a fact could match twice.
with p as (
    select product_id as id, valid_from, valid_to from {{ ref('dim_product') }} where product_id <> -1
), c as (
    select customer_id as id, valid_from, valid_to from {{ ref('dim_customer') }} where customer_id <> -1
), overlapping as (
    select 'product' as dim, a.id from p a join p b
        on a.id = b.id and a.valid_from < b.valid_from and a.valid_to > b.valid_from
    union all
    select 'customer', a.id from c a join c b
        on a.id = b.id and a.valid_from < b.valid_from and a.valid_to > b.valid_from
)
select * from overlapping
