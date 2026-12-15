# Online Retail Data Platform

## 1. Project Overview

The Online Retail Data Platform is a data engineering project that extracts retail data from a Supabase PostgreSQL database, loads it into a local PostgreSQL data warehouse, transforms it using dbt, and prepares it for business analysis.

The project uses Python for extraction and loading, PostgreSQL for storage, and dbt for data transformation and testing.

## 2. Project Architecture

The platform follows this data flow:

**Supabase Source Database → Python ETL Pipeline → PostgreSQL Warehouse → dbt Transformations → Analytics Tables → SQL Analysis**

The source database uses the `shop` schema and contains seven tables:

- addresses
- categories
- customers
- order_items
- orders
- payments
- products

The warehouse uses the following schemas:

- `staging` – stores extracted source data.
- `etl` – stores pipeline watermarks and execution logs.
- `analytics` – contains transformed staging views, dimensions and fact tables.
- `snapshots` – stores historical customer and product records.

## 3. Technologies Used

- Python 3.11
- pandas
- SQLAlchemy
- PostgreSQL
- dbt Core
- dbt PostgreSQL adapter
- Git and GitHub

## 4. Project Structure

```text
retail-data-platform-independent/
│
├── src/
│   ├── config.py
│   ├── db.py
│   ├── extract.py
│   ├── load.py
│   └── main.py
│
├── sql/
│   ├── 01_create_staging.sql
│   ├── 02_create_etl_tracking.sql
│   └── analysis/
│
├── dbt_project/
│   ├── models/
│   │   ├── staging/
│   │   └── marts/
│   ├── snapshots/
│   └── seeds/
│
├── docs/
│   ├── data_quality.md
│   └── warehouse_grain.md
│
├── tests/
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## 5. Database Configuration

Create a local PostgreSQL database named `retail_dw_independent`.

Create a `.env` file in the project root using `.env.example` as a guide.

The environment file contains the source and warehouse database connection settings.

The source database is accessed using read-only credentials. All warehouse writes are performed in the local PostgreSQL database.

Never commit `.env` or expose database passwords.

The dbt profile is configured in `~/.dbt/profiles.yml` using the `retail_analytics` profile.

## 6. Installation and Setup

Create and activate a Python virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install the project dependencies:

```bash
pip install -r requirements.txt
```

Run the SQL scripts in pgAdmin to create the staging tables and ETL tracking tables:

1. `sql/01_create_staging.sql`
2. `sql/02_create_etl_tracking.sql`

## 7. Running the Python ETL Pipeline

Run the pipeline from the project root:

```bash
python -m src.main
```

The pipeline:

- Extracts data from the seven source tables.
- Loads records into the warehouse staging schema.
- Uses `updated_at` watermarks to identify changed records.
- Uses upsert operations to prevent duplicate records.
- Records pipeline execution details in `etl.run_log`.

The first run loads the source records. Subsequent runs check for changes.

## 8. Running dbt

Check the dbt connection:

```bash
dbt debug --project-dir dbt_project --profiles-dir ~/.dbt
```

Build the dbt project:

```bash
dbt build --project-dir dbt_project --profiles-dir ~/.dbt
```

The dbt project includes staging models, dimension tables, fact tables, snapshots, a seed and data quality tests.

The warehouse includes:

**Dimension tables**
- dim_customer
- dim_product
- dim_address
- dim_date

**Fact tables**
- fact_orders
- fact_order_items

## 9. SQL Business Analysis

Five SQL analysis questions are included in `sql/analysis/`:

1. Monthly revenue compared with the previous month.
2. Top five products by revenue in each category.
3. Customer lifetime value and customer segmentation.
4. Payment success rate by payment method.
5. New and returning customers each month.

The query results are saved as CSV files alongside the SQL queries.

## 10. Data Quality and Testing

Data cleaning is performed in dbt staging models.

The project includes nine dbt data tests covering uniqueness and not-null checks on important identifiers and order status.

The complete dbt build completed successfully with 25 passing operations and no warnings or errors.

Further details are documented in `docs/data_quality.md`.

## 11. Warehouse Documentation

The warehouse table grain and table relationships are documented in:

`docs/warehouse_grain.md`

## 12. Conclusion

This project demonstrates an end-to-end retail data engineering workflow involving extraction, loading, incremental processing, data transformation, historical snapshots, testing and SQL business analysis.