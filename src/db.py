"""Connection helpers: engines, retries, and a connection test."""
import time
from functools import wraps

from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL, Engine
from sqlalchemy.exc import DBAPIError, OperationalError

from config import (MAX_RETRIES, RETRY_WAIT_SECONDS, SOURCE_SCHEMA, DbSettings,
                    source_settings, warehouse_settings)
from logger import get_logger

log = get_logger()

# Errors where trying again cannot help. We fail fast on these.
PERMANENT_ERROR_HINTS = (
    "password authentication failed",
    "no pg_hba.conf entry",
    "permission denied",
    "does not exist",
    "tenant or user not found",
)


def _make_engine(s: DbSettings, app_name: str) -> Engine:
    url = URL.create(
        "postgresql+psycopg2",
        username=s.user, password=s.password,
        host=s.host, port=s.port, database=s.name,
    )
    return create_engine(
        url,
        pool_size=1,            # the shared source has few connections: use one
        max_overflow=0,
        pool_pre_ping=True,     # detect dropped connections before using them
        connect_args={"sslmode": s.sslmode, "connect_timeout": 15, "application_name": app_name},
    )


def source_engine() -> Engine:
    return _make_engine(source_settings(), "retail_pipeline_extract")


def warehouse_engine() -> Engine:
    return _make_engine(warehouse_settings(), "retail_pipeline_load")


def is_transient(exc: Exception) -> bool:
    """True if the error looks like a network/connection blip worth retrying."""
    msg = str(exc).lower()
    if any(h in msg for h in PERMANENT_ERROR_HINTS):
        return False
    if isinstance(exc, OperationalError):
        return True
    return isinstance(exc, DBAPIError) and bool(exc.connection_invalidated)


def with_retry(func):
    """Retry transient DB errors MAX_RETRIES times, waiting longer each time."""
    @wraps(func)
    def wrapper(*args, **kwargs):
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                return func(*args, attempt=attempt, **kwargs)
            except Exception as exc:  # noqa: BLE001 - we re-raise below
                short = str(exc).splitlines()[0][:300]
                if not is_transient(exc):
                    log.error("Permanent error in %s, not retrying: %s", func.__name__, short)
                    raise
                if attempt == MAX_RETRIES:
                    log.error("Giving up on %s after %d attempts: %s", func.__name__, attempt, short)
                    raise
                wait = RETRY_WAIT_SECONDS * attempt
                log.warning("Attempt %d/%d of %s failed (%s). Retrying in %.0fs",
                            attempt, MAX_RETRIES, func.__name__, short, wait)
                time.sleep(wait)
    return wrapper


@with_retry
def test_source_connection(attempt: int = 1) -> int:
    """The brief's first check: select count(*) from shop.customers."""
    engine = source_engine()
    try:
        with engine.connect() as conn:
            n = conn.execute(text(f"select count(*) from {SOURCE_SCHEMA}.customers")).scalar_one()
        log.info("Source connection OK: %s.customers has %d rows", SOURCE_SCHEMA, n)
        return n
    finally:
        engine.dispose()     # always hand the connection back
