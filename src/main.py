
# Main entry point for the data pipeline

from uuid import uuid4

from src.extract import extract_data
from src.load import (
    load_data,
    log_run_start,
    log_run_end,
    get_watermark,
    update_watermark
)

# Source tables to extract and load
table_names = [
    "addresses",
    "categories",
    "customers",
    "order_items",
    "orders",
    "payments",
    "products",
]


# Build a query for full or incremental extraction
def build_query(table_name, watermark=None):
    if watermark is None:
        return f"SELECT * FROM shop.{table_name}", {}

    query = f"""
        SELECT *
        FROM shop.{table_name}
        WHERE updated_at > :watermark
    """

    return query, {"watermark": watermark}


# Run the data extraction and loading process
def run_pipeline():
    run_id = str(uuid4())
    log_run_start(run_id)

    try:
        for table_name in table_names:
            watermark = get_watermark(table_name)
            query, params = build_query(table_name, watermark)
            rows = extract_data(query, params)
            loaded_rows = load_data(table_name, rows, run_id)

            if rows:
                last_loaded_at = max(
                    row["updated_at"] for row in rows
                )
                update_watermark(table_name, last_loaded_at)

            print(f"{table_name}: {loaded_rows} rows loaded")

        log_run_end(run_id, "success", "Pipeline completed successfully")

    except Exception as error:
        log_run_end(run_id, "failed", str(error))
        raise


if __name__ == "__main__":
    run_pipeline()
