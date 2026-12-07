-- =====================================================================
-- Part E: Business questions, answered from the ANALYTICS star schema only.
--
-- Revenue definition used throughout:
--   net_amount = quantity * unit_price * (1 - discount_pct / 100)
--   counted only when is_revenue = true (status pending/processing/shipped/
--   delivered; cancelled and returned orders are excluded).
--
-- The "Interpretation" lines are written from the results of the most
-- recent run. Re-run the queries on the real data and update them.
-- =====================================================================


-- ---------------------------------------------------------------------
-- Q1. Monthly revenue and month-over-month change (CTE + LAG)
-- ---------------------------------------------------------------------
with monthly as (
    select
        d.month_start,
        d.year_month,
        sum(f.net_amount)                                   as revenue
    from analytics.fact_order_items f
    join analytics.dim_date d on d.date_key = f.order_date_key
    where f.is_revenue
    group by d.month_start, d.year_month
)
select
    year_month,
    round(revenue, 2)                                       as revenue,
    round(lag(revenue) over (order by month_start), 2)      as prev_month_revenue,
    round(revenue - lag(revenue) over (order by month_start), 2) as change,
    round(100.0 * (revenue - lag(revenue) over (order by month_start))
          / nullif(lag(revenue) over (order by month_start), 0), 1) as change_pct,
    -- the current month is still running: do not read its drop as a decline
    month_start = date_trunc('month', current_date)::date   as is_partial_month
from monthly
order by month_start;
-- Interpretation: Revenue grows from 3.39M in Feb to a peak of 9.50M in Oct, with small dips in Mar, May and Sep. Nov falls 28.8% to 6.76M. Jan (0.39M) is low because the data starts in late January, and Dec (0.17M, -97.5%) is only a partial month, so it is not a real decline.


-- ---------------------------------------------------------------------
-- Q2. Top 5 products by revenue within each category (window ranking)
-- Products are ranked by product_id, not product version, so a price change
-- does not split one product into two rows.
-- ---------------------------------------------------------------------
with product_revenue as (
    select
        p.category_name,
        p.product_id,
        max(p.product_name) filter (where p.is_current)     as product_name,
        sum(f.net_amount)                                   as revenue,
        sum(f.quantity)                                     as units_sold
    from analytics.fact_order_items f
    join analytics.dim_product p on p.product_sk = f.product_sk
    where f.is_revenue
      and p.product_id <> -1                                -- skip the "unknown product" member
    group by p.category_name, p.product_id
),
ranked as (
    select
        *,
        dense_rank() over (partition by category_name order by revenue desc) as rank_in_category
    from product_revenue
)
select category_name, rank_in_category, product_id, product_name,
       round(revenue, 2) as revenue, units_sold
from ranked
where rank_in_category <= 5
order by category_name, rank_in_category;
-- Interpretation:  in the categories checked, Electronics leads (smart Watch 4.52M,Bluetooth speaker 2.73M), then Fashion (Canvas Sneakers 2.51M) and Beauty (Electronic shaver 1.86M). Book earn least (top product 612k).


-- ---------------------------------------------------------------------
-- Q3. Customer lifetime value and tier (NTILE)
-- Counted per PERSON (master_customer_id), so the same person's duplicate
-- accounts are added together. Tiers: top third Gold, middle Silver,
-- bottom Bronze, by lifetime revenue.
-- ---------------------------------------------------------------------
with ltv as (
    select
        c.master_customer_id,
        count(distinct f.order_id)                          as orders,
        min(f.order_date)::date                             as first_order,
        max(f.order_date)::date                             as last_order,
        sum(f.net_amount)                                   as lifetime_value
    from analytics.fact_order_items f
    join analytics.dim_customer c on c.customer_sk = f.customer_sk
    where f.is_revenue
      and c.customer_id <> -1
    group by c.master_customer_id
),
tiered as (
    select *, ntile(3) over (order by lifetime_value desc) as tile
    from ltv
)
select
    t.master_customer_id,
    cur.full_name,
    cur.city,
    t.orders,
    t.first_order,
    t.last_order,
    round(t.lifetime_value, 2)                              as lifetime_value,
    case t.tile when 1 then 'Gold' when 2 then 'Silver' else 'Bronze' end as tier
