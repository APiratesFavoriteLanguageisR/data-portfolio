"""
extract_url.py

Public-source extraction stage for the NYC Taxi ETL pipeline.

Purpose
-------
Retrieves the raw NYC Taxi dataset directly from the NYC TLC's public
CloudFront host as a Parquet file, requiring no cloud account or
credentials. This is the default, zero-dependency data source.

Design Notes
------------
Returns a DataFrame with the SAME column schema as the BigQuery extractor,
so all downstream stages (transform, load) are source-agnostic. The TLC's
raw Parquet uses the original TLC column names, which differ from the
cleaned BigQuery public-dataset names; this module normalizes them.
"""

import logging
import pandas as pd


# Maps the TLC raw Parquet column names to the BigQuery-style names the
# rest of the pipeline expects. Only columns that differ are listed.
_TLC_TO_PIPELINE_COLUMNS = {
    "VendorID": "vendor_id",
    "tpep_pickup_datetime": "pickup_datetime",
    "tpep_dropoff_datetime": "dropoff_datetime",
    "RatecodeID": "rate_code",
    "PULocationID": "pickup_location_id",
    "DOLocationID": "dropoff_location_id",
    "improvement_surcharge": "imp_surcharge",
}


def extract_data(config: dict) -> pd.DataFrame:
    """
    Extract NYC Taxi data from the public TLC Parquet source.

    Downloads the monthly Parquet file over HTTPS (no credentials),
    normalizes column names to the pipeline's expected schema, and
    filters to the configured date range.

    Parameters
    ----------
    config : dict
        Resolved pipeline configuration. Uses config['source']['public_url']
        and the start_date / end_date range.

    Returns
    -------
    pandas.DataFrame
        DataFrame matching the BigQuery extractor's schema.
    """
    url = config["source"]["public_url"]
    
    start = pd.Timestamp(config["source"]["start_date"])
    end = pd.Timestamp(config["source"]["end_date"])
    
    if start.month != end.month or start.year != end.year:
        raise ValueError(
            f"Public source extractor only supports a single month; "
            f"start_date={start.date()} and end_date={end.date()} are not in the same month."
        )

    logging.info(f"Downloading public TLC data from: {url}")
    
    # pandas reads Parquet directly from an HTTPS URL (via the configured engine)
    data = pd.read_parquet(url, engine=config.get("parquet_engine", "pyarrow"))

    # Normalize TLC column names to the schema the pipeline expects
    data = data.rename(columns=_TLC_TO_PIPELINE_COLUMNS)
    
    expected = set(config["transform"]["required_columns"])
    missing = expected - set(data.columns)
    if missing:
        raise ValueError(
            f"Public source missing expected columns after rename: {missing}"
        )

    # Filter to the configured date range (the raw file is a whole month,
    # but filtering keeps behavior identical to the BigQuery WHERE clause)
    
    data = data[
        (data["pickup_datetime"] >= start) & (data["pickup_datetime"] < end + pd.Timedelta(days=1))
    ]
    data = data.reset_index(drop=True)
    
    logging.info(f"Rows after date filter: {len(data):,}")
    
    # Create missing columns for year and month to match the BigQuery extractor's output
    # data_file_year and data_file_month are derived from start_date, not from the data itself, to match the BigQuery extractor's behavior
    data['data_file_year'] = start.year
    data['data_file_month'] = start.month

    logging.info("Sample of extracted data:")
    logging.info(f"\n{data.head(5)}")
    return data