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