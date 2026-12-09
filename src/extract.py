import requests
import json
from pathlib import Path
from datetime import datetime, timezone
from utils.logger import get_logger
from src.config import CITIES, OPEN_METEO_URL, HOURLY_VARS, BRONZE_DIR

logger = get_logger(__name__)

def fetch_weather_data(past_days: int = 5, forecast_days: int = 5) -> list[dict]:
    """Fetch batch weather JSON from Open-Meteo for all configured cities."""
    latitudes = ",".join(str(coords[0]) for coords in CITIES.values())
    longitudes = ",".join(str(coords[1]) for coords in CITIES.values())

    params = {
        "latitude": latitudes,
        "longitude": longitudes,
        "hourly": HOURLY_VARS,
        "past_days": past_days,
        "forecast_days": forecast_days,
        "timezone": "auto",
    }

    response = requests.get(OPEN_METEO_URL, params=params, timeout=30)
    response.raise_for_status()
    logger.info(f"Fetched weather data for {len(CITIES)} cities from Open-Meteo API.")

    # Save the raw JSON response to a timestamped file in the "data/bronze" directory
    data = response.json()

    bronze_dir = BRONZE_DIR
    bronze_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    file_path = bronze_dir / f"weather_data_{timestamp}.json"
    logger.info(f"Saving raw weather data to {file_path}")

    with file_path.open("w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)

    return data
