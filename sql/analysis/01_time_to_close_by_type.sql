SELECT
    request_type,
    count(*)                                AS resolved_requests,
    round(avg(hours_to_close), 1)           AS avg_hours,
    round((percentile_cont(0.5) WITHIN GROUP (ORDER BY hours_to_close))::numeric, 1) AS median_hours
FROM marts.fct_service_requests
WHERE hours_to_close IS NOT NULL
GROUP BY request_type
ORDER BY median_hours;