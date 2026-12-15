# Database configuration settings
import os
from dotenv import load_dotenv
load_dotenv()

warehouse_db_name = os.getenv("WAREHOUSE_DB_NAME")
source_db_name = os.getenv("SOURCE_DB_NAME")
warehouse_db_host = os.getenv("WAREHOUSE_DB_HOST", "localhost")
warehouse_db_port = os.getenv("WAREHOUSE_DB_PORT", "5432")
warehouse_db_user = os.getenv("WAREHOUSE_DB_USER")
warehouse_db_password = os.getenv("WAREHOUSE_DB_PASSWORD")

source_db_host = os.getenv("SOURCE_DB_HOST")
source_db_port = os.getenv("SOURCE_DB_PORT")
source_db_schema = os.getenv("SOURCE_DB_SCHEMA", "shop")
source_db_sslmode = os.getenv("SOURCE_DB_SSLMODE", "require")
source_db_user = os.getenv("SOURCE_DB_USER")
source_db_password = os.getenv("SOURCE_DB_PASSWORD")