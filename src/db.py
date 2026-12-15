# Database connection management
from sqlalchemy import create_engine
from src import config
from sqlalchemy.engine import URL

# Create source database connection
source_db_url = URL.create(
    drivername="postgresql+psycopg2",
    username=config.source_db_user,
    password=config.source_db_password,
    host=config.source_db_host,
    port=config.source_db_port,
    database=config.source_db_name,
)

source_engine = create_engine(
    source_db_url,
    connect_args={"sslmode": config.source_db_sslmode},
    pool_size=2,
    max_overflow=1,
    pool_pre_ping=True,
    pool_recycle=1800,
)

# Create warehouse database connection
warehouse_db_url = URL.create(
    drivername="postgresql+psycopg2",
    username=config.warehouse_db_user,
    password=config.warehouse_db_password,
    host=config.warehouse_db_host,
    port=config.warehouse_db_port,
    database=config.warehouse_db_name,
)

warehouse_engine = create_engine(
    warehouse_db_url,
    pool_size=5,
    max_overflow=5,
    pool_pre_ping=True,
    pool_recycle=1800,
)