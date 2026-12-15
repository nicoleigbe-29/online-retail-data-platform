# Business Analysis – Online Retail Data Platform

## 1. Introduction

This document describes the five SQL business analysis queries developed for the Online Retail Data Platform.

The queries use data in the analytics schema to answer important business questions about revenue, product performance, customer value, payment performance, and customer retention.

The analysis uses PostgreSQL SQL features such as Common Table Expressions (CTEs), aggregate functions, window functions, and conditional filtering.

## 2. Monthly Revenue Compared with the Previous Month

**SQL file:** `01_monthly_revenue.sql`

**Business question:** How does monthly revenue compare with the previous month?

This query calculates monthly retail revenue using order item quantities, unit prices, and discounts.

It uses the `LAG()` window function to retrieve the previous month's revenue and calculate the difference between the two months.

**Business purpose:**

- Monitor monthly revenue performance.
- Identify increases or decreases in sales.
- Support revenue planning and business decisions.

## 3. Top Five Products by Category

**SQL file:** `02_top_products_by_category.sql`

**Business question:** What are the top five products by revenue in each category?

This query calculates product revenue and ranks products within each category using the `ROW_NUMBER()` window function.

Only the five highest-ranked products in each category are returned.

**Business purpose:**

- Identify the best-performing products.
- Compare product performance across categories.
- Support inventory and sales planning.

## 4. Customer Lifetime Value and Segmentation

**SQL file:** `03_customer_lifetime_value.sql`

**Business question:** What is each customer's lifetime value and segment?

This query calculates each customer's total orders and lifetime revenue.

Customers are grouped into three segments using their lifetime value:

- Gold: lifetime value of 100,000 or more.
- Silver: lifetime value of 50,000 or more but below 100,000.
- Bronze: lifetime value below 50,000.

**Business purpose:**

- Identify high-value customers.
- Understand customer purchasing behaviour.
- Support customer retention and marketing strategies.

## 5. Payment Success Rate by Payment Method

**SQL file:** `04_payment_success_rate.sql`

**Business question:** What is the payment success rate by payment method?

This query calculates the total number of payments, successful payments, and success rate percentage for each payment method.

It uses conditional aggregation and `NULLIF()` to avoid division by zero.

**Business purpose:**

- Compare payment method performance.
- Identify payment methods with lower success rates.
- Help the business investigate payment issues.

## 6. New versus Returning Customers

**SQL file:** `05_new_vs_returning_customers.sql`

**Business question:** How many new and returning customers do we have each month?

This query identifies each customer's first order month and compares it with subsequent order months.

It calculates the number of new customers, returning customers, and active customers for each month.

**Business purpose:**

- Monitor customer acquisition.
- Measure customer retention.
- Understand changes in the active customer base.

## 7. Revenue Calculation and Order Status

The revenue calculations use:

`quantity * unit_price * (1 - discount_pct / 100.0)`

The revenue and customer analysis queries include orders with the statuses pending, processing, shipped, and completed.

These four order statuses are used consistently in the revenue and customer activity queries (Questions 1, 2, 3 and 5). This provides a consistent basis for the analysis.

## 8. Analysis Results

The SQL analysis folder contains a corresponding CSV results file for each of the five queries.

Each CSV file contains the saved output of its corresponding SQL query. These results can be reviewed alongside the SQL statements to support business analysis and interpretation.

## 9. Conclusion

The five SQL queries demonstrate how the Online Retail Data Platform can transform warehouse data into useful business information.

Together, they support revenue monitoring, product analysis, customer segmentation, payment monitoring, and customer retention analysis.