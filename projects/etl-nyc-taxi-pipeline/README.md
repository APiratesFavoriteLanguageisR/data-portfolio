# NYC Taxi ETL Pipeline

## Why This Project

This project demonstrates the design and implementation of a modular, production-style ETL pipeline, with a focus on data quality, configurability, and scalability.

## Overview
This project implements a modular, config-driven ETL pipeline using NYC taxi trip data.

The pipeline supports two interchangeable data sources, selectable at runtime:

- **Public (default):** downloads the raw monthly Parquet file directly from the NYC TLC's public host. No cloud account or credentials required, just clone and run.
- **BigQuery (optional):** extracts from Google's BigQuery public dataset and loads results back to a BigQuery table. Demonstrates cloud-warehouse integration; requires a GCP project and credentials.

Both paths apply the same cleaning, validation, and enrichment transformations and write an analytics-ready Parquet file. The source is swapped via a single config value or CLI flag, with no change to downstream stages.

## Architecture

The pipeline follows a modular Extract → Transform → Load (ETL) architecture designed to convert raw data into analytics-ready datasets.

### Extract Stage
- NYC Taxi trip data is extracted from one of two sources, selected by configuration: the public NYC TLC Parquet files (default, no account) or the BigQuery public dataset (optional).
- Both extractors return an identically-shaped DataFrame, so the transform and load stages are source-agnostic. The public extractor normalizes the raw TLC column names to match the pipeline's expected schema.
- The extraction process includes logging of row counts and sample data for validation and debugging.

### Transform Stage
- A modular transformation pipeline is applied to clean, validate, and enrich the dataset. This stage is composed of the following components:

  - **clean_columns**
    - Standardizes column names and removes unnecessary fields.

  - **data_validation**
    - Applies data quality rules to remove invalid records.
    - Enforces numeric type consistency for specified columns.

  - **datetime_conversions**
    - Converts designated columns into proper datetime formats for time-based analysis.

  - **feature_engineering**
    - Creates derived features including:
      - Trip duration (in minutes)
      - Time-based attributes from pickup datetime
      - Fare-per-mile metric

### Load Stage
- The final transformed dataset is written to a Parquet file using PyArrow, which preserves schema and enables efficient columnar storage for downstream analytics.
- On the BigQuery path only, the data is additionally loaded into a BigQuery table. The public path stops at the Parquet output, which feeds the downstream dbt and Metabase layers.

## Key Features

- **Modular Pipeline Design**
  - Clear separation of extract, transform, and load stages for maintainability and scalability.

- **Config-Driven Execution**
  - Pipeline behavior (data source, date ranges, output paths, file naming) is controlled via YAML configuration, with support for runtime overrides.

- **Robust Logging and Stage Tracking**
  - Each pipeline stage is wrapped with timing and logging utilities to provide visibility into execution and performance.

- **Data Validation Layer**
  - Enforces data quality rules, including null handling, range checks, and logical constraints (e.g., pickup time before dropoff time).

- **Type Enforcement and Error Handling**
  - Ensures correct data types using controlled coercion and validation checks, with warnings for data inconsistencies.

- **Feature Engineering**
  - Generates derived metrics such as trip duration, time-based features, and fare-per-mile for downstream analysis.

- **Parquet Output with PyArrow**
  - Writes columnar, compressed Parquet files optimized for analytics workloads.

- **Separation of Concerns**
  - Distinct modules for extraction, transformation, validation, and loading improve readability and extensibility.

- **Reusable Utility Functions**
  - Common functionality (e.g., stage execution, logging) is abstracted into reusable components.

- **Integration with BigQuery Public Dataset**
  - Demonstrates ability to extract and process data from cloud-based data sources using the BigQuery API.

- **Interchangeable Data Sources**
  - Supports a no-account public data source (default) and an optional BigQuery source, selected via config or CLI flag, with no changes to downstream stages.

## Data Validation Rules

The following data quality rules are applied during the transformation stage to ensure the dataset is suitable for analysis:

- **trip_distance > 0**  
  Removes records with non-positive trip distances.

- **fare_amount > 0**  
  Filters out trips with zero or negative fares.

- **1 ≤ passenger_count ≤ 8**  
  Ensures passenger counts fall within a realistic range.

- **pickup_datetime < dropoff_datetime**  
  Enforces logical trip sequencing.

- **Required columns must not be null**  
  Rows with missing values in critical fields are removed.

## Key Challenge: Debugging Data Type Issues in Feature Engineering

One of the primary challenges encountered during this project stemmed from a subtle but impactful data type issue within the transformation stage.

