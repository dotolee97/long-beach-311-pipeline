# Long Beach 311 Service Requests Pipeline

A data pipeline that pulls the City of Long Beach's 311 service request data (Go Long Beach app) from the city's open data API, loads it into PostgreSQL, cleans and models it with SQL, and checks data quality on every run. Built with Python, SQL, and Docker.

**Status: in progress.** The full pipeline runs with one command. Tests and a dashboard are next.

## Progress

- [x] Explore the data source ([notes](docs/data_source.md))
- [x] PostgreSQL in Docker
- [x] Extract: download the full dataset from the API
- [x] Load: load raw records into Postgres
- [x] Staging: clean, typed table with SQL
- [x] Data quality checks
- [x] One command to run the whole pipeline
- [x] Tests
- [ ] Analysis queries and dashboard

## Planned improvements

- E-scooter table: split the operator field ("Bird Rides;Lime") into one row per case and operator, to compare complaints by operator.

## How it works

```
Long Beach Open Data API
        |
        |  extract   download full export, check row count against the API
        v
data/raw/service_requests_YYYY-MM-DD.jsonl
        |
        |  load      COPY into Postgres in one transaction, check row count
        v
raw.service_requests           one JSONB record per row, plus source file and load time
        |
        |  transform (SQL)
        v
staging.service_requests       typed columns, clean names, primary key on case_number
        |
        v
marts.fct_service_requests     local time, is_open, hours_to_close
        |
        |  validate  8 SQL checks, stops the pipeline on errors
        v
analysis queries (sql/analysis/)
```

`pipeline/run.py` runs all of these steps in order and stops with a non-zero exit code if any step fails.

## Data source

- Dataset: [Go Long Beach Service Requests](https://data.longbeach.gov/explore/assets/service-requests/view/), published by the City of Long Beach
- About 364,000 requests since 2020-09-21, updated every 4 hours
- License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Data provided by the City of Long Beach.

More detail on columns, statuses, and data quality issues: [docs/data_source.md](docs/data_source.md)

## Tech

- Python (requests, psycopg, python-dotenv)
- PostgreSQL 17 in Docker (Docker Compose)
- SQL

## Setup

You need Git, Python 3, and Docker Desktop.

1. Clone the repo:
   ```
   git clone https://github.com/dotolee97/long-beach-311-pipeline.git
   cd long-beach-311-pipeline
   ```

2. Create your `.env` from the template and set your own password:
   ```
   cp .env.example .env
   ```
   (Windows PowerShell: `Copy-Item .env.example .env`)

3. Start Postgres:
   ```
   docker compose up -d
   ```

4. Set up Python:
   ```
   python -m venv .venv
   ```
   Activate it (Windows: `.\.venv\Scripts\Activate.ps1`, macOS/Linux: `source .venv/bin/activate`), then:
   ```
   python -m pip install -r requirements.txt
   ```

## Run

```
python pipeline/run.py
```

This creates the tables if needed, downloads the latest data, loads it, rebuilds the staging and mart tables, and runs the data quality checks.

## Tests

```
python -m pytest -v
```

Unit tests for the Python code. They use small made-up files and don't need the internet or the database.

- `tests/test_extract.py`: counting records in a JSON Lines file, including empty files and blank lines
- `tests/test_load.py`: picking the newest raw file, and a clear error when there isn't one
- `tests/test_validate.py`: every data quality check has a valid severity

Writing the blank-line test found a real bug: `count_lines` counted blank lines but the loader skipped them, which would have caused a false row-count failure. Fixed in `pipeline/extract.py`.

## Results so far

### Pipeline performance

Measured on my laptop, 2026-11-23 to 2026-11-28:

| Step | Result |
|---|---|
| Extract | About 142 MB, 35 to 60 seconds depending on network |
| Load | About 364,000 rows in under 2 seconds using COPY |
| Transform + validate | About 4 seconds |
| Full pipeline | About 40 seconds |
| Rerun | Same row count every time, no duplicates |

### Data quality checks

| Check | Level |
|---|---|
| Raw and mart have the same row count | error |
| Required fields (type, status, created time) are not null | error |
| Status is one of the 6 known values | error |
| Council district is CD 1 to CD 9 | error |
| No request closed before it was created | error |
| Resolved requests have a closed date | error |
| Newest request is within 2 days | warning |
| Every request has a location | warning |

All checks passed on the 2026-11-28 run. I tested that the checks actually fail by temporarily removing a status from the allowed list (the check failed and the pipeline exited with code 1).

### Time to close by request type

From the 2026-11-23 download, resolved requests only (Closed and Closed Referred). Query: [sql/analysis/01_time_to_close_by_type.sql](sql/analysis/01_time_to_close_by_type.sql)

| Request type | Resolved | Median hours | Average hours |
|---|---|---|---|
| E-Scooter | 49,037 | 0.0 | 0.0 |
| Dead Animal Pickup | 6,888 | 11.9 | 3,261.4 |
| Graffiti | 82,675 | 39.5 | 356.4 |
| Dumped Items | 135,325 | 164.7 | 303.3 |
| Tree Maintenance | 12,757 | 643.3 | 3,470.7 |
| Street Repair | 14,315 | 813.7 | 4,316.2 |

- E-Scooter requests close instantly, most likely referred to the scooter company. Averaging across all types would make response times look much faster than they are.
- The average is higher than the median for every type. A small number of cases closed months or years later pull the averages up, so medians are the better measure of a typical request.
- News Rack requests (266 total) have never been resolved, and none have been submitted since 2026-02-09.

## Design decisions

- **ELT.** Raw records are loaded unchanged, and all cleaning happens in SQL inside Postgres. If a transform has a bug, I fix the SQL and rebuild from raw without downloading again.
- **Full export instead of paging.** The API's `/records` endpoint only returns 100 rows per request and can't page past row 10,000. The `/exports/jsonl` endpoint downloads everything in one request.
- **Full refresh.** Each run reloads the whole dataset. It takes about a minute, and the data has no last-updated column, so loading only changes could miss records that changed.
- **Raw data saved as JSON Lines.** Same structure the API sends, one record per line.
- **Raw table has no primary key.** It stores whatever the source sent. Uniqueness is enforced in staging with a primary key on `case_number`, which also confirmed every case number is unique.
- **Open means status New or In Progress**, not "no closed date", because Duplicate requests also have no closed date.
- **Time to close is computed from timestamps** instead of using the source's `days_to_close`, which rounds down (8.97 days shows as 8).
- **Transactions.** The load (TRUNCATE + COPY) and the transforms (staging + mart) each run in one transaction, so a failure leaves the previous good data in place.

## Troubleshooting

- **"password authentication failed"**: if you have PostgreSQL installed directly on your computer, it's probably using port 5432. This project's Postgres runs on port **5433** (set by `POSTGRES_PORT` in `.env`) to avoid that.
- **Changed the password in `.env` and it stopped working**: Postgres only reads `POSTGRES_PASSWORD` the first time the database volume is created. Either change it with `ALTER USER`, or reset the database with `docker compose down -v` (this deletes the data).
- **"failed to connect to the docker API"**: Docker Desktop isn't running. Open it, wait for "Engine running", then `docker compose up -d`.