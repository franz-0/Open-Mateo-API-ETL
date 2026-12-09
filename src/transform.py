from pathlib import Path
import pandas as pd
from src.config import CITIES, SILVER_DIR
from utils.logger import get_logger

logger = get_logger(__name__)

def transform_weather_data(raw_data: list[dict]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split raw Open-Meteo response into Silver daily_weather and hourly_weather DataFrames."""
    city_names = list(CITIES.keys())
    daily_rows = []
    hourly_frames = []

    for idx, (city, item) in enumerate(zip(city_names, raw_data)):
        daily_rows.append({
            "location_id": item.get("location_id", idx),
            "City": city,
            "latitude": item["latitude"],
            "longitude": item["longitude"],
            "generationtime_ms": item["generationtime_ms"],
            "utc_offset_seconds": item["utc_offset_seconds"],
            "timezone": item["timezone"],
            "timezone_abbreviation": item["timezone_abbreviation"],
            "elevation": item["elevation"],
        })

        df_h = pd.DataFrame(item["hourly"])
        df_h["time"] = pd.to_datetime(df_h["time"])
        df_h["City"] = city
        hourly_frames.append(df_h)

    # Save the Silver DataFrames to CSV files in the "data/silver" directory
    silver_dir = SILVER_DIR
    silver_dir.mkdir(parents=True, exist_ok=True)

    daily_df = pd.DataFrame(daily_rows)
    logger.info(f"Saving daily weather data to {silver_dir / 'daily_weather.csv'}")
    logger.info(f"Daily DataFrame shape: {daily_df.shape}")
    daily_df.to_csv(silver_dir / "daily_weather.csv", index=False)

    hourly_df = pd.concat(hourly_frames, ignore_index=True)
    logger.info(f"Saving hourly weather data to {silver_dir / 'hourly_weather.csv'}")
    logger.info(f"Hourly DataFrame shape: {hourly_df.shape}")
    hourly_df.to_csv(silver_dir / "hourly_weather.csv", index=False)

    return daily_df, hourly_df