# Functions for loading data into the warehouse
from sqlalchemy import MetaData, Table, func, text
from uuid import uuid4

from sqlalchemy.dialects.postgresql import insert

from src.db import warehouse_engine


metadata = MetaData()
BATCH_SIZE = 500

staging_tables = {}
table_names = [
    "addresses",
    "categories",
    "customers",
    "order_items",
    "orders",
    "payments",
    "products",
]

 
primary_keys = {
    "addresses": "address_id",
    "categories": "category_id",
    "customers": "customer_id",
    "order_items": "order_item_id",
    "orders": "order_id",
    "payments": "payment_id",
    "products": "product_id",
}


def get_staging_table(table_name, connection):
    if table_name not in table_names:
        raise ValueError(f"Unknown staging table: {table_name}")

    if table_name not in staging_tables:
        staging_tables[table_name] = Table(
            table_name,
            metadata,
            schema="staging",
            autoload_with=connection
        )

    return staging_tables[table_name]

# Load data into a warehouse table

def load_data(table_name, rows, run_id=None):
    if not rows:
        return 0

    with warehouse_engine.begin() as connection:
        table = get_staging_table(table_name, connection)
        batch_id = run_id or str(uuid4())

        records = [dict(row) for row in rows]

        for record in records:
            record["_batch_id"] = batch_id

        primary_key = primary_keys[table_name]
        total_loaded = 0

        for start in range(0, len(records), BATCH_SIZE):
            batch_records = records[start:start + BATCH_SIZE]

            statement = insert(table).values(batch_records)

            update_columns = {
                column.name: getattr(statement.excluded, column.name)
                for column in table.columns
                if column.name not in (primary_key, "_loaded_at", "_batch_id")
            }

            update_columns["_loaded_at"] = func.now()
            update_columns["_batch_id"] = statement.excluded._batch_id

            statement = statement.on_conflict_do_update(
                index_elements=[table.c[primary_key]],
                set_=update_columns
            )

            result = connection.execute(statement)
            total_loaded += result.rowcount

        return total_loaded


# Start a new ETL pipeline run
def log_run_start(run_id):
    with warehouse_engine.begin() as connection:
        connection.execute(
            text("""
                INSERT INTO etl.run_log (run_id, status)
                VALUES (:run_id, 'running')
            """),
            {"run_id": run_id}
        )


# Record the completion of an ETL pipeline run
def log_run_end(run_id, status, message=None):
    with warehouse_engine.begin() as connection:
        connection.execute(
            text("""
                UPDATE etl.run_log
                SET finished_at = NOW(),
                    status = :status,
                    message = :message
                WHERE run_id = :run_id
            """),
            {
                "run_id": run_id,
                "status": status,
                "message": message
            }

        )  

# Get the last successful load time for a source table
def get_watermark(table_name):
    with warehouse_engine.connect() as connection:
        result = connection.execute(
            text("""
                SELECT last_loaded_at
                FROM etl.watermarks
                WHERE table_name = :table_name
            """),
            {"table_name": table_name}
        )

        row = result.fetchone()

        if row is None:
            return None

        return row[0]  

# Save the latest successful load time for a source table
def update_watermark(table_name, last_loaded_at):
    with warehouse_engine.begin() as connection:
        connection.execute(
            text("""
                INSERT INTO etl.watermarks (table_name, last_loaded_at)
                VALUES (:table_name, :last_loaded_at)
                ON CONFLICT (table_name)
                DO UPDATE SET last_loaded_at = EXCLUDED.last_loaded_at
            """),
            {
                "table_name": table_name,
                "last_loaded_at": last_loaded_at
            }
        )