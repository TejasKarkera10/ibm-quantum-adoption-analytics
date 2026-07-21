# IBM Quantum Adoption & Usage Analytics

An analytics-engineering project that turns raw platform-usage events into
governed, self-service dashboards, built to mirror the IBM Quantum Data &
Analytics remit: understand customer adoption, product usage, and engagement
on trusted, documented data.

Raw usage events flow through a tested **SQL transformation layer** into a
**dimensional model** (star schema) and curated marts; a governed **semantic
metrics layer** standardizes every KPI so it means one thing everywhere; and a
Streamlit BI app sits on top the way Superset or Cognos reads a warehouse.

| Executive overview | Adoption & retention | Metric catalog & experiment |
|---|---|---|
| ![Executive](docs/exec.png) | ![Adoption](docs/adopt.png) | ![Governance](docs/gov.png) |

## What it does

- **Models the data properly.** Raw `users` and `jobs` events land in a
  warehouse, get cleaned in staging views, then built into a star schema
  (`dim_user`, `dim_backend`, `dim_date`, `fct_jobs` at one-row-per-job grain)
  and curated marts, run in dependency order by a reproducible pipeline.
- **Governs the metrics.** Every KPI (MAU, activation rate, jobs per active
  user, hardware share, completion rate) is defined once in a semantic layer
  (`metrics/metrics.yml`) with an owner, grain, unit, and the exact SQL. The
  dashboard resolves metrics through that layer instead of hand-rolling them.
- **Tests the pipeline.** dbt-style data-quality checks (uniqueness, not-null,
  referential integrity, range) gate the marts on every build.
- **Answers a product question rigorously.** A two-proportion z-test measures
  whether a mid-year transpiler launch lifted hardware adoption, with effect
  size, confidence interval, and an honest non-causal framing.
- **Serves it self-service.** Four dashboards: executive overview, adoption &
  cohort retention, backend utilization, and a governance tab (metric catalog +
  data-quality gate + experiment readout).

## Quickstart

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
make build    # generate events, run the SQL models, materialize the warehouse
make test     # 12 tests: model build, data quality, metric correctness, experiment
make app      # launch the BI dashboards
```

No credentials or external services: the warehouse is a local DuckDB file,
built from seeded synthetic data, so every run is reproducible.

## Architecture

```
raw_users, raw_jobs         (seeded synthetic events)
        │
        ▼  01_staging.sql        clean + type
   stg_users, stg_jobs
        │
        ▼  02_dims.sql / 03_facts.sql
   dim_user, dim_backend, dim_date, fct_jobs      (star schema)
        │
        ▼  04_marts.sql
   mart_daily_activity, mart_signups, mart_cohort_retention,
   mart_backend_utilization, mart_user_engagement
        │
        ├─ metrics/metrics.yml   governed semantic layer (KPI = one definition)
        ├─ dq.py                 data-quality gate (dbt-style tests)
        └─ app.py                Streamlit BI dashboards
```

## Selected results (seeded run)

| Metric | Value |
|---|---|
| Users / jobs modeled | 4,000 users, ~44k jobs over 12 months |
| Activation rate | ~71% of signups submit a job |
| Job completion rate | ~94% |
| Data-quality checks | 8 / 8 passing |
| Transpiler launch effect | hardware share +7.0 pp (36.6% to 43.6%), z = 14.5, p < 1e-16, 95% CI [6.1, 8.0] pp |

## Design decisions

- **Semantic layer over convenience queries.** The dashboard never computes a
  KPI inline; it asks the metrics layer. A test asserts the layer's
  `activation_rate` equals a direct warehouse computation, so definition and
  data can never silently drift.
- **The experiment avoids a tempting confound.** A naive "jobs per user, pre vs
  post" comparison looks negative purely because of user-tenure decay and
  unequal window lengths. Hardware share is measured per job, so it is not
  confounded by tenure, which makes it the honest metric to test the launch on.
- **Reproducible by construction.** One seed drives event generation; the build
  is idempotent; metrics and tests read the same warehouse. That is what makes
  the numbers auditable.

## Honest limitations

- Data is **synthetic** (seeded), designed to exhibit realistic adoption,
  onboarding drop-off, engagement decay, and a launch effect. It is a
  demonstration of the analytics-engineering method, not real IBM data.
- The experiment is retrospective and non-randomized: a directional read, not
  causal proof.

## What I'd build next for production

1. **Warehouse-native modeling** on the real stack (dbt on Postgres/Trino or
   watsonx.data), with the same tests as CI checks.
2. **Orchestration** via Airflow with freshness SLAs and incremental models.
3. **Lineage & contracts** surfaced from the semantic layer, plus access
   controls on the marts.
4. **More metrics** (feature adoption funnels, expansion/retention curves by
   plan) and alerting on metric anomalies.

## Project layout

```
├── app.py                          # Streamlit BI dashboards
├── metrics/metrics.yml             # governed semantic metrics layer
├── src/quantum_analytics/
│   ├── generate.py                 # seeded synthetic event generator
│   ├── sql/                        # staging -> dims -> facts -> marts
│   ├── build.py                    # pipeline: load raw, run models in order
│   ├── metrics.py                  # resolve/compute metrics from the YAML layer
│   ├── dq.py                       # dbt-style data-quality checks
│   └── experiment.py               # two-proportion z-test readout
└── tests/                          # 12 tests, warehouse built in-memory
```
