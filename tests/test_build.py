EXPECTED_TABLES = {
    "stg_users", "stg_jobs", "dim_date", "dim_user", "dim_backend",
    "fct_jobs", "mart_daily_activity", "mart_signups",
    "mart_cohort_retention", "mart_backend_utilization", "mart_user_engagement",
}


def _tables(con):
    return {r[0] for r in con.execute("SHOW TABLES").fetchall()}


def test_all_models_materialized(con):
    assert EXPECTED_TABLES <= _tables(con)


def test_fact_grain_is_one_row_per_job(con):
    total = con.execute("SELECT COUNT(*) FROM fct_jobs").fetchone()[0]
    distinct = con.execute("SELECT COUNT(DISTINCT job_id) FROM fct_jobs").fetchone()[0]
    assert total == distinct > 0


def test_fact_rowcount_matches_source(con):
    fct = con.execute("SELECT COUNT(*) FROM fct_jobs").fetchone()[0]
    stg = con.execute("SELECT COUNT(*) FROM stg_jobs").fetchone()[0]
    assert fct == stg


def test_star_schema_joins_cleanly(con):
    # Every fact row must resolve to a user and a backend dimension row.
    orphans = con.execute(
        "SELECT COUNT(*) FROM fct_jobs f "
        "LEFT JOIN dim_user u USING (user_id) "
        "LEFT JOIN dim_backend b USING (backend) "
        "WHERE u.user_id IS NULL OR b.backend IS NULL"
    ).fetchone()[0]
    assert orphans == 0
