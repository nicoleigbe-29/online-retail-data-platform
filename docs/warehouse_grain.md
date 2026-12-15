# Warehouse Table Grain Documentation

## 1. Introduction

This document explains the grain of the main tables in the Online Retail Data Platform warehouse.

Grain describes what one row represents in a database table.

## 2. Staging Tables

The staging schema contains raw data extracted from the source Supabase database.

| Table | Grain |
|---|---|
| addresses | One row per address |
| categories | One row per product category |
| customers | One row per customer |
| order_items | One row per order item |
| orders | One row per order |
| payments | One row per payment |
| products | One row per product |

## 3. Dimension Tables

| Table | Grain |
|---|---|
| dim_customer | One row per customer |
| dim_product | One row per product |
| dim_address | One row per address |
| dim_date | One row per calendar date |

## 4. Fact Tables

| Table | Grain |
|---|---|
| fact_orders | One row per order |
| fact_order_items | One row per order item |

## 5. Fact Table Measures

The fact_orders table stores order-level information, including total order amount.

The fact_order_items table stores order-item-level information, including quantity, unit price, discount percentage and calculated net amount.

Net amount is calculated as:

quantity × unit_price × (1 − discount_pct / 100)

## 6. Keys and Relationships

The dimension tables use generated MD5-based surrogate keys.

The fact tables reference the relevant dimensions using their surrogate keys and retain their original source identifiers where applicable.

## 7. Conclusion

The warehouse uses separate staging, dimension and fact tables to organise retail data for reporting and analysis.