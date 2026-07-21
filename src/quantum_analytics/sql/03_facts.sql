-- Fact table: grain = one quantum job. Foreign keys to every dimension,
-- plus the additive measures used across the marts.

CREATE OR REPLACE TABLE fct_jobs AS
SELECT
    j.job_id,
    j.user_id,
    j.backend,
    j.submitted_date        AS date_day,
    du.signup_cohort,
    du.channel,
    j.qubits,
    j.depth,
    j.shots,
    j.status,
    j.is_completed,
    -- days between signup and this job: the tenure axis for retention.
    date_diff('day', du.signup_date, j.submitted_date) AS tenure_days
FROM stg_jobs j
LEFT JOIN dim_user du USING (user_id);
