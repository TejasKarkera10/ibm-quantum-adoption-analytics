-- Dimensional model: conformed dimensions for the star schema.

-- Date spine covering the full activity window, with calendar attributes
-- for time-series rollups.
CREATE OR REPLACE TABLE dim_date AS
WITH bounds AS (
    SELECT MIN(submitted_date) AS d0, MAX(submitted_date) AS d1 FROM stg_jobs
),
days AS (
    SELECT UNNEST(range(d0, d1 + INTERVAL 1 DAY, INTERVAL 1 DAY))::DATE AS date_day
    FROM bounds
)
SELECT
    date_day,
    date_trunc('week',  date_day)::DATE  AS week_start,
    date_trunc('month', date_day)::DATE  AS month_start,
    EXTRACT(dow  FROM date_day)          AS day_of_week,
    EXTRACT(dow  FROM date_day) IN (0, 6) AS is_weekend
FROM days;

-- User dimension: attributes + a cohort key (signup month) for retention.
CREATE OR REPLACE TABLE dim_user AS
SELECT
    u.user_id,
    u.signup_date,
    date_trunc('month', u.signup_date)::DATE AS signup_cohort,
    u.channel,
    u.country,
    MIN(j.submitted_at)                      AS first_job_at,
    (MIN(j.submitted_at) IS NOT NULL)        AS is_activated
FROM stg_users u
LEFT JOIN stg_jobs j USING (user_id)
GROUP BY 1, 2, 3, 4, 5;

-- Backend dimension: static device metadata joined to the config seed.
CREATE OR REPLACE TABLE dim_backend AS
SELECT DISTINCT
    j.backend,
    b.kind,
    b.qubits AS max_qubits
FROM stg_jobs j
LEFT JOIN seed_backends b USING (backend);
