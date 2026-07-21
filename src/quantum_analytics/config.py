"""Paths and simulation constants."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SQL_DIR = Path(__file__).resolve().parent / "sql"
DATA_DIR = PROJECT_ROOT / "data"
WAREHOUSE = DATA_DIR / "warehouse.duckdb"
METRICS_FILE = PROJECT_ROOT / "metrics" / "metrics.yml"

SEED = 42

# Simulation window: one year of IBM-Quantum-style platform usage.
START_DATE = "2025-07-01"
END_DATE = "2026-06-30"
N_USERS = 4000

# A feature launch we can measure with a hypothesis test: a new circuit
# transpiler released mid-window that we expect lifted jobs-per-active-user.
FEATURE_LAUNCH_DATE = "2026-01-15"

# Quantum backends (devices/simulators) users submit jobs to. Qubit counts
# echo IBM's real device families; utilization differs by tier.
BACKENDS = [
    {"backend": "ibmq_qasm_simulator", "kind": "simulator", "qubits": 32},
    {"backend": "ibm_brisbane", "kind": "hardware", "qubits": 127},
    {"backend": "ibm_sherbrooke", "kind": "hardware", "qubits": 127},
    {"backend": "ibm_torino", "kind": "hardware", "qubits": 133},
    {"backend": "ibm_fez", "kind": "hardware", "qubits": 156},
]

# Acquisition channels for the adoption funnel / segmentation.
CHANNELS = ["Open plan", "Premium plan", "Academic", "Partner"]
