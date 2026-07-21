from quantum_analytics import metrics


def test_catalog_lists_all_metrics(con):
    cat = metrics.catalog()
    assert len(cat) >= 6
    assert {"Metric", "Definition", "Grain", "Unit", "Owner"} <= set(cat.columns)


def test_ratio_metrics_are_in_unit_interval(con):
    for name in ["activation_rate", "job_completion_rate"]:
        v = metrics.scalar(name, con)
        assert 0.0 <= v <= 1.0


def test_mau_is_positive_and_monthly(con):
    mau = metrics.compute("monthly_active_users", con)
    assert (mau["value"] > 0).all()
    assert mau["period"].is_monotonic_increasing


def test_metric_matches_hand_computation(con):
    """The semantic-layer activation_rate must equal a direct computation -
    proving the governed definition and the warehouse agree."""
    via_metric = metrics.scalar("activation_rate", con)
    direct = con.execute(
        "SELECT AVG(CASE WHEN is_activated THEN 1.0 ELSE 0 END) FROM dim_user"
    ).fetchone()[0]
    assert abs(via_metric - direct) < 1e-9
