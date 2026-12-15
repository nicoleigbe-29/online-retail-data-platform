# Data Quality Report

## 1. Introduction

This document describes the data quality checks and cleaning activities performed in the Online Retail Data Platform.

The source data comes from the Supabase PostgreSQL database, using the `shop` schema. The original source data is preserved in the warehouse staging layer, while cleaning and standardisation are performed using dbt.

## 2. Data Quality Issues Identified

The source data contains several quality issues, including:

- Missing customer email addresses.
- Inconsistent capitalisation and spacing in text fields.
- Inconsistent order status values.
- Some order totals that do not reconcile with the sum of their order item values.
- Potentially incomplete or inconsistent customer contact information.

## 3. Data Cleaning and Transformation

The following cleaning activities were implemented:

- Customer names are trimmed and converted to proper case.
- Customer email addresses are trimmed and converted to lowercase.
- Empty email values are converted to NULL.
- Address text fields are trimmed and standardised.
- Product SKUs are converted to uppercase.
- Payment methods and payment statuses are converted to lowercase.
- Order statuses are standardised using the order status mapping seed.

## 4. Data Quality Tests

Nine dbt data tests were implemented and passed successfully.

The tests check:

- Customer IDs are unique and not null.
- Product IDs are unique and not null.
- Order IDs are unique and not null.
- Order statuses are not null.
- Order item IDs are unique and not null.

The latest dbt test run completed successfully:

- PASS: 9
- WARN: 0
- ERROR: 0
- SKIP: 0
- TOTAL: 9

All nine data tests passed, confirming that the configured uniqueness and not-null constraints are working correctly.

## 5. Incremental Loading and Duplicate Prevention

The Python ETL pipeline uses the `updated_at` column to identify records that have changed.

Watermarks are stored in the `etl.watermarks` table, while pipeline execution details are recorded in `etl.run_log`.

The staging tables use upsert operations to prevent duplicate records during repeated loads.


## 6. Source Data Limitations

Missing customer emails are retained as NULL rather than being invented.

Order total reconciliation differences may occur because source order totals and calculated order item values do not always agree.

These differences should be investigated rather than silently changing the original source values.

## 7. Conclusion
The platform implements data extraction, staging, cleaning, transformation, testing and incremental loading.

The dbt tests and successful pipeline runs provide evidence that the implemented data quality controls are working.

## 8. Snapshot Execution Results

The dbt snapshot command was executed successfully using the following snapshots:

- `customers_snapshot`
- `products_snapshot`

Execution results:

- Passed: 2
- Warnings: 0
- Errors: 0
- Skipped: 0
- Total: 2

Both snapshots completed successfully.

The execution returned `INSERT 0 0` for both snapshots, indicating that no new historical records were inserted during this run because no new changes were detected.

This confirms that the snapshot execution completed successfully.