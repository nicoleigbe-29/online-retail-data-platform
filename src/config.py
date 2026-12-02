"""Load settings from .env and describe the tables the pipeline moves."""
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


def _require(name: str) -> str:
    value = os.getenv(name)
    if value is None or value.strip() == "":
        raise RuntimeError(
            f"Missing setting {name}. Copy .env.example to .env and fill it in."
        )
    return value.strip()


@dataclass(frozen=True)
class DbSettings:
    host: str
    port: int
    name: str
    user: str
    password: str
    sslmode: str = "prefer"


def source_settings() -> DbSettings:
    return DbSettings(
        host=_require("SOURCE_DB_HOST"),
        port=int(os.getenv("SOURCE_DB_PORT", "5432")),
        name=os.getenv("SOURCE_DB_NAME", "postgres"),
        user=_require("SOURCE_DB_USER"),
        password=_require("SOURCE_DB_PASSWORD"),
        sslmode=os.getenv("SOURCE_DB_SSLMODE", "require"),
    )


def warehouse_settings() -> DbSettings:
    return DbSettings(
        host=os.getenv("WAREHOUSE_DB_HOST", "localhost"),
        port=int(os.getenv("WAREHOUSE_DB_PORT", "5432")),
        name=os.getenv("WAREHOUSE_DB_NAME", "retail_dw"),
        user=_require("WAREHOUSE_DB_USER"),
        password=_require("WAREHOUSE_DB_PASSWORD"),
        sslmode=os.getenv("WAREHOUSE_DB_SSLMODE", "prefer"),
    )


SOURCE_SCHEMA = os.getenv("SOURCE_DB_SCHEMA", "shop")
STAGING_SCHEMA = "staging"

CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "10000"))
MAX_RETRIES = int(os.getenv("MAX_RETRIES", "3"))
RETRY_WAIT_SECONDS = float(os.getenv("RETRY_WAIT_SECONDS", "5"))
# Re-read a few minutes before the watermark, to catch rows whose transaction
# committed late. Safe because loads are upserts (no duplicates).
LOOKBACK_MINUTES = int(os.getenv("LOOKBACK_MINUTES", "10"))

LOG_DIR = PROJECT_ROOT / "logs"
DDL_FILE = PROJECT_ROOT / "sql" / "warehouse_ddl.sql"


@dataclass(frozen=True)
class TableConfig:
    name: str
    primary_key: str
    load_type: str  # "full" or "incremental"


# Small, slowly changing tables: full reload (truncate + insert in one transaction).
# Large or fast-changing tables: incremental on updated_at + upsert on the primary key.
TABLES = [
    TableConfig("categories", "category_id", "full"),
    TableConfig("products", "product_id", "full"),
    TableConfig("customers", "customer_id", "incremental"),
    TableConfig("addresses", "address_id", "incremental"),
    TableConfig("orders", "order_id", "incremental"),
    TableConfig("order_items", "order_item_id", "incremental"),
    TableConfig("payments", "payment_id", "incremental"),
]
TABLES_BY_NAME = {t.name: t for t in TABLES}
