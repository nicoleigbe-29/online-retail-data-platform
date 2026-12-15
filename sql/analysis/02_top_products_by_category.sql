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