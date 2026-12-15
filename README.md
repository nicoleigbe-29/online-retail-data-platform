# Online Retail Data Platform

## 1. Project Overview

The Online Retail Data Platform is a data engineering project that extracts retail data from a Supabase PostgreSQL database, loads it into a local PostgreSQL data warehouse, transforms it using dbt, and prepares it for business analysis.

The project uses Python for extraction and loading, PostgreSQL for storage, and dbt for data transformation and testing.

## 2. Project Architecture
The warehouse uses the following schemas:

- `staging` – stores extracted raw source data.
- `etl` – stores pipeline watermarks and execution logs.
- `stg` – contains dbt staging views.
- `snapshots` – stores historical customer and product records.
- `analytics` – contains dimension and fact tables.


```mermaid
flowchart TD
    A["Supabase PostgreSQL<br/>Source: shop schema<br/>7 source tables"]
    B["Python ETL<br/>Pandas + SQLAlchemy"]
    C["Local PostgreSQL<br/>Data Warehouse"]
    D["Staging Schema<br/>Raw source data"]
    E["dbt Transformations<br/>Staging models, snapshots<br/>Dimensions and facts"]
    F["Analytics Schema<br/>Business-ready data"]
    G["SQL Business Analysis<br/>5 business questions"]

    A --> B
    B --> C
    C --> D
    D --> E
    E --> F
    F --> G
```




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
│   ├── warehouse_erd.md
│   ├── warehouse_grain.md
│   ├── business_analysis.md
│   ├── demo_script.md
│   ├── capstone_demonstration.md
│   └── pipeline_operations.md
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
python src/main.py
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

The current project includes nine dbt data tests covering uniqueness and not-null constraints.

The latest dbt test execution completed successfully:

- Passed: 9
- Warnings: 0
- Errors: 0

Two dbt snapshots, `customers_snapshot` and `products_snapshot`, also executed successfully.

Further details are documented in `docs/data_quality.md`


## 11. Project Documentation

The following documents provide additional information about the project:

- `docs/warehouse_grain.md` – explains the grain of the warehouse tables.
- `docs/warehouse_erd.md` – shows the warehouse tables and their relationships.
- `docs/data_quality.md` – documents data quality issues, cleaning activities, and test results.
- `docs/business_analysis.md` – explains the five SQL business analysis queries and their business purpose.
- `docs/demo_script.md` – provides the script for demonstrating the project.
- `docs/capstone_demonstration.md` – provides the written capstone project demonstration.
- `docs/pipeline_operations.md` – explains how to run and manage the ETL pipeline.

## 12. Conclusion
This project demonstrates an end-to-end retail data engineering workflow involving extraction, loading, incremental processing, data transformation, historical snapshots, testing and SQL business analysis.