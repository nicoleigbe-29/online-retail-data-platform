"""
Extract the shop tables from the source and load them into warehouse staging.

    python src/main.py                    # normal run (full + incremental)
    python src/main.py --check            # only test the source connection
    python src/main.py --tables orders payments
    python src/main.py --full-refresh     # forget watermarks, reload everything

Exit code 0 = every table succeeded, 1 = at least one table failed.
"""
import argparse
import sys
import time
import uuid
from datetime import datetime

from sqlalchemy.engine import Engine

import db
from config import CHUNK_SIZE, TABLES, TABLES_BY_NAME, TableConfig
from extract import extract_chunks
from load import (ensure_warehouse_objects, get_watermark, log_run_end, log_run_start,
                  reset_watermarks, set_watermark, staging_columns, truncate, write_chunk)
from logger import get_logger

log = get_logger()


def max_cursor(df, current):
    """Highest coalesce(updated_at, created_at) seen so far."""
    col = df["updated_at"].fillna(df["created_at"]) if "updated_at" in df else df ["created_at"]
    m = col.max()
    if m is None or m != m:          # None or NaT
        return current
    m = m.to_pydatetime() if hasattr(m, "to_pydatetime") else m
    return m if current is None or m > current else current


def load_table(table: TableConfig, src: Engine, wh: Engine, run_id: str):
    def _attempt(attempt: int = 1):
        with wh.connect() as c:
            watermark = None if table.load_type == "full" else get_watermark(c, table.name)
            log_id = log_run_start(wh, run_id, table, attempt, watermark)
            mode = "FULL" if table.load_type == "full" else (
            f"INCREMENTAL since {watermark:%Y-%m-%d %H:%M:%S}" if watermark else "INCREMENTAL (initial load)")
        log.info("[%s] start %s (attempt %d)", table.name, mode, attempt)

        rows_read = rows_loaded = 0
        new_cursor = watermark
        t0 = time.time()
        try:
            # One source connection, one warehouse transaction per table.
            # If anything fails, the warehouse rolls back: no half-loaded table,
            # and the watermark does not move, so the next run re-reads the window.
            with src.connect() as s_conn, wh.begin() as w_conn:
                cols = staging_columns(w_conn, table.name)
                if table.load_type == "full":
                    truncate(w_conn, table.name)
                for i, chunk in enumerate(extract_chunks(s_conn, table, watermark), 1):
                    rows_read += len(chunk)
                    rows_loaded += write_chunk(w_conn, table, chunk, cols, run_id)
                    new_cursor = max_cursor(chunk, new_cursor)
                    if rows_read > CHUNK_SIZE:   # only chatty for multi-chunk tables
                        log.info("[%s] chunk %d: %d rows read so far", table.name, i, rows_read)
                if table.load_type == "incremental" and new_cursor is not None:
                    set_watermark(w_conn, table.name, new_cursor, run_id)
        except Exception as exc:
            log_run_end(wh, log_id, "failed", rows_read, 0, error=str(exc).splitlines()[0])
            raise
        if table.load_type == "full":
            new_cursor = None          # full loads have no watermark
        log_run_end(wh, log_id, "success", rows_read, rows_loaded, new_cursor)
        log.info("[%s] done: %d rows read, %d rows inserted/updated, %.1fs, watermark=%s",
                 table.name, rows_read, rows_loaded, time.time() - t0, new_cursor)
        return rows_read, rows_loaded

    _attempt.__name__ = f"load of {table.name}"     # readable retry messages
    return db.with_retry(_attempt)()


def parse_args():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--check", action="store_true", help="test the source connection and exit")
    p.add_argument("--tables", nargs="+", choices=list(TABLES_BY_NAME), help="only these tables")
    p.add_argument("--full-refresh", action="store_true", help="reset watermarks and reload")
    return p.parse_args()


def main() -> int:
    args = parse_args()
    run_id = f"{datetime.now():%Y%m%dT%H%M%S}-{uuid.uuid4().hex[:6]}"
    log.info("=" * 70)
    log.info("Pipeline run %s started", run_id)

    try:
        db.test_source_connection()
    except Exception as exc:
        log.error("Cannot reach the source database: %s", str(exc).splitlines()[0])
        log.error("Check SOURCE_DB_* in .env (session pooler host, full username, password).")
        log.info("Pipeline run %s FAILED (no tables loaded)", run_id)
        return 1
    if args.check:
        return 0

    src, wh = db.source_engine(), db.warehouse_engine()
    try:
        ensure_warehouse_objects(wh)
        tables = [TABLES_BY_NAME[t] for t in args.tables] if args.tables else TABLES
        if args.full_refresh:
            reset_watermarks(wh, [t.name for t in tables])
            log.info("Watermarks reset for: %s", ", ".join(t.name for t in tables))

        failed, totals = [], [0, 0]
        # Sequential on purpose: the shared source has a small connection limit.
        for table in tables:
            try:
                r, w = load_table(table, src, wh, run_id)
                totals[0] += r
                totals[1] += w
            except Exception as exc:  # keep going with the other tables
                failed.append(table.name)
                log.error("[%s] FAILED: %s", table.name, str(exc).splitlines()[0])
    finally:
        src.dispose()
        wh.dispose()

    status = "FAILED for " + ", ".join(failed) if failed else "SUCCEEDED"
    log.info("Pipeline run %s %s. Rows read: %d, rows inserted/updated: %d",
             run_id, status, totals[0], totals[1])
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
