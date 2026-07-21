from quantum_analytics import dq


def test_all_data_quality_checks_pass(con):
    results = dq.run_all(con)
    failures = [(name, detail) for name, ok, detail in results if not ok]
    assert not failures, f"data-quality failures: {failures}"


def test_suite_covers_key_checks(con):
    names = {name for name, _, _ in dq.run_all(con)}
    assert any("unique" in n for n in names)
    assert any("ref" in n for n in names)
    assert any("not_null" in n for n in names)
