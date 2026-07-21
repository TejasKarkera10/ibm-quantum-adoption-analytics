"""Generate synthetic raw platform-usage events.

Two raw tables, shaped like what a product's event pipeline would land in a
warehouse before any modeling:

- raw_users: one row per registered account (signup date, channel, country).
- raw_jobs:  one row per quantum job submitted (user, backend, timestamp,
             qubits, shots, depth, status).

The generative process bakes in realistic behavior the downstream metrics
must surface: onboarding drop-off, per-user engagement that decays with
tenure, a heavier hardware mix for premium users, and a step-up in
jobs-per-user after the transpiler launch (so the experiment readout has a
real effect to find). Everything is seeded.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from quantum_analytics.config import (
    BACKENDS,
    CHANNELS,
    END_DATE,
    FEATURE_LAUNCH_DATE,
    N_USERS,
    SEED,
    START_DATE,
)

_COUNTRIES = ["US", "DE", "JP", "IN", "GB", "CA", "FR", "KR", "BR", "AU"]


def generate(seed: int = SEED) -> dict[str, pd.DataFrame]:
    rng = np.random.default_rng(seed)
    start = pd.Timestamp(START_DATE)
    end = pd.Timestamp(END_DATE)
    launch = pd.Timestamp(FEATURE_LAUNCH_DATE)
    span_days = (end - start).days

    # ---- users -------------------------------------------------------
    # Signups accelerate over the year (growing platform).
    signup_offsets = np.sort(
        (rng.beta(1.4, 1.0, N_USERS) * span_days).astype(int)
    )
    channel = rng.choice(CHANNELS, N_USERS, p=[0.62, 0.14, 0.16, 0.08])
    users = pd.DataFrame(
        {
            "user_id": [f"u{100000 + i}" for i in range(N_USERS)],
            "signup_date": [start + pd.Timedelta(days=int(d)) for d in signup_offsets],
            "channel": channel,
            "country": rng.choice(_COUNTRIES, N_USERS),
        }
    )
    # Engagement propensity per user (premium & partner engage more).
    base_rate = {"Open plan": 0.35, "Premium plan": 1.6, "Academic": 0.8, "Partner": 1.9}
    users["engagement"] = [
        max(0.02, rng.gamma(2.0, base_rate[c] / 2.0)) for c in users["channel"]
    ]
    # ~22% never activate (submit zero jobs) - onboarding drop-off.
    users["activated"] = rng.random(N_USERS) > 0.22

    # ---- jobs --------------------------------------------------------
    backends = pd.DataFrame(BACKENDS)
    hw_idx = backends.index[backends.kind == "hardware"].to_numpy()
    sim_idx = backends.index[backends.kind == "simulator"].to_numpy()

    rows = []
    for u in users.itertuples():
        if not u.activated:
            continue
        tenure = (end - u.signup_date).days
        if tenure < 1:
            continue
        # Expected jobs over tenure, with engagement and mild decay.
        exp_jobs = u.engagement * tenure * 0.12
        n_jobs = rng.poisson(min(exp_jobs, 1500))
        if n_jobs == 0:
            continue
        # Job days: more early (novelty), decaying with tenure.
        day_weights = np.exp(-np.linspace(0, 2.2, tenure))
        day_weights /= day_weights.sum()
        job_days = rng.choice(tenure, size=n_jobs, p=day_weights)
        for d in job_days:
            ts = u.signup_date + pd.Timedelta(
                days=int(d), seconds=int(rng.integers(0, 86400))
            )
            if ts > end:
                continue
            # Post-launch: premium/partner users run more jobs per session
            # (transpiler made larger circuits feasible) -> we model it as a
            # higher chance of hardware + slightly deeper circuits.
            post = ts >= launch
            prefer_hw = 0.25 + (0.20 if u.channel in ("Premium plan", "Partner") else 0.0)
            if post:
                prefer_hw += 0.08
            b = int(rng.choice(hw_idx) if rng.random() < prefer_hw else sim_idx[0])
            qmax = int(backends.loc[b, "qubits"])
            qubits = int(np.clip(rng.integers(2, qmax + 1), 2, qmax))
            depth = int(rng.gamma(3.0, 15 + (8 if post else 0)))
            shots = int(rng.choice([1024, 2048, 4096, 8192]))
            status = "completed" if rng.random() > 0.06 else rng.choice(
                ["error", "cancelled"], p=[0.7, 0.3]
            )
            rows.append(
                (u.user_id, backends.loc[b, "backend"], ts, qubits, depth, shots, status)
            )

    jobs = pd.DataFrame(
        rows,
        columns=["user_id", "backend", "submitted_at", "qubits", "depth", "shots", "status"],
    )
    jobs.insert(0, "job_id", [f"j{i:08d}" for i in range(len(jobs))])
    jobs = jobs.sort_values("submitted_at").reset_index(drop=True)

    users["signup_date"] = pd.to_datetime(users["signup_date"])
    return {"raw_users": users.drop(columns=["engagement", "activated"]), "raw_jobs": jobs}


if __name__ == "__main__":
    data = generate()
    for name, df in data.items():
        print(name, df.shape)
    print("date range:", data["raw_jobs"].submitted_at.min(), "->",
          data["raw_jobs"].submitted_at.max())
