"""Resolve and compute governed metrics from the semantic layer.

The point of a semantic layer is that a metric is defined once and computed
the same way everywhere. This module loads the YAML contract and executes a
metric's SQL against the warehouse - so the dashboard never hand-rolls a
KPI, it asks the metrics layer for it.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd
import yaml

from quantum_analytics.config import METRICS_FILE


@dataclass
class Metric:
    name: str
    label: str
    description: str
    owner: str
    grain: str
    unit: str
    sql: str


def load_metrics(path=METRICS_FILE) -> dict[str, Metric]:
    raw = yaml.safe_load(path.read_text())
    return {m["name"]: Metric(**m) for m in raw["metrics"]}


def catalog() -> pd.DataFrame:
    """The metric catalog - the human-readable governance view."""
    metrics = load_metrics()
    return pd.DataFrame(
        [
            {
                "Metric": m.label,
                "Definition": m.description.strip(),
                "Grain": m.grain,
                "Unit": m.unit,
                "Owner": m.owner,
            }
            for m in metrics.values()
        ]
    )


def compute(name: str, con) -> pd.DataFrame:
    """Run one metric's SQL against an open warehouse connection."""
    metric = load_metrics()[name]
    return con.execute(metric.sql).fetch_df()


def scalar(name: str, con) -> float:
    """Convenience for overall-grain metrics that return a single value."""
    df = compute(name, con)
    return float(df["value"].iloc[-1])
