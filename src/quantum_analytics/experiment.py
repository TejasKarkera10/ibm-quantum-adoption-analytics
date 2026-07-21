"""Experiment readout: did the transpiler launch increase hardware adoption?

A small, honest inferential-stats layer on top of the marts - the kind of
question ("did this feature move the metric?") the role expects a data
scientist to answer rigorously rather than by eyeballing a line chart.

We test the share of jobs run on real quantum hardware (vs simulators)
before vs after the launch. Hardware share is measured per job, so - unlike
a lifetime jobs-per-user comparison - it is not confounded by user tenure
or unequal window lengths, which makes it a clean quasi-experimental read.
We use a two-proportion z-test plus the absolute lift in percentage points.
This is a retrospective, non-randomized comparison, so it is framed as a
directional read, not causal proof.
"""

from __future__ import annotations

import numpy as np
from scipy import stats

_QUERY = """
SELECT (f.date_day >= DATE '2026-01-15') AS post_launch,
       COUNT(*)                                             AS n,
       SUM(CASE WHEN b.kind = 'hardware' THEN 1 ELSE 0 END) AS hw
FROM fct_jobs f
JOIN dim_backend b ON b.backend = f.backend
GROUP BY 1 ORDER BY 1
"""


def hardware_adoption_readout(con) -> dict:
    df = con.execute(_QUERY).fetch_df().set_index("post_launch")
    n_pre, hw_pre = int(df.loc[False, "n"]), int(df.loc[False, "hw"])
    n_post, hw_post = int(df.loc[True, "n"]), int(df.loc[True, "hw"])

    p_pre, p_post = hw_pre / n_pre, hw_post / n_post

    # Two-proportion z-test (pooled).
    p_pool = (hw_pre + hw_post) / (n_pre + n_post)
    se = np.sqrt(p_pool * (1 - p_pool) * (1 / n_pre + 1 / n_post))
    z = (p_post - p_pre) / se
    p_value = 2 * (1 - stats.norm.cdf(abs(z)))

    # 95% CI on the difference in proportions (unpooled SE).
    se_diff = np.sqrt(p_pre * (1 - p_pre) / n_pre + p_post * (1 - p_post) / n_post)
    lo, hi = (p_post - p_pre) - 1.96 * se_diff, (p_post - p_pre) + 1.96 * se_diff

    return {
        "metric": "Hardware job share",
        "pre_pct": round(100 * p_pre, 1),
        "post_pct": round(100 * p_post, 1),
        "lift_pp": round(100 * (p_post - p_pre), 1),
        "z_stat": round(float(z), 2),
        "p_value": float(p_value),
        "ci95_pp": [round(100 * lo, 1), round(100 * hi, 1)],
        "n_pre": n_pre,
        "n_post": n_post,
    }
