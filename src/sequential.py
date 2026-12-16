"""Peeking simulation: how often does 'stop when p < 0.05' declare a winner in an A/A test?

Simulates experiments with K equally spaced looks at a binary metric, then compares
naive peeking with Pocock and O'Brien-Fleming boundaries (constants calibrated by simulation,
then evaluated on fresh simulations), plus power and average sample used under a real effect.
"""
from __future__ import annotations

import numpy as np


def simulate_z(p_a: float, p_b: float, n_per_arm: int, looks: int, sims: int, seed: int) -> np.ndarray:
    """z statistics at each look, shape (sims, looks)."""
    rng = np.random.default_rng(seed)
    step = n_per_arm // looks
    xa = rng.binomial(step, p_a, (sims, looks)).cumsum(1)
    xb = rng.binomial(step, p_b, (sims, looks)).cumsum(1)
    n = step * np.arange(1, looks + 1)
    pa, pb = xa / n, xb / n
    pool = (xa + xb) / (2 * n)
    se = np.sqrt(pool * (1 - pool) * 2 / n)
    return (pb - pa) / np.where(se == 0, np.nan, se)


def boundaries(kind: str, c: float, looks: int) -> np.ndarray:
    k = np.arange(1, looks + 1)
    if kind == "naive":
        return np.full(looks, 1.959964)
    if kind == "pocock":
        return np.full(looks, c)
    if kind == "obrien_fleming":
        return c * np.sqrt(looks / k)
    if kind == "fixed":
        b = np.full(looks, np.inf)
        b[-1] = 1.959964
        return b
    raise ValueError(kind)


def reject(z: np.ndarray, bound: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    hit = np.abs(np.nan_to_num(z)) >= bound
    any_hit = hit.any(1)
    first = np.where(any_hit, hit.argmax(1), z.shape[1] - 1)
    return any_hit, first


def calibrate(kind: str, z_null: np.ndarray, alpha: float = 0.05) -> float:
    lo, hi = 1.5, 5.0
    for _ in range(40):
        mid = (lo + hi) / 2
        rate = reject(z_null, boundaries(kind, mid, z_null.shape[1]))[0].mean()
        lo, hi = (mid, hi) if rate > alpha else (lo, mid)
    return hi


def run(p_base: float, effect: float, n_per_arm: int, looks: int = 14, sims: int = 20_000, seed: int = 42) -> list[dict]:
    z_cal = simulate_z(p_base, p_base, n_per_arm, looks, sims, seed)
    z_null = simulate_z(p_base, p_base, n_per_arm, looks, sims, seed + 1)
    z_alt = simulate_z(p_base, p_base + effect, n_per_arm, looks, sims, seed + 2)
    rows = []
    for kind in ["fixed", "naive", "pocock", "obrien_fleming"]:
        c = calibrate(kind, z_cal) if kind in ("pocock", "obrien_fleming") else None
        b = boundaries(kind, c or 0, looks)
        fp, _ = reject(z_null, b)
        pw, first = reject(z_alt, b)
        rows.append({"method": kind, "constant": c, "false_positive_rate": float(fp.mean()), "power": float(pw.mean()),
                     "avg_sample_used": float(((first + 1) / looks).mean()), "first_look_boundary": float(b[0]),
                     "final_look_boundary": float(b[-1])})
    return rows


def fpr_by_looks(p_base: float, n_per_arm: int, looks_list=(1, 2, 5, 10, 14, 20, 30, 50), sims: int = 10_000,
                 seed: int = 7) -> list[dict]:
    out = []
    for k in looks_list:
        z = simulate_z(p_base, p_base, n_per_arm, k, sims, seed + k)
        out.append({"looks": k, "naive_false_positive_rate": float(reject(z, boundaries("naive", 0, k))[0].mean())})
    return out
