# Functions for extracting data from the source database
from sqlalchemy import text

from src.db import source_engine


# Extract data from a source table
def extract_data(query, params=None):
    with source_engine.connect() as connection:
        result = connection.execute(text(query), params or {})
        rows = result.mappings().all()
        return rows