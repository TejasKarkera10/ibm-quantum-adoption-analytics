"""IBM Quantum Adoption Analytics - self-service BI dashboard.

Reads only the curated marts and the governed metrics layer (never raw
tables), the way a Superset/Cognos dashboard would sit on top of a
warehouse. Run: streamlit run app.py
"""

import sys
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).parent / "src"))

from quantum_analytics import dq, experiment, metrics
from quantum_analytics.build import build
from quantum_analytics.config import FEATURE_LAUNCH_DATE, WAREHOUSE

# Validated light-mode palette tokens.
BLUE, GREEN, AMBER, RED = "#2a78d6", "#0ca30c", "#eda100", "#d03b3b"
INK, INK2, MUTED, GRID = "#0b0b0b", "#52514e", "#898781", "#e1e0d9"
# Sequential blue ramp for the retention heatmap.
SEQ = ["#cde2fb", "#9ec5f4", "#5598e7", "#2a78d6", "#184f95", "#0d366b"]

st.set_page_config(page_title="IBM Quantum Adoption Analytics", page_icon="⚛️",
                   layout="wide")


def _axis(**kw):
    return alt.Axis(labelColor=MUTED, titleColor=INK2, gridColor=GRID,
                    domainColor="#c3c2b7", tickColor="#c3c2b7", **kw)


@st.cache_resource
def warehouse():
    if not Path(WAREHOUSE).exists():
        with st.spinner("First run: building the warehouse (generate → model → test)…"):
            build()
    import duckdb

    return duckdb.connect(str(WAREHOUSE), read_only=True)


@st.cache_data
def q(sql: str) -> pd.DataFrame:
    return warehouse().execute(sql).fetch_df()


@st.cache_data
def metric(name: str) -> pd.DataFrame:
    return metrics.compute(name, warehouse())


con = warehouse()

st.title("IBM Quantum · Adoption & Usage Analytics")
st.markdown(
    "A self-service analytics layer on IBM-Quantum-style platform data: raw "
    "usage events flow through a tested **SQL model** into a **star schema** "
    "and curated marts, a governed **semantic metrics layer** standardizes the "
    "KPIs, and these dashboards sit on top - the way a BI tool reads a warehouse."
)
st.caption(
    "Stack: Python · DuckDB (SQL warehouse) · dimensional modeling · semantic "
    "metrics layer (YAML) · data-quality tests · SciPy (experiment readout) · "
    "Altair · Streamlit · pytest. Synthetic data, seeded & reproducible - see README."
)

tab_exec, tab_adopt, tab_backend, tab_gov = st.tabs(
    ["📈 Executive overview", "🚀 Adoption & retention",
     "🖥️ Backend utilization", "📚 Metric catalog & experiment"]
)

