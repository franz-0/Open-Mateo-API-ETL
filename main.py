from dotenv import load_dotenv
from utils.logger import get_logger
from src.config import GOLD_DIR, DATABASE_DIR
from src.extract import fetch_weather_data
from src.transform import transform_weather_data
from src.database import WeatherDatabase
from src.databricks import upload_files_to_volume

logger = get_logger(__name__)

def run_pipeline() -> None:
    load_dotenv(override=True)

    logger.info("Starting ETL pipeline for Open-Meteo weather data...")

    logger.info("1. Extracting weather data from Open-Meteo...")
    raw_data = fetch_weather_data(past_days=5, forecast_days=7)

    logger.info("2. Transforming weather data to Silver tables...")
    daily_df, hourly_df = transform_weather_data(raw_data)

    logger.info("3. Loading Silver tables & building Gold aggregations in DuckDB...")
    DATABASE_DIR.mkdir(parents=True, exist_ok=True)
    db = WeatherDatabase()
    try:
        db.init_silver_tables()
        db.upsert_silver(daily_df, hourly_df)
        db.build_gold_tables()
        parquet_files = db.export_gold_parquet(GOLD_DIR)
    finally:
        db.close()

    logger.info("4. Uploading Gold Parquet files to Databricks Volume...")
    upload_files_to_volume(parquet_files, subfolder="gold_layer_data")
    logger.info("ETL pipeline completed successfully!")


if __name__ == "__main__":
    run_pipeline()