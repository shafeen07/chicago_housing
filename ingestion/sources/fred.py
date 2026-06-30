"""
Ingests four FRED series into raw.fred_* tables in DuckDB.

Series pulled:
  - MORTGAGE30US  : 30-Year Fixed Rate Mortgage Average (weekly)
  - HOUST         : Housing Starts: Total (monthly)
  - CHIC917URN    : Unemployment Rate, Chicago-Naperville-Elgin MSA (monthly)
  - CUSR0000SAH   : CPI for All Urban Consumers: Shelter (monthly)
"""

import logging
import os
from datetime import date

import pandas as pd
import requests
from dotenv import load_dotenv

from ingestion.utils.db import write_raw_table

load_dotenv()
logger = logging.getLogger(__name__)

BASE_URL = "https://api.stlouisfed.org/fred/series/observations"

SERIES = {
    "mortgage_rates": {
        "series_id": "MORTGAGE30US",
        "observation_start": "2000-01-01",
        "units": "lin",
        "frequency": "w",
    },
    "housing_starts": {
        "series_id": "HOUST",
        "observation_start": "2000-01-01",
        "units": "lin",
        "frequency": "m",
    },
    "unemployment_chicago": {
        "series_id": "CHIC917URN",
        "observation_start": "2000-01-01",
        "units": "lin",
        "frequency": "m",
    },
    "cpi_shelter": {
        "series_id": "CUSR0000SAH",
        "observation_start": "2000-01-01",
        "units": "lin",
        "frequency": "m",
    },
}


def _fetch_series(series_id: str, observation_start: str, units: str, frequency: str) -> pd.DataFrame:
    api_key = os.environ["FRED_API_KEY"]
    params = {
        "series_id": series_id,
        "api_key": api_key,
        "file_type": "json",
        "observation_start": observation_start,
        "observation_end": str(date.today()),
        "units": units,
        "frequency": frequency,
    }

    response = requests.get(BASE_URL, params=params, timeout=30)
    response.raise_for_status()
    data = response.json()

    if "observations" not in data:
        raise ValueError(f"Unexpected FRED response for {series_id}: {data}")

    df = pd.DataFrame(data["observations"])[["date", "value"]]
    df = df[df["value"] != "."].copy()  # FRED uses "." for missing values
    df["date"] = pd.to_datetime(df["date"])
    df["value"] = pd.to_numeric(df["value"])
    df["series_id"] = series_id
    df["ingested_at"] = pd.Timestamp.utcnow()

    return df


def run() -> dict[str, int]:
    """Pull all FRED series and write to raw schema. Returns row counts per table."""
    results = {}
    for table_suffix, config in SERIES.items():
        table_name = f"fred_{table_suffix}"
        logger.info("Fetching FRED series %s → raw.%s", config["series_id"], table_name)
        try:
            df = _fetch_series(**config)
            write_raw_table(df, table_name)
            results[table_name] = len(df)
            logger.info("  ✓ %d rows", len(df))
        except Exception as exc:
            logger.error("  ✗ Failed to ingest %s: %s", table_name, exc)
            results[table_name] = 0

    return results


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    run()
