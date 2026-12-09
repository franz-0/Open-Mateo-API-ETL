openmateo_epi_etl/
├── .env                  # Your HOST, APIKEY, and VOLUME secrets
├── requirements.txt      # requests, pandas, duckdb, python-dotenv, databricks-sdk
├── data/                 # container for bronze, silver, data
| └── bronze/             # contains raw json files
| └── silver/             # contains cleaned data
| └── gold/               # contains aggregated data -> later trasfer to databricks volume
├── main.py               # Pipeline orchestrator 
|                           (runs Extract -> Transform -> Load -> Gold -> Upload)
├── dashboard.py          # Analytics Dashboard 
├── database/             # Save duckdb database
├── utils/                # Utilitydirectory
| └── logger.py           # File and console logging
└── src/
    ├── __init__.py
    ├── config.py         # City coordinates, API settings, and DB/export paths
    ├── extract.py        # Open-Meteo API fetching
    ├── transform.py      # DataFrame transformation
    ├── database.py       # DuckDB incremental upserts (Silver) & aggregations (Gold)
    └── databricks.py     # Parquet export & Databricks Volume upload
