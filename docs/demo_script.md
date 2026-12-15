# Online Retail Data Platform – Capstone Demo Script

## 1. Introduction (1 minute)

Good day. My project is an Online Retail Data Platform.

The purpose of this project is to extract retail data from a Supabase PostgreSQL database, load it into a local PostgreSQL data warehouse, transform it using dbt, and prepare it for business analysis.

I used Python, pandas, SQLAlchemy, PostgreSQL, and dbt to build the platform.

## 2. Project Architecture (1 minute)

The project follows an ETL and ELT workflow.

- Python handles data extraction and loading.
- PostgreSQL stores the source data and warehouse data.
- The staging layer stores the raw extracted data.
- dbt transforms and cleans the data.
- Snapshots preserve historical changes.
- The analytics layer contains dimensions and fact tables for reporting.

The warehouse uses the staging, etl, stg, snapshots, and analytics schemas.

## 3. Python ETL Pipeline (1 minute)

I used Python with pandas and SQLAlchemy to extract data from the Supabase PostgreSQL source and load it into my local warehouse.

The pipeline supports normal loading, incremental loading, and full refresh.

It also uses watermarks to track changes and a run log to record pipeline execution.

The main execution command is:

`python src/main.py`

## 4. dbt Transformations and Data Quality (2 minutes)

I used dbt to transform the staging data into analytics-ready models.

The project includes staging models, dimension tables, fact tables, and snapshots.

I executed the dbt data tests successfully.

The latest test result was:

- Passed: 9
- Warnings: 0
- Errors: 0

I also executed two snapshots successfully:

- customers_snapshot
- products_snapshot

Both completed without errors. No new records were inserted because no changes were detected during that execution.

## 5. Data Lineage and Documentation (1 minute)

I created a dbt lineage diagram to show how the source data flows through the staging models and into the final analytical models.

I also documented the warehouse entity relationship diagram, table grain, and data quality findings.

These documents explain the structure and reliability of the warehouse.

## 6. SQL Business Analysis (1–2 minutes)

I prepared five SQL business analysis queries:

1. Monthly revenue compared with the previous month.
2. Top five products by category.
3. Customer lifetime value and customer segmentation.
4. Payment success rate by payment method.
5. New versus returning customers by month.

These queries demonstrate how the warehouse can support business reporting and decision-making.

## 7. Conclusion (30 seconds)

In conclusion, this project demonstrates a complete retail data engineering workflow, from extracting and loading source data to transforming, testing, documenting, and preparing data for analysis.

Thank you for watching my demonstration.