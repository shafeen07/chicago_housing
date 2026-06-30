import logging
from pathlib import Path

import duckdb
import pandas as pd

logger = logging.getLogger(__name__)

DB_PATH = Path(__file__).parents[2] / "data" / "warehouse.duckdb"


def get_connection() -> duckdb.DuckDBPyConnection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    return duckdb.connect(str(DB_PATH))


def write_raw_table(df: pd.DataFrame, table_name: str, schema: str = "raw") -> None:
    """Write a DataFrame to a raw schema table, replacing any existing data."""
    with get_connection() as con:
        con.execute(f"CREATE SCHEMA IF NOT EXISTS {schema}")
        con.execute(f"DROP TABLE IF EXISTS {schema}.{table_name}")
        con.execute(
            f"CREATE TABLE {schema}.{table_name} AS SELECT * FROM df"
        )
        row_count = con.execute(f"SELECT COUNT(*) FROM {schema}.{table_name}").fetchone()[0]
    logger.info("Wrote %d rows to %s.%s", row_count, schema, table_name)


def table_exists(table_name: str, schema: str = "raw") -> bool:
    with get_connection() as con:
        result = con.execute(
            "SELECT COUNT(*) FROM information_schema.tables "
            "WHERE table_schema = ? AND table_name = ?",
            [schema, table_name],
        ).fetchone()
    return result[0] > 0
