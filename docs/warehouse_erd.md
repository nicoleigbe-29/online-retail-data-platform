# Warehouse Entity Relationship Diagram (ERD)

## 1. Overview

The warehouse uses a dimensional model consisting of four dimension tables and two fact tables. The dimensions provide descriptive information, while the fact tables store business transactions and measurable values.

## 2. Entity Relationship Diagram

```mermaid
erDiagram
    DIM_CUSTOMER ||--o{ FACT_ORDERS : "customer_key"
    DIM_DATE ||--o{ FACT_ORDERS : "date_key"
    DIM_ADDRESS ||--o{ FACT_ORDERS : "address_key"

    DIM_CUSTOMER ||--o{ FACT_ORDER_ITEMS : "customer_key"
    DIM_PRODUCT ||--o{ FACT_ORDER_ITEMS : "product_key"
    DIM_DATE ||--o{ FACT_ORDER_ITEMS : "date_key"

    FACT_ORDERS ||--o{ FACT_ORDER_ITEMS : "order_id"

    DIM_CUSTOMER {
        varchar customer_key PK
        bigint customer_id
        varchar first_name
        varchar last_name
        varchar email
    }

    DIM_PRODUCT {
        varchar product_key PK
        bigint product_id
        integer category_id
        varchar sku
        varchar product_name
    }

    DIM_ADDRESS {
        varchar address_key PK
        bigint address_id
        bigint customer_id
        varchar city
        varchar state
        varchar country
    }

    DIM_DATE {
        integer date_key PK
        date date_day
        integer year
        integer month
        integer quarter
    }

    FACT_ORDERS {
        bigint order_id PK
        varchar customer_key FK
        integer date_key FK
        varchar address_key FK
        numeric total_amount
        varchar status
    }

  
   FACT_ORDER_ITEMS {
       bigint order_item_id PK
       bigint order_id FK
       varchar product_key FK
       varchar customer_key FK
       integer date_key FK
       integer quantity
       numeric unit_price
       numeric discount_pct
       numeric net_amount
       timestamptz created_at
       timestamptz updated_at
   

    }
```

## 3. Table Grain

| Table | Grain |
|---|---|
| dim_customer | One row per customer |
| dim_product | One row per product |
| dim_address | One row per address |
| dim_date | One row per calendar date |
| fact_orders | One row per order |
| fact_order_items | One row per order item |

## 4. Key Relationships

- `dim_customer` connects customers to their orders and order items.
- `dim_product` describes the products purchased in each order item.
- `dim_address` provides shipping address information for orders.
- `dim_date` supports analysis by day, month, quarter and year.
- `fact_orders` stores order-level information.
- `fact_order_items` stores item-level quantities, prices, discounts and calculated net amounts.

## 5. Surrogate Keys

The dimension tables use MD5-generated keys as surrogate keys. These keys connect the fact tables to their corresponding dimensions.

The original source IDs are also retained for traceability.

## 6. Business Use

This dimensional model supports sales reporting, customer lifetime value analysis, product performance analysis and time-based revenue reporting.