During feature engineering, the calculation of a fare-per-mile metric repeatedly failed. Initial inspection did not immediately reveal the cause, so additional logging was introduced to trace the issue. This revealed that the relevant columns had incorrect data types: `fare_amount` was stored as an object, while `trip_distance` had been incorrectly converted to a datetime.

Using the debugger to step through the transformation pipeline, the root cause was identified. In the `datetime_conversions` module, `trip_distance` had been mistakenly included in the list of columns to convert, resulting in an invalid type transformation.

After correcting this, attention turned to `fare_amount`, which required explicit type enforcement. This was resolved by incorporating the column into a custom `enforce_numeric_types` function, ensuring consistent numeric conversion with validation checks.

Once both columns were correctly typed, the fare-per-mile calculation executed successfully.

This issue highlighted the importance of:
- careful data type management in ETL pipelines  
- validating transformation steps incrementally  
- using logging and debugging tools to isolate root causes  

## Tech Stack

- Python
- Pandas
- PyArrow
- NYC TLC public Parquet data (default source)
- Google BigQuery (optional source)
- YAML (configuration management)

## Setup

1. Clone the repository:
   `git clone https://github.com/APiratesFavoriteLanguageisR/data-portfolio.git`

2. Create and activate a virtual environment:
   ```
   python -m venv .venv
   .venv\Scripts\activate       # Windows
   source .venv/bin/activate    # macOS/Linux
   ```

3. Copy the example configuration file:
   `cp config/config.example.yaml config/config.yaml`

### Option A: Public source (no account required)

This is the default path. It downloads NYC taxi data directly from the public TLC host.

4. Install the public dependencies:
   `pip install -r requirements.txt`

5. Run the pipeline (public is the default source):
   `python -m src.main`

That's it. No credentials, no cloud account. The pipeline downloads the data, transforms it, and writes an analytics-ready Parquet file.

### Option B: BigQuery source (optional, demonstrates cloud integration)

6. Install the BigQuery dependencies in addition to the base set:
   `pip install -r requirements.txt -r requirements-bigquery.txt`
   > Windows note: if this fails with `WinError 206` (filename too long), enable long paths (`LongPathsEnabled=1`) before installing. The public path above avoids this entirely.

7. Set `source.type: "bigquery"` in `config.yaml` (or pass `--source bigquery`), fill in your GCP `project_id` and related settings, and provide credentials:
   `$env:GOOGLE_APPLICATION_CREDENTIALS = "C:\path\to\your\key.json"`   # Windows

8. Run against BigQuery:
   `python -m src.main --source bigquery`

### Running tests

9. `python -m pytest tests/ -v` 

10. If needed, deactivate the virtual enviornment with `deactivate`

## Run with Docker

The container installs both dependency sets, so it can run either source. Because it runs on Linux, it is not affected by the Windows `WinError 206` path-length issue.

First, make sure docker is running on your machine, then build the image:
`docker build -t nyc-taxi-etl .`

From the `etl-nyc-taxi-pipeline/` folder:

**Windows (PowerShell)**
```powershell
docker run --rm `
  -v "${PWD}\config\config.yaml:/app/config/config.yaml" `
  -v "${PWD}\output:/app/output" `
  nyc-taxi-etl
```

**macOS / Linux**
```bash
docker run --rm \
  -v "$(pwd)/config/config.yaml:/app/config/config.yaml" \
  -v "$(pwd)/output:/app/output" \
  nyc-taxi-etl
```

To run the BigQuery path (mount your service-account key):
`docker run --rm -v /path/to/config.yaml:/app/config/config.yaml -v /path/to/key.json:/app/creds/key.json -e GOOGLE_APPLICATION_CREDENTIALS=/app/creds/key.json nyc-taxi-etl --source bigquery`


## Output

1. The pipeline generates a Parquet file containing an analytics-ready dataset.

- File name is dynamically generated based on the selected date range  
(e.g., `mart_yellow_trips_2022-01-01_to_2022-01-31.parquet`)
- Output is stored in the configured output directory  
- Data is written using PyArrow with columnar compression for efficient storage and analysis

2. On the BigQuery path only, the pipeline also loads the data into a BigQuery table.

- Table name is specified in the config file.
- The target project and dataset are also specified in the config file.
- The schema is auto-detected, but can be manually specified if needed.


## Tests

The pipeline includes a unit test suite covering the core transformation logic.

- **`tests/test_data_validation.py`** — Validates every filter rule in `remove_invalid_rows` and type coercion behavior in `enforce_numeric_types`
- **`tests/test_feature_engineering.py`** — Verifies correctness of derived features: trip duration, time attributes, and fare-per-mile
- **`tests/test_clean_columns.py`** — Confirms column name standardization and safe column dropping
- **`tests/test_datetime_conversions.py`** — Checks datetime conversion, invalid coercion to NaT, and graceful handling of missing columns

