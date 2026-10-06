# NYC Taxi Analytics — Metabase Dashboard

A self-service BI dashboard built on the dbt-modeled NYC taxi marts, served through
[Metabase](https://www.metabase.com/) connected to a local DuckDB file. This is the
visualization layer of the pipeline: raw data flows through the ETL, is transformed by
dbt into analytics-ready marts, and is explored here with no cloud dependency.

![NYC Taxi Analytics dashboard](dashboard.png)

## What it shows

Metrics and charts over the `mart_trips` model:

- **Total trips** and **average fare** — headline metrics across the dataset
- **Average fare by time of day** — fares are highest in the early morning and overnight, lowest during the morning rush
- **Average tip by day of week** — tipping is highest on Sundays and lowest midweek
- **Trip count by category** — distribution across short, medium, long, and (rare) very-long trips; the very-long bucket surfaces likely data-quality outliers flagged upstream in the pipeline

## Architecture

    ETL (BigQuery → Parquet) → dbt (staging → intermediate → mart) → DuckDB → Metabase

Metabase reads the same `dev.duckdb` file produced by the dbt project's `dev` target, so
the dashboard runs entirely locally with no cloud account required.

## Running it

Metabase runs in Docker with the community DuckDB driver. The default Metabase image is
Alpine-based and incompatible with the DuckDB plugin due to glibc, so this uses a
Debian-based JRE image.

**Prerequisite:** run the dbt project's `dev` target first to produce `dev.duckdb` with
the marts. See the dbt project's README.

Build the image:

    docker build -t metabase-duckdb .

Run it, mounting your dbt-built DuckDB file read-only:

    docker run -d --name metaduck -p 3000:3000 \
      -v /path/to/data-portfolio/projects/dbt-nyc-taxi/dev.duckdb:/data/dev.duckdb:ro \
      metabase-duckdb

Then open http://localhost:3000, complete the first-run setup, and add a **DuckDB**
database pointing at `/data/dev.duckdb` (the path inside the container). Enable the
driver's read-only option so it matches the read-only mount.

## Notes

- The DuckDB driver is community-maintained (by MotherDuck). Version `1.5.5.0` targets
  Metabase 63 + DuckDB 1.5.5, matching the DuckDB version that wrote `dev.duckdb`.
- The file is mounted read-only (`:ro`); Metabase only reads the marts, never writes to them.
- Metabase stores its own state inside the container. Dashboards persist across
  `docker start`/`stop` but not `docker rm`.