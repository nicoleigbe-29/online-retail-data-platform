# ONLINE RETAIL DATA PLATFORM
## Capstone Project Demonstration 

### 1. Introduction

Good day, everyone.

My capstone project is titled **Online Retail Data Platform**.

The aim of this project is to build an end-to-end data engineering pipeline that extracts retail data from a Supabase PostgreSQL database, loads it into a local PostgreSQL data warehouse, transforms it using dbt, and prepares it for business analysis.

The project demonstrates how raw retail data can be collected, processed, organised, tested and transformed into useful information for business decision-making.

### 2. Project Architecture and Technologies

The project uses Python for data extraction and loading, PostgreSQL as the database and data warehouse, and dbt for data transformation and testing.

The warehouse is organised into five schemas:

- **Staging:** Stores the raw extracted source data.
- **ETL:** Stores pipeline watermarks and execution logs.
- **STG:** Contains dbt staging views.
- **Snapshots:** Maintains historical records of customers and products.
- **Analytics:** Contains the dimension and fact tables used for analysis.

The source database contains seven retail tables, including customers, products, categories, orders, order items, addresses and payments.

### 3. Python ETL Pipeline

Python was selected for the extraction and loading process, using pandas and SQLAlchemy.

The ETL pipeline connects to the source database using read-only credentials and loads the extracted records into the local PostgreSQL warehouse.

The pipeline supports both initial loading and incremental extraction.

Incremental extraction uses the `updated_at` column to identify records that have changed since the previous run. Watermarks are maintained to track extraction progress, while upsert operations help prevent duplicate records.

The pipeline also records execution details in the ETL run log.

### 4. Data Transformation Using dbt

After loading the raw data, dbt is used to transform and organise it.

The project includes staging models, dimension tables and fact tables.

The dimension tables include:

- dim_customer
- dim_product
- dim_address
- dim_date

The fact tables include:

- fact_orders
- fact_order_items

Two dbt snapshots, `customers_snapshot` and `products_snapshot`, are used to maintain historical records and track changes over time.

The project also includes a seed file for state and region reference data.

### 5. Data Quality and Testing

Data quality is an important part of the project.

Cleaning and standardisation are performed in the dbt staging models.

The current dbt project includes nine data quality tests covering uniqueness and not-null constraints.

The latest test execution completed successfully, with:

- Passed: 9
- Warnings: 0
- Errors: 0

Both customer and product snapshots also executed successfully.

The data quality report documents the issues identified in the source data and the cleaning activities performed.

### 6. Data Lineage and Documentation

The project includes dbt documentation and a data lineage diagram.

The lineage diagram shows how data moves from the source tables through the staging models and into the final analytical models.

Additional documentation includes the warehouse entity relationship diagram, warehouse grain documentation, data quality report, business analysis documentation and pipeline operations guide.

### 7. SQL Business Analysis

Five SQL queries were developed to answer business questions using the analytical warehouse.

The questions cover:

1. Monthly revenue compared with the previous month.
2. The top five products by revenue in each category.
3. Customer lifetime value and customer segmentation.
4. Payment success rate by payment method.
5. New and returning customers each month.

The queries use SQL techniques such as window functions, aggregations and conditional calculations.

The query results were also saved as CSV files for review.

### 8. Conclusion

In conclusion, this project demonstrates an end-to-end data engineering workflow involving data extraction, loading, incremental processing, transformation, historical snapshots, data quality testing and business analysis.

Through this project, I gained practical experience working with Python, PostgreSQL, SQLAlchemy, dbt, Git and GitHub.

The project has helped me understand how data engineering processes can turn raw retail data into structured information that supports business decision-making.

Thank you.