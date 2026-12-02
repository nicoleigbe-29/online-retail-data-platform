-- One row per calendar day, from the start of the year of the first order to
-- the end of next year. date_key is an integer like 20261202.
with bounds as (
    select
        date_trunc('year', coalesce(min(order_date), now()))::date                    as start_date,
        (date_trunc('year', greatest(max(order_date), now())) + interval '2 year - 1 day')::date as end_date
    from {{ ref('stg_orders') }}
),

days as (
    select generate_series(start_date, end_date, interval '1 day')::date as date_day
    from bounds
)

select
    to_char(date_day, 'YYYYMMDD')::int        as date_key,
    date_day,
    extract(year from date_day)::int          as year,
    extract(quarter from date_day)::int       as quarter,
    extract(month from date_day)::int         as month,
    trim(to_char(date_day, 'Month'))          as month_name,
    to_char(date_day, 'YYYY-MM')              as year_month,
    date_trunc('month', date_day)::date       as month_start,
    extract(isodow from date_day)::int        as day_of_week,
    trim(to_char(date_day, 'Day'))            as day_name,
    extract(isodow from date_day) in (6, 7)   as is_weekend
from days
