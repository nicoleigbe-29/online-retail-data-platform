"""Write to the warehouse staging schema, idempotently."""
from datetime import datetime
from typing import List, Optional

import pandas as pd
from psycopg2.extras import execute_values
from sqlalchemy import text
from sqlalchemy.engine import Connection, Engine

from config import DDL_FILE, STAGING_SCHEMA, TableConfig
from logger import get_logger

log = get_logger()
PAGE_SIZE = 1000


def ensure_warehouse_objects(engine: Engine) -> None:
    """Create schemas, staging tables and control tables if missing (idempotent)."""
    with engine.begin() as conn:
        conn.exec_driver_sql(DDL_FILE.read_text())


def staging_columns(conn: Connection, table: str) -> List[str]:
    rows = conn.execute(text(
        "select column_name from information_schema.columns "
        "where table_schema = :s and table_name = :t and column_name not like '\\_%' "
        "order by ordinal_position"), {"s": STAGING_SCHEMA, "t": table}).scalars().all()
    if not rows:
        raise RuntimeError(f"{STAGING_SCHEMA}.{table} does not exist. Check sql/warehouse_ddl.sql")
    return list(rows)


def align_columns(df: pd.DataFrame, target_cols: List[str], table: str) -> pd.DataFrame:
    """Keep only the columns staging knows about; warn on drift in either direction."""
    extra = [c for c in df.columns if c not in target_cols]
    missing = [c for c in target_cols if c not in df.columns]
    if extra:
        log.warning("%s: source has new column(s) %s not in staging; ignored. Update the DDL.", table, extra)
    if missing:
        log.warning("%s: source is missing column(s) %s; loaded as NULL.", table, missing)
        for c in missing:
            df[c] = None
    return df[target_cols]


def to_records(df: pd.DataFrame) -> list:
    """DataFrame -> list of tuples with NaN/NaT turned into SQL NULL."""
    clean = df.astype(object).where(pd.notna(df), None)
    return list(clean.itertuples(index=False, name=None))


def truncate(conn: Connection, table: str) -> None:
    conn.execute(text(f"truncate table {STAGING_SCHEMA}.{table}"))


def write_chunk(conn: Connection, table: TableConfig, df: pd.DataFrame,
                cols: List[str], run_id: str) -> int:
    """
    INSERT ... ON CONFLICT (pk) DO UPDATE.

    * new primary key        -> inserted
    * existing, changed row  -> updated
    * existing, same updated_at -> skipped (WHERE clause), so a re-run of the
      same window changes nothing and creates no duplicates.
    Returns the number of rows actually inserted or updated.
    """
    if df.empty:
        return 0
    df = align_columns(df, cols, table.name)
    # Defensive: never send the same key twice in one statement
    df = df.drop_duplicates(subset=[table.primary_key], keep="last")

    all_cols = cols + ["_loaded_at", "_batch_id"]
    col_list = ", ".join(all_cols)
    updates = ", ".join(f"{c} = excluded.{c}" for c in all_cols if c != table.primary_key)
    sql = (
        f"insert into {STAGING_SCHEMA}.{table.name} ({col_list}) values %s "
        f"on conflict ({table.primary_key}) do update set {updates} "
        f"where {STAGING_SCHEMA}.{table.name}.updated_at is distinct from excluded.updated_at"
    )
    now = datetime.now().astimezone()
    records = [r + (now, run_id) for r in to_records(df)]

    written = 0
    raw = conn.connection.driver_connection   # psycopg2 connection, same transaction
    with raw.cursor() as cur:
        for i in range(0, len(records), PAGE_SIZE):
            page = records[i:i + PAGE_SIZE]
            execute_values(cur, sql, page, page_size=len(page))
            written += cur.rowcount
    return written


# ---------------------------------------------------------------- watermarks

def get_watermark(conn: Connection, table: str) -> Optional[datetime]:
    return conn.execute(text("select last_cursor from etl.watermarks where table_name = :t"),
                        {"t": table}).scalar_one_or_none()


def set_watermark(conn: Connection, table: str, cursor: datetime, run_id: str) -> None:
    conn.execute(text(
        "insert into etl.watermarks (table_name, last_cursor, last_success_at, last_run_id) "
        "values (:t, :c, now(), :r) "
        "on conflict (table_name) do update set last_cursor = greatest(etl.watermarks.last_cursor, excluded.last_cursor), "
        "last_success_at = now(), last_run_id = excluded.last_run_id"),
        {"t": table, "c": cursor, "r": run_id})


def reset_watermarks(engine: Engine, tables: List[str]) -> None:
    with engine.begin() as conn:
        conn.execute(text("delete from etl.watermarks where table_name = any(:t)"), {"t": tables})


# ------------------------------------------------------------------ run log

def log_run_start(engine: Engine, run_id: str, table: TableConfig, attempt: int,
                  watermark_from: Optional[datetime]) -> int:
    with engine.begin() as conn:
        return conn.execute(text(
            "insert into etl.pipeline_run_log (run_id, table_name, load_type, status, attempt, watermark_from) "
            "values (:r, :t, :lt, 'running', :a, :w) returning id"),
            {"r": run_id, "t": table.name, "lt": table.load_type, "a": attempt, "w": watermark_from}).scalar_one()


def log_run_end(engine: Engine, log_id: int, status: str, rows_read: int, rows_loaded: int,
                watermark_to: Optional[datetime] = None, error: Optional[str] = None) -> None:
    # Separate transaction from the data load, so a FAILED status is kept
    # even though the data transaction rolled back.
    with engine.begin() as conn:
        conn.execute(text(
            "update etl.pipeline_run_log set status = :s, finished_at = now(), rows_read = :rr, "
            "rows_loaded = :rl, watermark_to = :w, error_message = :e where id = :id"),
            {"s": status, "rr": rows_read, "rl": rows_loaded, "w": watermark_to,
             "e": (error or "")[:2000] or None, "id": log_id})
