"""Read from the source, in chunks, inside a READ ONLY transaction."""
from datetime import datetime, timedelta
from typing import Iterator, Optional

import pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import Connection

from config import CHUNK_SIZE, LOOKBACK_MINUTES, SOURCE_SCHEMA, TableConfig


def cursor_expression() -> str:
    # Some rows may have a NULL updated_at (dirty data). Fall back to created_at
    # so those rows are still picked up once instead of being skipped forever.
    return "coalesce(updated_at, created_at)"


def build_query(table: TableConfig, watermark: Optional[datetime]):
    base = f"select * from {SOURCE_SCHEMA}.{table.name}"
    if table.load_type == "full" or watermark is None:
        # Full load, or the first ever incremental run (no watermark yet)
        return text(f"{base} order by {table.primary_key}"), {}
    since = watermark - timedelta(minutes=LOOKBACK_MINUTES)
    sql = (f"{base} where {cursor_expression()} >= :since "
           f"order by {cursor_expression()}, {table.primary_key}")
    return text(sql), {"since": since}


def extract_chunks(conn: Connection, table: TableConfig,
                   watermark: Optional[datetime]) -> Iterator[pd.DataFrame]:
    """
    Yield the table as DataFrames of at most CHUNK_SIZE rows.

    stream_results=True uses a server-side cursor, so even order_items (the
    largest table) is never held in memory all at once.
    """
    # Belt and braces: the user is already read-only, but make the transaction
    # read-only too so this code can never modify the source.
    conn.execute(text("set transaction read only"))
    query, params = build_query(table, watermark)
    streaming = conn.execution_options(stream_results=True, max_row_buffer=CHUNK_SIZE)
    # coerce_float=False keeps NUMERIC values as exact Decimals (money!)
    yield from pd.read_sql(query, streaming, params=params, chunksize=CHUNK_SIZE, coerce_float=False)