# ------------------------------------------------------------- executive
with tab_exec:
    mau = metric("monthly_active_users")
    jobs = metric("jobs_run")
    jpau = metric("jobs_per_active_user")
    hw = metric("hardware_job_share")

    latest_mau = int(mau.value.iloc[-1])
    prev_mau = int(mau.value.iloc[-2])
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Monthly active users", f"{latest_mau:,}",
              f"{latest_mau - prev_mau:+,} vs prior month")
    k2.metric("Jobs run (latest month)", f"{int(jobs.value.iloc[-1]):,}")
    k3.metric("Activation rate", f"{metrics.scalar('activation_rate', con):.0%}")
    k4.metric("Job completion rate", f"{metrics.scalar('job_completion_rate', con):.0%}")

    left, right = st.columns(2)
    with left:
        st.subheader("Monthly active users")
        area = (
            alt.Chart(mau).mark_area(
                line={"color": BLUE, "strokeWidth": 2},
                color=alt.Gradient(gradient="linear",
                    stops=[alt.GradientStop(color="#fcfcfb", offset=0),
                           alt.GradientStop(color="#cde2fb", offset=1)],
                    x1=1, x2=1, y1=1, y2=0))
            .encode(
                x=alt.X("period:T", title=None, axis=_axis()),
                y=alt.Y("value:Q", title="Active users", axis=_axis()),
                tooltip=[alt.Tooltip("period:T", title="Month"),
                         alt.Tooltip("value:Q", title="MAU", format=",")])
            .properties(height=280))
        st.altair_chart(area, width="stretch")
    with right:
        st.subheader("Engagement depth (jobs per active user)")
        line = (
            alt.Chart(jpau).mark_line(color=BLUE, strokeWidth=2, point=True)
            .encode(
                x=alt.X("period:T", title=None, axis=_axis()),
                y=alt.Y("value:Q", title="Jobs / active user", axis=_axis()),
                tooltip=[alt.Tooltip("period:T", title="Month"),
                         alt.Tooltip("value:Q", title="Jobs/user", format=".1f")])
            .properties(height=280))
        st.altair_chart(line, width="stretch")

    st.subheader("Hardware adoption over time")
    st.caption(f"Share of jobs run on real quantum hardware vs simulators. The "
               f"dashed line marks the {FEATURE_LAUNCH_DATE} transpiler launch; "
               f"the step up after it is quantified on the experiment tab.")
    hw = hw.assign(pct=hw.value * 100)
    hw_line = (
        alt.Chart(hw).mark_line(color=BLUE, strokeWidth=2, point=True)
        .encode(
            x=alt.X("period:T", title=None, axis=_axis()),
            y=alt.Y("pct:Q", title="Share of jobs on hardware (%)",
                    scale=alt.Scale(domainMin=0), axis=_axis(format=".0f")),
            tooltip=[alt.Tooltip("period:T", title="Month"),
                     alt.Tooltip("pct:Q", title="Hardware share", format=".1f")]))
    launch_df = pd.DataFrame({"x": [pd.Timestamp(FEATURE_LAUNCH_DATE)]})
    launch_rule = (alt.Chart(launch_df).mark_rule(color=MUTED, strokeDash=[4, 3])
                   .encode(x="x:T"))
    launch_txt = (alt.Chart(launch_df).mark_text(
        align="left", dx=4, dy=-6, color=INK2, fontSize=11)
        .encode(x="x:T", y=alt.value(6), text=alt.value("transpiler launch")))
    st.altair_chart((hw_line + launch_rule + launch_txt).properties(height=260),
                    width="stretch")

# ------------------------------------------------------- adoption/retention
with tab_adopt:
    st.subheader("New signups & activation by channel")
    signups = q("SELECT * FROM mart_signups")
    by_channel = (signups.groupby("channel", as_index=False)
                  .agg(signups=("signups", "sum"), activated=("activated", "sum")))
    by_channel["activation_rate"] = by_channel.activated / by_channel.signups
    bars = (
        alt.Chart(by_channel).mark_bar(color=BLUE, cornerRadiusTopRight=4,
                                       cornerRadiusBottomRight=4)
        .encode(
            x=alt.X("signups:Q", title="Signups", axis=_axis()),
            y=alt.Y("channel:N", sort="-x", title=None, axis=_axis()),
            tooltip=["channel:N", alt.Tooltip("signups:Q", format=","),
                     alt.Tooltip("activation_rate:Q", title="Activation", format=".0%")])
        .properties(height=180))
    st.altair_chart(bars, width="stretch")

    st.subheader("Monthly cohort retention")
    st.caption("Of each signup cohort, the share still running jobs N months later. "
               "The diagonal fade is the expected engagement decay; brighter cells "
               "deeper into a row mean stickier cohorts.")
    ret = q("SELECT * FROM mart_cohort_retention WHERE month_number <= 8")
    ret["cohort"] = pd.to_datetime(ret.signup_cohort).dt.strftime("%Y-%m")
    heat = (
        alt.Chart(ret).mark_rect().encode(
            x=alt.X("month_number:O", title="Months since signup",
                    axis=_axis(labelAngle=0)),
            y=alt.Y("cohort:N", title="Signup cohort", sort="descending", axis=_axis()),
            color=alt.Color("retention_rate:Q",
                            scale=alt.Scale(range=SEQ, domain=[0, 1]),
                            legend=alt.Legend(title="Retention", format=".0%",
                                              labelColor=INK2, titleColor=INK2)),
            tooltip=[alt.Tooltip("cohort:N", title="Cohort"),
                     alt.Tooltip("month_number:O", title="Month"),
                     alt.Tooltip("retention_rate:Q", title="Retained", format=".1%"),
                     alt.Tooltip("cohort_users:Q", title="Cohort size")])
        .properties(height=360))
    st.altair_chart(heat, width="stretch")

