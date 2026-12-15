# Pipeline Operations Guide

## 1. Introduction

This document explains how to operate the Online Retail Data Platform, including checking database connections, running the Python ETL pipeline, performing full refreshes and building the dbt project.

## 2. Environment Setup

Before running the pipeline:

1. Open the project directory in Terminal.
2. Activate the Python virtual environment:

```bash
source .venv/bin/activate
```

3. Ensure the `.env` file contains the required source and warehouse database connection settings.
4. Confirm that PostgreSQL is running.

## 3. Check Database Connections

Run the connection check:

```bash
python -m src.main --check
```

This checks whether the application can connect to the required databases.

## 4. Run the ETL Pipeline

Run the normal pipeline:

```bash
python -m src.main
```

The pipeline extracts records from the source database and loads them into the local warehouse staging schema.

Incremental extraction uses `updated_at` watermarks to identify changed records and avoid unnecessary full reloads.

## 5. Perform a Full Refresh

To reload the source data from the beginning, run:

```bash
python -m src.main --full-refresh
```

This option resets the extraction watermarks before reloading the source data.

## 6. Build the dbt Project

Check the dbt connection:

```bash
dbt debug --project-dir dbt_project --profiles-dir ~/.dbt
```

Build models, snapshots, seeds and tests:

```bash
dbt build --project-dir dbt_project --profiles-dir ~/.dbt
```

## 7. Generate dbt Documentation

Generate the dbt documentation:

```bash
dbt docs generate --project-dir dbt_project --profiles-dir ~/.dbt
```

Serve the documentation locally:

```bash
dbt docs serve --project-dir dbt_project --profiles-dir ~/.dbt
```

The documentation provides model descriptions and data lineage.

## 8. Security and Operational Notes

- Keep database credentials in the `.env` file.
- Never commit `.env` or expose database passwords.
- Use read-only credentials when accessing the source database.
- Perform warehouse writes only in the local PostgreSQL database.
- Review pipeline logs and dbt test results after execution.

## 9. Conclusion

These operational steps provide a repeatable process for checking connections, extracting and loading data, transforming warehouse models, testing data quality and reviewing dbt documentation.