import sys
import time
from pathlib import Path

from extract import count_lines, download_export, get_total_count
from load import get_connection, load_raw
from validate import run_checks

SETUP_SQL = [Path("sql/raw/001_create_raw_tables.sql")]
TRANSFORM_SQL = [
    Path("sql/staging/002_create_stg_service_requests.sql"),
    Path("sql/marts/003_create_fct_service_requests.sql"),
]


def run_sql_files(paths):
    """Run SQL files in order, all in one transaction."""
    with get_connection() as conn:
        for path in paths:
            print(f"   running {path}")
            conn.execute(path.read_text(encoding="utf-8"))


def main():
    start = time.time()

    print("1. Setup")
    run_sql_files(SETUP_SQL)

    print("2. Extract")
    expected = get_total_count()
    path = download_export()
    in_file = count_lines(path)
    if in_file != expected:
        sys.exit(f"Extract check failed: API says {expected} rows, file has {in_file}")

    print("3. Load")
    loaded = load_raw(path)
    if loaded != in_file:
        sys.exit(f"Load check failed: file has {in_file} rows, but loaded {loaded} rows")

    print("4. Transform")
    run_sql_files(TRANSFORM_SQL)

    print("5. Validate")
    failures = run_checks()
    if failures > 0:
        sys.exit(f"Validation failed: {failures} check(s)")

    print(f"Pipeline finished in {time.time() - start:.1f} seconds")


if __name__ == "__main__":
    main()