# --------------------------------------------------------- backend usage
with tab_backend:
    st.subheader("Usage across quantum backends")
    bu = q("SELECT * FROM mart_backend_utilization ORDER BY jobs DESC")
    chart = (
        alt.Chart(bu).mark_bar(cornerRadiusTopRight=4, cornerRadiusBottomRight=4)
        .encode(
            x=alt.X("jobs:Q", title="Jobs run", axis=_axis()),
            y=alt.Y("backend:N", sort="-x", title=None, axis=_axis(labelLimit=200)),
            color=alt.Color("kind:N",
                            scale=alt.Scale(domain=["hardware", "simulator"],
                                            range=[BLUE, AMBER]),
                            legend=alt.Legend(title="Backend type", orient="top",
                                              labelColor=INK2, titleColor=INK2)),
            tooltip=["backend:N", "kind:N", alt.Tooltip("jobs:Q", format=","),
                     alt.Tooltip("users:Q", format=","),
                     alt.Tooltip("avg_qubits:Q", title="Avg qubits"),
                     alt.Tooltip("completion_rate_pct:Q", title="Completion %")])
        .properties(height=260))
    st.altair_chart(chart, width="stretch")

    st.dataframe(
        bu.rename(columns={
            "backend": "Backend", "kind": "Type", "max_qubits": "Max qubits",
            "jobs": "Jobs", "users": "Users", "avg_qubits": "Avg qubits",
            "avg_depth": "Avg depth", "completion_rate_pct": "Completion %"}),
        hide_index=True, width="stretch")

# --------------------------------------------------- governance / catalog
with tab_gov:
    st.subheader("Governed metric catalog")
    st.markdown(
        "Every KPI on these dashboards resolves through one **semantic layer** "
        "(`metrics/metrics.yml`), so a metric is defined once and means the same "
        "thing everywhere. Each entry is a lightweight data contract - owner, "
        "grain, unit, and definition.")
    st.dataframe(metrics.catalog(), hide_index=True, width="stretch")

    st.subheader("Data-quality gate")
    st.markdown("The pipeline runs these dbt-style tests on every build; the marts "
                "are only trusted if all pass.")
    checks = dq.run_all(con)
    dq_df = pd.DataFrame(
        [{"Check": n, "Status": "✅ pass" if ok else "❌ FAIL", "Detail": d}
         for n, ok, d in checks])
    st.dataframe(dq_df, hide_index=True, width="stretch")

    st.subheader("Experiment readout: did the transpiler launch lift hardware adoption?")
    r = experiment.hardware_adoption_readout(con)
    st.markdown(
        f"Comparing hardware job share before vs after the "
        f"**{FEATURE_LAUNCH_DATE}** launch (two-proportion z-test):")
    e1, e2, e3, e4 = st.columns(4)
    e1.metric("Pre-launch", f"{r['pre_pct']}%")
    e2.metric("Post-launch", f"{r['post_pct']}%", f"{r['lift_pp']:+} pp")
    e3.metric("p-value", f"{r['p_value']:.1e}" if r["p_value"] > 1e-16 else "<1e-16")
    e4.metric("95% CI (pp)", f"{r['ci95_pp'][0]}–{r['ci95_pp'][1]}")
    verdict = ("statistically significant increase" if r["p_value"] < 0.05
               and r["ci95_pp"][0] > 0 else "no significant change")
    st.markdown(
        f"**Read:** hardware adoption rose **{r['lift_pp']} percentage points** "
        f"({r['pre_pct']}% → {r['post_pct']}%), a {verdict} (z = {r['z_stat']}, "
        f"n = {r['n_pre']:,} pre / {r['n_post']:,} post). Retrospective and "
        f"non-randomized, so this is a directional read, not causal proof.")
