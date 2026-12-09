# Open-Meteo API ETL

A local Python ETL pipeline that retrieves Philippine weather data from the Open-Meteo API, transforms it into Silver tables, aggregates Gold tables in DuckDB, exports Gold data as Parquet, and optionally uploads the files to a Databricks Unity Catalog Volume.

## Pipeline

1. **Extract**: fetches hourly weather data for configured cities and saves the raw JSON response to `data/bronze/`.
2. **Transform**: creates daily and hourly Silver DataFrames and saves CSV files to `data/silver/`.
3. **Load**: upserts Silver data into DuckDB and builds three Gold tables in `database/open_mateo_db.duckdb`.
4. **Export**: writes Gold tables to `data/gold/*.parquet`.
5. **Upload**: optionally uploads the Parquet files to a Databricks Volume.

## Requirements

- Python 3.10+
- A virtual environment is recommended

## Setup

```powershell
cd D:\Project\weather-api-etl\openmateo_epi_etl
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Create a `.env` file only when Databricks upload is needed:

```dotenv
HOST=https://your-workspace.cloud.databricks.com
APIKEY=your-databricks-token
VOLUME=/Volumes/catalog/schema/volume
```

Databricks credentials are optional for local extraction, transformation, database loading, and Parquet export.

## Run

```powershell
python main.py
```

The pipeline uses `past_days=5` and `forecast_days=5` by default.

## Analytics Dashboard

Start the separate Streamlit dashboard after the pipeline has refreshed the
DuckDB gold tables or generated the Gold Parquet files:

```powershell
python -m streamlit run dashboard.py
```

The dashboard includes city/date filters, daily temperature and precipitation
trends, humidity and wind charts, city comparisons, extreme weather records,
and downloadable filtered data.

## Test

```powershell
python -m pytest tests
```

Tests cover API request and Bronze storage behavior, Silver transformation output, and DuckDB loading, Gold aggregation, and Parquet export.

## Project Structure

```text
main.py                 Pipeline entry point
dashboard.py            Analytics Dashboard
src/config.py           Cities and configuration
src/extract.py          Open-Meteo extraction
src/transform.py        Silver transformations
src/database.py         DuckDB and Gold aggregation
src/databricks.py       Databricks Volume upload
utils/logger.py         File and console logging
data/                   Bronze, Silver, and Gold data
database/               DuckDB database
etl_logs/               Audit logs
tests/                  Unit tests
```

## Development Notes

For the implementation chronology and the issues encountered during development, see [DEVELOPMENT.md](DEVELOPMENT.md).

## Gold Outputs

- `gold_daily_city_summary`
- `gold_city_part_of_day`
- `gold_city_extremes`

## Author
Francis Benitez
