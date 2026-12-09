import duckdb
import pandas as pd
from src.config import DB_PATH, GOLD_TABLES
from utils.logger import get_logger

logger = get_logger(__name__)

class WeatherDatabase:
    def __init__(self, db_path: str = DB_PATH):
        logger.info("Initializing DuckDB connection...")
        self.con = duckdb.connect(db_path)

    def init_silver_tables(self) -> None:
        self.con.execute("""
            CREATE TABLE IF NOT EXISTS daily_weather (
                location_id INTEGER,
                City VARCHAR PRIMARY KEY,
                latitude DOUBLE,
                longitude DOUBLE,
                generationtime_ms DOUBLE,
                utc_offset_seconds BIGINT,
                timezone VARCHAR,
                timezone_abbreviation VARCHAR,
                elevation DOUBLE
            )
        """)
        self.con.execute("""
            CREATE TABLE IF NOT EXISTS hourly_weather (
                time TIMESTAMP,
                temperature_2m DOUBLE,
                relative_humidity_2m BIGINT,
                precipitation DOUBLE,
                wind_speed_10m DOUBLE,
                City VARCHAR,
                PRIMARY KEY (City, time)
            )
        """)

    def upsert_silver(self, daily_df: pd.DataFrame, hourly_df: pd.DataFrame) -> None:
        self.con.register("df_daily", daily_df)
        self.con.register("df_hourly", hourly_df)

        self.con.execute("""
            INSERT OR REPLACE INTO daily_weather
            SELECT location_id, City, latitude, longitude,
                   generationtime_ms, utc_offset_seconds,
                   timezone, timezone_abbreviation, elevation
            FROM df_daily
        """)

        self.con.execute("""
            INSERT OR REPLACE INTO hourly_weather
            SELECT time, temperature_2m, relative_humidity_2m,
                   precipitation, wind_speed_10m, City
            FROM df_hourly
        """)

        self.con.unregister("df_daily")
        self.con.unregister("df_hourly")

    def build_gold_tables(self) -> None:
        self.con.execute("""
            CREATE OR REPLACE TABLE gold_daily_city_summary AS
            SELECT
                h.City,
                d.timezone,
                d.elevation,
                CAST(h.time AS DATE) AS weather_date,
                CASE
                    WHEN CAST(h.time AS DATE) <= CURRENT_DATE THEN 'Observed'
                    ELSE 'Forecast'
                END AS record_type,
                ROUND(MIN(h.temperature_2m), 1) AS min_temp_c,
                ROUND(MAX(h.temperature_2m), 1) AS max_temp_c,
                ROUND(AVG(h.temperature_2m), 1) AS avg_temp_c,
                ROUND(MAX(h.temperature_2m) - MIN(h.temperature_2m), 1) AS diurnal_temp_range_c,
                ROUND(SUM(h.precipitation), 2) AS total_precip_mm,
                COUNT(*) FILTER (WHERE h.precipitation > 0) AS rainy_hours,
                ROUND(AVG(h.relative_humidity_2m), 1) AS avg_humidity_pct,
                ROUND(AVG(h.wind_speed_10m), 1) AS avg_wind_kmh,
                ROUND(MAX(h.wind_speed_10m), 1) AS max_wind_kmh
            FROM hourly_weather h
            LEFT JOIN daily_weather d ON h.City = d.City
            GROUP BY h.City, d.timezone, d.elevation, CAST(h.time AS DATE)
            ORDER BY h.City, weather_date
        """)

        self.con.execute("""
            CREATE OR REPLACE TABLE gold_city_part_of_day AS
            SELECT
                City,
                CAST(time AS DATE) AS weather_date,
                CASE
                    WHEN EXTRACT(HOUR FROM time) BETWEEN 6 AND 11 THEN 'Morning (06-11)'
                    WHEN EXTRACT(HOUR FROM time) BETWEEN 12 AND 17 THEN 'Afternoon (12-17)'
                    WHEN EXTRACT(HOUR FROM time) BETWEEN 18 AND 23 THEN 'Evening (18-23)'
                    ELSE 'Night (00-05)'
                END AS time_of_day,
                ROUND(AVG(temperature_2m), 1) AS avg_temp_c,
                ROUND(AVG(relative_humidity_2m), 1) AS avg_humidity_pct,
                ROUND(SUM(precipitation), 2) AS total_precip_mm,
                ROUND(MAX(wind_speed_10m), 1) AS peak_wind_kmh
            FROM hourly_weather
            GROUP BY City, weather_date, time_of_day
            ORDER BY City, weather_date, time_of_day
        """)

        self.con.execute("""
            CREATE OR REPLACE TABLE gold_city_extremes AS
            SELECT
                City,
                MIN(temperature_2m) AS lowest_temp_c,
                ARG_MIN(time, temperature_2m) AS coldest_timestamp,
                MAX(temperature_2m) AS highest_temp_c,
                ARG_MAX(time, temperature_2m) AS hottest_timestamp,
                ROUND(SUM(precipitation), 2) AS window_total_precip_mm,
                MAX(precipitation) AS max_hourly_rain_mm,
                ARG_MAX(time, precipitation) AS heaviest_rain_timestamp,
                MAX(wind_speed_10m) AS peak_wind_kmh,
                ARG_MAX(time, wind_speed_10m) AS windiest_timestamp
            FROM hourly_weather
            GROUP BY City
            ORDER BY highest_temp_c DESC
        """)

    def export_gold_parquet(self, output_dir) -> list[str]:
        output_dir.mkdir(parents=True, exist_ok=True)
        exported_paths = []
        for table in GOLD_TABLES:
            file_path = output_dir / f"{table}.parquet"
            self.con.execute(f"COPY {table} TO '{file_path.as_posix()}' (FORMAT PARQUET);")
            exported_paths.append(str(file_path))
            logger.info(f"Exported {table} to {file_path}")
        return exported_paths

    def close(self) -> None:
        self.con.close()
        logger.info("Closed DuckDB connection.")