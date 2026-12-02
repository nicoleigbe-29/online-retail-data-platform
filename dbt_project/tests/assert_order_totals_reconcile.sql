-- Data quality monitor (warning, not error): source order totals that do not
-- match the sum of their lines. We report on line items, so these differences
-- do not affect revenue figures, but they are listed in docs/data_quality.md.
{{ config(severity='warn') }}

select o.order_id, o.total_amount, sum(f.net_amount) as lines_total
from {{ ref('stg_orders') }} o
join {{ ref('fact_order_items') }} f on f.order_id = o.order_id
where o.total_amount is not null
group by o.order_id, o.total_amount
having abs(o.total_amount - sum(f.net_amount)) > 1
