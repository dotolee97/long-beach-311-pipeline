CREATE SCHEMA IF NOT EXISTS marts;

DROP TABLE IF EXISTS marts.fct_service_requests;

CREATE TABLE marts.fct_service_requests AS
SELECT
    case_number,
    request_type,
    status,
    council_district,
    zip_code,
    latitude,
    longitude,
    created_at,
    closed_at,
    created_at AT TIME ZONE 'America/Los_Angeles'          AS created_at_local,
    (created_at AT TIME ZONE 'America/Los_Angeles')::date  AS created_date_local,
    (closed_at AT TIME ZONE 'America/Los_Angeles')::date   AS closed_date_local,
    status IN ('New', 'In Progress')                       AS is_open,
    CASE
        WHEN status IN ('Closed', 'Closed Referred')
            THEN round(EXTRACT(EPOCH FROM closed_at - created_at) / 3600, 2)
    END                                                    AS hours_to_close
FROM staging.service_requests;

ALTER TABLE marts.fct_service_requests ADD PRIMARY KEY (case_number);