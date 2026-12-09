from pathlib import Path

CITIES = {
    "Manila": (14.5995, 120.9842),
    "Makati": (14.5547, 121.0244),
    "Pasig": (14.5764, 121.0851),
    "Quezon City": (14.6760, 121.0437),
    "Cebu City": (10.3157, 123.8854),
    "Davao City": (7.1907, 125.4553),
    "Baguio": (16.4058, 120.5937),
    "Legazpi": (12.9762, 123.8800),
    "Iloilo City": (10.7201, 122.5498),
    "Sorsogon": (12.9730, 124.0050),
    "Masbate": (12.3667, 123.6167),
    "Tacloban": (11.2534, 125.0000),
    "Naga": (13.6195, 123.1815),
    "Batangas": (13.7563, 121.0583),
    "Cagayan de Oro": (8.4590, 124.6298),
    "Puerto Princesa": (9.7420, 118.7910),
    "General Santos": (6.1164, 125.1716),
    "Zamboanga City": (6.9214, 122.0790),
    "Ligao": (13.1940, 123.5290),
    "Tabaco City": (12.3628, 123.6250),
}

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"
HOURLY_VARS = "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m"

BRONZE_DIR = Path("data") / "bronze"
SILVER_DIR = Path("data") / "silver"
GOLD_DIR = Path("data") / "gold"
DATABASE_DIR = Path("database")

DB_PATH = DATABASE_DIR / "open_mateo_db.duckdb"

GOLD_TABLES = [
    "gold_daily_city_summary",
    "gold_city_part_of_day",
    "gold_city_extremes",
]
