import sys

from load import get_connection

KNOWN_STATUSES = "('New', 'In Progress', 'Closed', 'Closed Referred', 'Cancelled', 'Duplicate')"
COUNCIL_DISTRICTS = "('CD 1', 'CD 2', 'CD 3', 'CD 4', 'CD 5', 'CD 6', 'CD 7', 'CD 8', 'CD 9')"

# Each check: (name, severity, SQL that returns the number of rows breaking the rule)
# "error" stops the pipeline. "warn" is reported but doesn't stop it.
CHECKS = [
    (
        "raw and mart have the same row count",
        "error",
        "SELECT abs((SELECT count(*) FROM raw.service_requests)"
        " - (SELECT count(*) FROM marts.fct_service_requests))",
    ),
    (
        "required fields are not null",
        "error",
        "SELECT count(*) FROM marts.fct_service_requests"
        " WHERE request_type IS NULL OR status IS NULL OR created_at IS NULL",
    ),
    (
        "status is a known value",
        "error",
        f"SELECT count(*) FROM marts.fct_service_requests WHERE status NOT IN {KNOWN_STATUSES}",
    ),
    (
        "council district is CD 1 to CD 9",
        "error",
        "SELECT count(*) FROM marts.fct_service_requests"
        f" WHERE council_district IS NULL OR council_district NOT IN {COUNCIL_DISTRICTS}",
    ),
    (
        "no request closed before it was created",
        "error",
        "SELECT count(*) FROM marts.fct_service_requests WHERE closed_at < created_at",
    ),
    (
        "resolved requests have a closed date",
        "error",
        "SELECT count(*) FROM marts.fct_service_requests"
        " WHERE status IN ('Closed', 'Closed Referred', 'Cancelled') AND closed_at IS NULL",
    ),
    (
        "data is fresh (newest request within 2 days)",
        "warn",
        "SELECT CASE WHEN max(created_at) < now() - interval '2 days'"
        " THEN extract(day FROM now() - max(created_at))::int ELSE 0 END"
        " FROM marts.fct_service_requests",
    ),
    (
        "every request has a location",
        "warn",
        "SELECT count(*) FROM marts.fct_service_requests"
        " WHERE latitude IS NULL OR longitude IS NULL",
    ),
]


def run_checks():
    """Run every check, print the result, and return how many 'error' checks failed."""
    failures = 0
    with get_connection() as conn:
        with conn.cursor() as cur:
            for name, severity, sql in CHECKS:
                cur.execute(sql)
                bad_rows = cur.fetchone()[0]
                if bad_rows == 0:
                    print(f"PASS  {name}")
                elif severity == "warn":
                    print(f"WARN  {name}: {bad_rows}")
                else:
                    print(f"FAIL  {name}: {bad_rows}")
                    failures += 1
    return failures


if __name__ == "__main__":
    failures = run_checks()
    if failures > 0:
        print(f"{failures} check(s) failed")
        sys.exit(1)
    print("All checks passed")