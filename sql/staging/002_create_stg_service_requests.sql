CREATE SCHEMA IF NOT EXISTS staging;

DROP TABLE IF EXISTS staging.service_requests;

CREATE TABLE staging.service_requests AS
SELECT
    payload ->> 'casenumber'                       AS case_number,
    payload ->> 'type'                             AS request_type,
    payload ->> 'status'                           AS status,
    (payload ->> 'createddate')::timestamptz       AS created_at,
    (payload ->> 'closeddate')::timestamptz        AS closed_at,
    payload ->> 'citydistrict_c'                   AS council_district,
    payload ->> 'zipcode_c'                        AS zip_code,
    (payload -> 'geolocation' ->> 'lat')::numeric  AS latitude,
    (payload -> 'geolocation' ->> 'lon')::numeric  AS longitude,
    (payload ->> 'days_to_close')::integer         AS days_to_close,
    payload ->> 'escooter_issue_c'                 AS escooter_issue,
    payload ->> 'escooter_operator_c'              AS escooter_operators,
    (payload ->> 'observed_time')::timestamptz     AS observed_at,
    source_file,
    loaded_at
FROM raw.service_requests;

ALTER TABLE staging.service_requests ADD PRIMARY KEY (case_number);