from tiered t
left join analytics.dim_customer cur
    on cur.customer_id = t.master_customer_id and cur.is_current
order by t.lifetime_value desc;

-- Tier summary (handy for the demo)
with ltv as (
    select c.master_customer_id, sum(f.net_amount) as lifetime_value
    from analytics.fact_order_items f
    join analytics.dim_customer c on c.customer_sk = f.customer_sk
    where f.is_revenue and c.customer_id <> -1
    group by c.master_customer_id
),
tiered as (
    select *, case ntile(3) over (order by lifetime_value desc)
                when 1 then 'Gold' when 2 then 'Silver' else 'Bronze' end as tier
    from ltv
)
select tier, count(*) as customers, round(min(lifetime_value), 2) as min_ltv,
       round(avg(lifetime_value), 2) as avg_ltv, round(sum(lifetime_value), 2) as total_ltv,
       round(100.0 * sum(lifetime_value) / sum(sum(lifetime_value)) over (), 1) as pct_of_revenue
from tiered
group by tier
order by min(lifetime_value) desc;
-- Interpretation: The top third (Gold, 100 customers) brings 55.8% of revenue, silver 30% and Bronze 13.7%. A Gold customer is worth about 356k on average, four times a Bronze one (88k).


-- ---------------------------------------------------------------------
-- Q4. Payment success rate by payment method
-- success rate = successful attempts / completed attempts
--   successful: status success or refunded (money was captured)
--   completed:  success, refunded or failed (pending/unknown are left out,
--               because their outcome is not known yet)
-- ---------------------------------------------------------------------
select
    payment_method,
    count(*)                                                as attempts,
    count(*) filter (where is_completed_attempt)            as completed_attempts,
    count(*) filter (where is_successful)                   as successful,
    count(*) filter (where payment_status = 'failed')       as failed,
    round(100.0 * count(*) filter (where is_successful)
          / nullif(count(*) filter (where is_completed_attempt), 0), 1) as success_rate_pct
from analytics.fact_payments
group by payment_method
order by success_rate_pct desc;
-- Interpretation: bank transfer succeeds most (88.3%) and card least (83.5%). All five methods are within 5 points, so no method is clearly unreliable.


-- ---------------------------------------------------------------------
-- Q5. New vs returning customers per month
-- A customer (person) is NEW in the month of their first order and
-- RETURNING in any later month in which they order again.
-- All customers with valid order lines are counted, including cancelled orders where valid lines exist. Orders without valid fact lines are not represented.

-- ---------------------------------------------------------------------
with customer_months as (
    select distinct
        c.master_customer_id,
        d.month_start
    from analytics.fact_order_items f
    join analytics.dim_customer c on c.customer_sk = f.customer_sk
    join analytics.dim_date d     on d.date_key = f.order_date_key
    where c.customer_id <> -1
),
first_month as (
    select master_customer_id, min(month_start) as first_month
    from customer_months
    group by master_customer_id
)
select
    to_char(cm.month_start, 'YYYY-MM')                      as year_month,
    count(*) filter (where cm.month_start = fm.first_month) as new_customers,
    count(*) filter (where cm.month_start > fm.first_month) as returning_customers,
    count(*)                                                as active_customers,
    round(100.0 * count(*) filter (where cm.month_start > fm.first_month) / count(*), 1) as returning_pct
from customer_months cm
join first_month fm using (master_customer_id)
group by cm.month_start
order by cm.month_start; 
-- Interpretation: New customers peak in February (55) and decline to 11 in November. By November, returning customers make up 89% of active customers. December is only a partial month.