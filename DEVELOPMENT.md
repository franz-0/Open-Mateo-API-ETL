# Development Cycle and Troubleshooting

## Project Goal

The project was developed as an end-to-end weather ETL pipeline that:

1. Extracts hourly weather forecasts and observations from the Open-Meteo API.
2. Stores raw responses in the Bronze layer.
3. Normalizes the response into daily and hourly Silver tables.
4. Loads Silver data into DuckDB.
5. Builds analytical Gold tables and exports them as Parquet files.
6. Uploads the Gold files to a Databricks Unity Catalog Volume.
7. Provides logging and unit-test coverage.

The initial city sample was Manila, Makati, Pasig, Cebu City, and Davao City. It was later expanded to 19 Philippine cities.

## Development Cycle

### 1. Environment and project setup

- Created a Python virtual environment in `.venv`.
- Installed dependencies from `requirements.txt`.
- Organized code into `src/` for pipeline modules and `utils/` for shared logging.
- Used `main.py` as the pipeline entry point.
- Created environment-specific directories for Bronze, Silver, Gold, DuckDB, and audit logs.

### 2. Extract phase

- Added `src/config.py` with city coordinates and Open-Meteo configuration.
- Added `src/extract.py` to request temperature, humidity, precipitation, and wind data.
- Added a UTC timestamp to each raw JSON filename.
- Saved API responses under `data/bronze/`.
- Added `raise_for_status()` so HTTP errors stop extraction instead of being treated as valid data.

### 3. Transform phase

- Added `src/transform.py` to split the API response into daily and hourly tables.
- Added city metadata and converted hourly timestamps to pandas datetime values.
- Saved normalized CSV outputs under `data/silver/`.
- Standardized the city field name as `City` to match the DuckDB schema.

### 4. Load and aggregation phase

- Added `src/database.py` using DuckDB.
- Created Silver tables for daily and hourly weather records.
- Added Silver upserts using primary-key replacement behavior.
- Added Gold tables for:
  - Daily city summaries
  - Part-of-day averages
  - City-wide temperature, precipitation, and wind extremes
- Exported Gold tables as Parquet files under `data/gold/`.

### 5. Databricks integration

- Added `src/databricks.py` using `databricks-sdk`.
- Loaded `HOST`, `APIKEY`, and `VOLUME` from `.env`.
- Uploaded exported Parquet files to `gold_layer_data` inside the configured Unity Catalog Volume.

### 6. Observability

- Added `utils/logger.py`.
- Wrote timestamped audit logs to `etl_logs/`.
- Added console logging for extraction, transformation, database export, and upload stages.

### 7. Documentation and testing

- Added `README.md` with setup and execution instructions.
- Added pytest unit tests for extraction, transformation, DuckDB loading, Gold aggregation, and Parquet export.
- Updated `requirements.txt` with DuckDB, Databricks SDK, and pytest dependencies.

## Troubleshooting Applied

### Incorrect package imports

**Symptom**

`ModuleNotFoundError: No module named 'config'` or `No module named 'src'`.

**Cause**

The project used a mix of script imports and package imports, and modules were run from different working locations.

**Fix**

- Used package-qualified imports such as `from src.config import CITIES`.
- Ran pipeline modules from the project root with commands such as `python main.py`.
- Kept the documented working directory at the repository root.

**Verification**

`python main.py` resolves and runs all package imports successfully.

### Missing output directories

**Symptom**

`FileNotFoundError` or `Cannot save file into a non-existent directory` for `data/bronze`, `data/silver`, `data/gold`, or `database`.

**Cause**

Some directory-creation calls did not execute because an earlier implementation used incorrect or asynchronous path setup.

**Fix**

- Added synchronous `Path.mkdir(parents=True, exist_ok=True)` calls.
- Created `DATABASE_DIR` before opening DuckDB.
- Ensured Bronze, Silver, and Gold directories are created by their respective modules.

**Verification**

The pipeline created `data/bronze/`, `data/silver/`, `data/gold/`, and `database/` as expected.

### Incorrect raw JSON serialization

**Symptom**

Type-related errors occurred when attempting to use `list.to_json`, `data.json.dumps`, or a literal string path.

**Cause**

Open-Meteo's `response.json()` returns a Python list/dictionary structure, not a pandas object or a file path object.

**Fix**

- Assigned the API response with `data = response.json()`.
- Serialized it with `json.dump(data, file, ensure_ascii=False, indent=2)`.
- Constructed file paths with `Path` and timestamped filenames.

**Verification**

Timestamped JSON files are saved successfully under `data/bronze/`.

### Awaited `Path.mkdir()` as a coroutine

**Symptom**

The runtime reported:

```text
RuntimeWarning: coroutine 'Path.mkdir' was never awaited
```

**Cause**

`mkdir()` was used as though it were asynchronous.

**Fix**

Removed the `await` usage and called `silver_dir.mkdir(parents=True, exist_ok=True)` directly.

**Verification**

No coroutine warning occurred, and Silver CSV files were written successfully.

### Missing DuckDB database directory

**Symptom**

```text
IO Error: Cannot open file ".../database/open_mateo_db.duckdb":
The system cannot find the path specified.
```

**Cause**

The pipeline attempted to open the DuckDB file before creating the parent directory.

**Fix**

Added `DATABASE_DIR.mkdir(parents=True, exist_ok=True)` before constructing `WeatherDatabase`.

**Verification**

The DuckDB database file was created and reopened in later runs.

### Silver and DuckDB column mismatch

**Symptom**

Silver DataFrames used `city`, while the DuckDB daily and hourly schemas used `City`.

**Cause**

The DataFrame field name did not match the SQL column name.

**Fix**

Changed both daily and hourly transformation output fields to `City`.

**Verification**

The DuckDB upsert completed and the unit test confirmed Silver column consistency.

### Unit-test dependency absent

**Symptom**

```text
No module named pytest
```

**Cause**

pytest was not installed in the existing virtual environment.

**Fix**

- Added pytest to `requirements.txt`.
- Installed project dependencies with `python -m pip install -r requirements.txt`.

**Verification**

`python -m pytest tests -q` completed with 3 passing tests.

## Validation Milestones

| Milestone | Result |
|---|---|
| Single-city extraction and logging | Successful |
| Bronze JSON persistence | Successful |
| Silver CSV generation | Successful |
| DuckDB Silver upserts | Successful |
| Gold table creation | Successful |
| Gold Parquet export | Successful |
| 5-city pipeline run | 240 hourly rows |
| 19-city pipeline run | 912 hourly rows |
| 19-city pipeline run | 5472 hourly rows |
| 20-city pipeline run | 5760 hourly rows |
| Databricks Volume upload | All 3 Gold Parquet files uploaded |
| Unit-test suite | 3 tests passed |

## Recommended Future Improvements

- Make Databricks upload optional if `.env` credentials are not configured.
- Add environment-wide path resolution using absolute project paths.
- Add a dedicated test configuration to isolate runtime data and logs.
- Add API retry and timeout handling for transient network failures.
- Add more edge-case tests for malformed API responses and empty city lists.
- Add a CI workflow that installs dependencies and runs pytest.
- Document secret rotation and Databricks credential management without storing tokens in source control.
