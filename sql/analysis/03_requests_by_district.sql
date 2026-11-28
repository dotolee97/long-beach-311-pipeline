SELECT
    council_district,
    count(*)                                  AS total_requests,
    count(*) FILTER (WHERE is_open)           AS open_requests,
    round((percentile_cont(0.5) WITHIN GROUP (ORDER BY hours_to_close))::numeric, 1) AS median_hours_to_close
FROM marts.fct_service_requests
GROUP BY council_district
ORDER BY council_district;