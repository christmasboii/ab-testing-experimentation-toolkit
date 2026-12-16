"""Paths and constants."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "cookie_cats.csv"
REPORTS = ROOT / "reports"
EXPORTS = ROOT / "exports"
SEED = 42
ALPHA = 0.05
N_BOOT = 10_000
CONTROL, TREATMENT = "gate_30", "gate_40"
