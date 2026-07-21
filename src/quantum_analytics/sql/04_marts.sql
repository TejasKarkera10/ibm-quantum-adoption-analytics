-- Marts: curated, business-facing tables that power the dashboards. Each
-- answers one analytical question and is the "self-service" layer analysts
-- and BI tools read from.

-- Daily activity: the core engagement time series.
CREATE OR REPLACE TABLE mart_daily_activity AS
SELECT
    d.date_day,
    d.week_start,
    d.month_start,
    COUNT(DISTINCT f.user_id)                    AS active_users,
    COUNT(f.job_id)                              AS jobs,
    COUNT(f.job_id) FILTER (WHERE f.is_completed) AS jobs_completed,
    SUM(f.shots)                                 AS shots,
    COUNT(DISTINCT f.user_id) FILTER (WHERE f.tenure_days = 0) AS new_active_users
FROM dim_date d
LEFT JOIN fct_jobs f ON f.date_day = d.date_day
GROUP BY 1, 2, 3
ORDER BY 1;

-- New-user acquisition by signup day and channel (adoption funnel input).
CREATE OR REPLACE TABLE mart_signups AS
SELECT
    signup_cohort,
    channel,
    COUNT(*)                              AS signups,
    COUNT(*) FILTER (WHERE is_activated)  AS activated
FROM dim_user
GROUP BY 1, 2
ORDER BY 1, 2;

-- Monthly cohort retention: of a signup cohort, how many were active N
-- months later. The classic self-service retention grid.
CREATE OR REPLACE TABLE mart_cohort_retention AS
WITH cohort_size AS (
    SELECT signup_cohort, COUNT(*) AS cohort_users
    FROM dim_user GROUP BY 1
),
activity AS (
    SELECT DISTINCT
        f.signup_cohort,
        f.user_id,
        date_diff(
            'month', f.signup_cohort, date_trunc('month', f.date_day)::DATE
        ) AS month_number
    FROM fct_jobs f
)
SELECT
    a.signup_cohort,
    a.month_number,
    cs.cohort_users,
    COUNT(DISTINCT a.user_id)                                  AS retained_users,
    ROUND(COUNT(DISTINCT a.user_id) * 1.0 / cs.cohort_users, 4) AS retention_rate
FROM activity a
JOIN cohort_size cs USING (signup_cohort)
WHERE a.month_number >= 0
GROUP BY 1, 2, 3
ORDER BY 1, 2;

-- Backend utilization: usage mix across devices/simulators.
CREATE OR REPLACE TABLE mart_backend_utilization AS
SELECT
    b.backend,
    b.kind,
    b.max_qubits,
    COUNT(f.job_id)                       AS jobs,
    COUNT(DISTINCT f.user_id)             AS users,
    ROUND(AVG(f.qubits), 1)               AS avg_qubits,
    ROUND(AVG(f.depth), 1)                AS avg_depth,
    ROUND(100.0 * COUNT(f.job_id) FILTER (WHERE f.is_completed)
          / NULLIF(COUNT(f.job_id), 0), 1) AS completion_rate_pct
FROM dim_backend b
LEFT JOIN fct_jobs f USING (backend)
GROUP BY 1, 2, 3
ORDER BY jobs DESC;

-- Per-user engagement, split around the feature launch, for the experiment
-- readout (jobs per active user, pre vs post).
CREATE OR REPLACE TABLE mart_user_engagement AS
SELECT
    f.user_id,
    f.channel,
    (f.date_day >= DATE '2026-01-15') AS post_launch,
    COUNT(f.job_id)                   AS jobs
FROM fct_jobs f
GROUP BY 1, 2, 3;
