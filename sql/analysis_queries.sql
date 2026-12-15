]633;E;for file in sql/analysis/0*.sql\x3b do     cat "$file"\x3b     printf '\\n\\n'\x3b done > sql/analysis_queries.sql;d5b1645f-9da2-4706-95d0-1e1c7a44db74]633;C-- Question 1: How does monthly revenue compare with the previous month?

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

-- Question 2: What are the top five products by revenue in each category?

WITH product_revenue AS (
    SELECT
        c.category_name,
        p.product_name,
        SUM(
            oi.quantity * oi.unit_price
            * (1 - oi.discount_pct / 100.0)
        ) AS total_revenue
    FROM analytics.stg_order_items AS oi
    JOIN analytics.stg_products AS p
        ON oi.product_id = p.product_id
    JOIN analytics.stg_categories AS c
        ON p.category_id = c.category_id
    JOIN analytics.stg_orders AS o
        ON oi.order_id = o.order_id
    WHERE o.status IN ('pending', 'processing', 'shipped', 'completed')
    GROUP BY
        c.category_name,
        p.product_name
),

ranked_products AS (
    SELECT
        category_name,
        product_name,
        total_revenue,
        ROW_NUMBER() OVER (
            PARTITION BY category_name
            ORDER BY total_revenue DESC
        ) AS product_rank
    FROM product_revenue
)

SELECT
    category_name,
    product_name,
    ROUND(total_revenue, 2) AS total_revenue,
    product_rank
FROM ranked_products
WHERE product_rank <= 5
ORDER BY category_name, product_rank;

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

-- Question 4: What is the payment success rate by payment method?

SELECT
    payment_method,
    COUNT(*) AS total_payments,

    COUNT(*) FILTER (
        WHERE payment_status = 'successful'
    ) AS successful_payments,

    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE payment_status = 'successful'
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS success_rate_pct

FROM analytics.stg_payments
GROUP BY payment_method
ORDER BY success_rate_pct DESC;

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

