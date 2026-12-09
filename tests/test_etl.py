import io
from pathlib import Path

import pandas as pd
import pytest

import src.extract as extract_module
import src.transform as transform_module
from src.database import WeatherDatabase


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


def test_fetch_weather_data_saves_bronze_json(monkeypatch, tmp_path):
    payload = [{"latitude": 14.5995, "longitude": 120.9842}]
    calls = {}

    def fake_get(url, params, timeout):
        calls.update(url=url, params=params, timeout=timeout)
        return FakeResponse(payload)

    monkeypatch.setattr(extract_module.requests, "get", fake_get)
    monkeypatch.setattr(extract_module, "BRONZE_DIR", tmp_path)
    monkeypatch.setattr(
        extract_module,
        "CITIES",
        {"Manila": (14.5995, 120.9842), "Makati": (14.5547, 121.0244)},
    )

    result = extract_module.fetch_weather_data(past_days=2, forecast_days=3)

    assert result == payload
    assert calls["timeout"] == 30
    assert calls["params"]["past_days"] == 2
    assert calls["params"]["forecast_days"] == 3
    assert calls["params"]["latitude"] == "14.5995,14.5547"
    bronze_files = list(tmp_path.glob("weather_data_*.json"))
    assert len(bronze_files) == 1


def test_transform_weather_data_creates_silver_frames(monkeypatch, tmp_path):
    raw_data = [
        {
            "latitude": 14.5995,
            "longitude": 120.9842,
            "generationtime_ms": 0.1,
            "utc_offset_seconds": 28800,
            "timezone": "Asia/Manila",
            "timezone_abbreviation": "GMT+8",
            "elevation": 10,
            "hourly": {
                "time": ["2026-12-08T06:00", "2026-12-08T12:00"],
                "temperature_2m": [25.0, 30.0],
                "relative_humidity_2m": [80, 60],
                "precipitation": [0.0, 2.0],
                "wind_speed_10m": [10.0, 15.0],
            },
        }
    ]
    monkeypatch.setattr(transform_module, "CITIES", {"Manila": (14.5995, 120.9842)})
    monkeypatch.setattr(transform_module, "SILVER_DIR", tmp_path)

    daily_df, hourly_df = transform_module.transform_weather_data(raw_data)

    assert list(daily_df["City"]) == ["Manila"]
    assert len(hourly_df) == 2
    assert list(hourly_df["City"]) == ["Manila", "Manila"]
    assert (tmp_path / "daily_weather.csv").exists()
    assert (tmp_path / "hourly_weather.csv").exists()
    assert pd.api.types.is_datetime64_any_dtype(hourly_df["time"])


def test_weather_database_builds_gold_and_exports_parquet(tmp_path):
    db_path = tmp_path / "test.duckdb"
    db = WeatherDatabase(str(db_path))
    try:
        db.init_silver_tables()

        daily_df = pd.DataFrame([{
            "location_id": 1,
            "City": "Manila",
            "latitude": 14.5995,
            "longitude": 120.9842,
            "generationtime_ms": 0.1,
            "utc_offset_seconds": 28800,
            "timezone": "Asia/Manila",
            "timezone_abbreviation": "GMT+8",
            "elevation": 10,
        }])
        hourly_df = pd.DataFrame([
            {
                "time": pd.Timestamp("2026-12-08 06:00"),
                "temperature_2m": 25.0,
                "relative_humidity_2m": 80,
                "precipitation": 0.0,
                "wind_speed_10m": 10.0,
                "City": "Manila",
            },
            {
                "time": pd.Timestamp("2026-12-08 12:00"),
                "temperature_2m": 30.0,
                "relative_humidity_2m": 60,
                "precipitation": 2.0,
                "wind_speed_10m": 15.0,
                "City": "Manila",
            },
        ])

        db.upsert_silver(daily_df, hourly_df)
        db.build_gold_tables()
        exported = db.export_gold_parquet(tmp_path / "gold")

        assert db.con.execute(
            "SELECT COUNT(*) FROM gold_daily_city_summary"
        ).fetchone()[0] == 1
        assert db.con.execute(
            "SELECT COUNT(*) FROM gold_city_part_of_day"
        ).fetchone()[0] == 2
        assert db.con.execute(
            "SELECT COUNT(*) FROM gold_city_extremes"
        ).fetchone()[0] == 1
        assert len(exported) == 3
        assert all(Path(path).exists() for path in exported)
    finally:
        db.close()
