-- Question 1: How does monthly revenue compare with the previous month?

WITH monthly_revenue AS (
    SELECT
        DATE_TRUNC('month', o.order_date)::date AS revenue_month,
        SUM(
            oi.quantity * oi.unit_price
            * (1 - oi.discount_pct / 100.0)
        ) AS total_revenue
    FROM analytics.stg_orders AS o
    JOIN analytics.stg_order_items AS oi
        ON o.order_id = oi.order_id
   WHERE o.status IN ('pending', 'processing', 'shipped', 'completed')
    GROUP BY DATE_TRUNC('month', o.order_date)::date
),

revenue_comparison AS (
    SELECT
        revenue_month,
        total_revenue,
        LAG(total_revenue) OVER (
            ORDER BY revenue_month
        ) AS previous_month_revenue
    FROM monthly_revenue
)

SELECT
    revenue_month,
    ROUND(total_revenue, 2) AS total_revenue,
    ROUND(previous_month_revenue, 2) AS previous_month_revenue,
    ROUND(
        total_revenue - previous_month_revenue,
        2
    ) AS revenue_change
FROM revenue_comparison
ORDER BY revenue_month;