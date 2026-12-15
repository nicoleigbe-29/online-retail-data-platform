-- Question 3: What is each customer's lifetime value and segment?

WITH customer_revenue AS (
    SELECT
        c.customer_id,
        c.first_name,
        c.last_name,
        c.email,
        COUNT(DISTINCT o.order_id) AS total_orders,
        COALESCE(
            SUM(
                oi.quantity * oi.unit_price
                * (1 - oi.discount_pct / 100.0)
            ), 0
        ) AS lifetime_value
    FROM analytics.stg_customers AS c
    LEFT JOIN analytics.stg_orders AS o
        ON c.customer_id = o.customer_id
        AND o.status IN ('pending', 'processing', 'shipped', 'completed')
    LEFT JOIN analytics.stg_order_items AS oi
        ON o.order_id = oi.order_id
    GROUP BY
        c.customer_id,
        c.first_name,
        c.last_name,
        c.email
),

customer_segments AS (
    SELECT
        *,
        CASE
            WHEN lifetime_value >= 100000 THEN 'Gold'
            WHEN lifetime_value >= 50000 THEN 'Silver'
            ELSE 'Bronze'
        END AS customer_segment
    FROM customer_revenue
)

SELECT
    customer_id,
    first_name,
    last_name,
    email,
    total_orders,
    ROUND(lifetime_value, 2) AS lifetime_value,
    customer_segment
FROM customer_segments
ORDER BY lifetime_value DESC;