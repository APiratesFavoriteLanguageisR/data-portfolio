# Metabase with the community DuckDB driver (MotherDuck-maintained).
# Uses a Debian/Ubuntu-based JRE (NOT Alpine) — the DuckDB plugin fails on
# Alpine due to glibc incompatibility.
#
# Versions are coupled: driver 1.5.5.0 = "Metabase 63 + DuckDB 1.5.5",
# matching dev.duckdb (written by duckdb==1.5.5).

FROM eclipse-temurin:21-jre

ENV MB_PLUGINS_DIR=/plugins
RUN mkdir -p ${MB_PLUGINS_DIR} /app

# Simpler and safe: let Metabase pull latest; driver 1.5.5.0 is compatible with recent Metabase
ADD https://downloads.metabase.com/latest/metabase.jar /app/metabase.jar

# DuckDB driver: Metabase 63 + DuckDB 1.5.5
ADD https://github.com/MotherDuck-Open-Source/metabase_duckdb_driver/releases/download/1.5.5.0/duckdb.metabase-driver.jar ${MB_PLUGINS_DIR}/

EXPOSE 3000
CMD ["java", "-jar", "/app/metabase.jar"]