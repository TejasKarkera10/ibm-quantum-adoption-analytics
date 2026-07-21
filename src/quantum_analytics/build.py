"""Build the warehouse: load raw events, run the SQL models in order.

This is the analytical pipeline's orchestration step - the equivalent of an
Airflow DAG run or `dbt build`. It is deterministic and idempotent: running
it from scratch always reproduces the same warehouse, which is what makes
the downstream metrics trustworthy and auditable.

Run:  python -m quantum_analytics.build
"""

from __future__ import annotations

import duckdb
import pandas as pd

from quantum_analytics.config import BACKENDS, DATA_DIR, SQL_DIR, WAREHOUSE
from quantum_analytics.generate import generate

# SQL models run in dependency order (staging -> dims -> facts -> marts).
MODEL_FILES = ["01_staging.sql", "02_dims.sql", "03_facts.sql", "04_marts.sql"]


def build(seed: int = 42, db_path=WAREHOUSE) -> duckdb.DuckDBPyConnection:
    """Materialize the full warehouse and return an open connection."""
    DATA_DIR.mkdir(exist_ok=True)
    if db_path != ":memory:":
        from pathlib import Path

        Path(db_path).unlink(missing_ok=True)

    con = duckdb.connect(str(db_path))

    # Land raw events + the backend seed as base tables.
    raw = generate(seed=seed)
    con.register("raw_users_df", raw["raw_users"])
    con.register("raw_jobs_df", raw["raw_jobs"])
    con.execute("CREATE TABLE raw_users AS SELECT * FROM raw_users_df")
    con.execute("CREATE TABLE raw_jobs AS SELECT * FROM raw_jobs_df")
    con.register("seed_backends_df", pd.DataFrame(BACKENDS))
    con.execute("CREATE TABLE seed_backends AS SELECT * FROM seed_backends_df")

    for fname in MODEL_FILES:
        sql = (SQL_DIR / fname).read_text()
        con.execute(sql)

    # Drop the registered staging frames so SHOW TABLES reflects only the
    # modeled warehouse.
    for rel in ("raw_users_df", "raw_jobs_df", "seed_backends_df"):
        con.unregister(rel)

    return con


def connect(db_path=WAREHOUSE) -> duckdb.DuckDBPyConnection:
    """Open the already-built warehouse read-only for the app/metrics."""
    return duckdb.connect(str(db_path), read_only=True)


if __name__ == "__main__":
    con = build()
    tables = con.execute("SHOW TABLES").fetchall()
    print("built tables:", [t[0] for t in tables])
    for t in ["fct_jobs", "dim_user", "mart_daily_activity", "mart_cohort_retention"]:
        n = con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        print(f"  {t}: {n:,} rows")
