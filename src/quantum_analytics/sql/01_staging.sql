-- Staging: clean and type the raw event tables. One staging view per raw
-- source, light transformations only (rename, cast, derive simple columns).

CREATE OR REPLACE VIEW stg_users AS
SELECT
    user_id,
    CAST(signup_date AS DATE)              AS signup_date,
    channel,
    country
FROM raw_users;

CREATE OR REPLACE VIEW stg_jobs AS
SELECT
    job_id,
    user_id,
    backend,
    CAST(submitted_at AS TIMESTAMP)        AS submitted_at,
    CAST(submitted_at AS DATE)             AS submitted_date,
    qubits,
    depth,
    shots,
    status,
    (status = 'completed')                 AS is_completed
FROM raw_jobs;
