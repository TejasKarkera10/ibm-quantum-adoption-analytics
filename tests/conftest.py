import pytest

from quantum_analytics.build import build


@pytest.fixture(scope="session")
def con():
    """Build the warehouse once in-memory for the whole test session."""
    connection = build(seed=7, db_path=":memory:")
    yield connection
    connection.close()
