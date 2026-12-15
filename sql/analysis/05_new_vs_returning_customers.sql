-- Question 5: How many new and returning customers do we have each month?

WITH customer_monthly_orders AS (
    SELECT DISTINCT
        customer_id,
        DATE_TRUNC('month', order_date)::date AS order_month
    FROM analytics.stg_orders
    WHERE status IN ('pending', 'processing', 'shipped', 'completed')
),

customer_history AS (
    SELECT
        customer_id,
        order_month,
        MIN(order_month) OVER (
            PARTITION BY customer_id
        ) AS first_order_month
    FROM customer_monthly_orders
)

SELECT
    order_month,
    COUNT(*) FILTER (
        WHERE order_month = first_order_month
    ) AS new_customers,
    COUNT(*) FILTER (
        WHERE order_month > first_order_month
    ) AS returning_customers,
    COUNT(*) AS active_customers
FROM customer_history
GROUP BY order_month
ORDER BY order_month;