-- Every line in the fact must have positive quantity and price, a discount
-- between 0 and 100, and net = gross - discount (to the cent).
select *
from {{ ref('fact_order_items') }}
where quantity <= 0
   or unit_price <= 0
   or discount_pct not between 0 and 100
   or net_amount < 0
   or abs(gross_amount - discount_amount - net_amount) > 0.01
