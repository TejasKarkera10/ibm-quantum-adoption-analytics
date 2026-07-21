from quantum_analytics.experiment import hardware_adoption_readout


def test_readout_detects_positive_hardware_lift(con):
    r = hardware_adoption_readout(con)
    # The simulator seeds a genuine post-launch hardware bump.
    assert r["lift_pp"] > 0
    assert r["p_value"] < 0.05
    assert r["n_pre"] > 0 and r["n_post"] > 0


def test_confidence_interval_excludes_zero_when_significant(con):
    r = hardware_adoption_readout(con)
    lo, hi = r["ci95_pp"]
    assert lo <= r["lift_pp"] <= hi
    assert lo > 0  # significant positive effect => CI above zero
