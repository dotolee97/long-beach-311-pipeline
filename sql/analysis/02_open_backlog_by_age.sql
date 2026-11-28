SELECT
    CASE
        WHEN now() - created_at < interval '7 days'   THEN '1. under 7 days'
        WHEN now() - created_at < interval '30 days'  THEN '2. 7 to 30 days'
        WHEN now() - created_at < interval '365 days' THEN '3. 30 days to 1 year'
        ELSE '4. over 1 year'
    END AS age_bucket,
    count(*) AS open_requests
FROM marts.fct_service_requests
WHERE is_open
GROUP BY age_bucket
ORDER BY age_bucket;