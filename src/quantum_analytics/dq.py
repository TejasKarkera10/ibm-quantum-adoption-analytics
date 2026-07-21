"""Data-quality checks on the built warehouse.

These are the dbt-style tests an analytics-engineering pipeline runs on
every build: uniqueness of keys, not-null on required columns, referential
integrity between facts and dimensions, and accepted-value / range checks.
Each returns (passed, detail) so they can drive both pytest and a runtime
gate before the marts are trusted.
"""

from __future__ import annotations


def _count(con, sql: str) -> int:
    return int(con.execute(sql).fetchone()[0])


def check_unique(con, table: str, key: str) -> tuple[bool, str]:
    dupes = _count(
        con,
        f"SELECT COUNT(*) FROM (SELECT {key} FROM {table} "
        f"GROUP BY {key} HAVING COUNT(*) > 1)",
    )
    return dupes == 0, f"{table}.{key} duplicates: {dupes}"


def check_not_null(con, table: str, col: str) -> tuple[bool, str]:
    nulls = _count(con, f"SELECT COUNT(*) FROM {table} WHERE {col} IS NULL")
    return nulls == 0, f"{table}.{col} nulls: {nulls}"


def check_referential(con, child, child_key, parent, parent_key) -> tuple[bool, str]:
    orphans = _count(
        con,
        f"SELECT COUNT(*) FROM {child} c "
        f"LEFT JOIN {parent} p ON c.{child_key} = p.{parent_key} "
        f"WHERE p.{parent_key} IS NULL",
    )
    return orphans == 0, f"{child}.{child_key} orphans vs {parent}: {orphans}"


def check_range(con, table, col, lo, hi) -> tuple[bool, str]:
    bad = _count(con, f"SELECT COUNT(*) FROM {table} WHERE {col} < {lo} OR {col} > {hi}")
    return bad == 0, f"{table}.{col} out of [{lo},{hi}]: {bad}"


def run_all(con) -> list[tuple[str, bool, str]]:
    """Run the full suite; returns (name, passed, detail) per check."""
    checks = [
        ("unique fct_jobs.job_id", *check_unique(con, "fct_jobs", "job_id")),
        ("unique dim_user.user_id", *check_unique(con, "dim_user", "user_id")),
        ("not_null fct_jobs.user_id", *check_not_null(con, "fct_jobs", "user_id")),
        ("not_null fct_jobs.backend", *check_not_null(con, "fct_jobs", "backend")),
        (
            "ref fct_jobs.user_id -> dim_user",
            *check_referential(con, "fct_jobs", "user_id", "dim_user", "user_id"),
        ),
        (
            "ref fct_jobs.backend -> dim_backend",
            *check_referential(con, "fct_jobs", "backend", "dim_backend", "backend"),
        ),
        ("range fct_jobs.qubits", *check_range(con, "fct_jobs", "qubits", 1, 156)),
        (
            "range retention_rate",
            *check_range(con, "mart_cohort_retention", "retention_rate", 0, 1),
        ),
    ]
    return checks
