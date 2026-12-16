"""CUPED (variance reduction with a pre-experiment covariate) and the post-treatment covariate trap.

Cookie Cats has no pre-experiment metric, so the CUPED demo is a labelled simulation calibrated to the
data (engagement drawn from the observed game-round distribution). The trap is shown on the real data:
'adjusting' 7-day retention for game rounds played *during* the test changes the treatment estimate,
because rounds are themselves affected by the treatment.
"""
from __future__ import annotations

import numpy as np


def cuped_adjust(y: np.ndarray, x: np.ndarray) -> np.ndarray:
    theta = np.cov(y, x)[0, 1] / np.var(x, ddof=1)
    return y - theta * (x - x.mean())


def simulate(rounds_pool: np.ndarray, n_per_arm: int = 20_000, effect: float = 1.0, rho_target: str = "data",
             sims: int = 500, seed: int = 42) -> dict:
    """Pre-period rounds X resampled from the real distribution (log scale); in-test rounds Y = X-driven + noise + effect."""
    rng = np.random.default_rng(seed)
    logpool = np.log1p(rounds_pool)
    est_raw, est_cuped, se_raw, se_cuped, rhos = [], [], [], [], []
    for _ in range(sims):
        xa, xb = rng.choice(logpool, n_per_arm), rng.choice(logpool, n_per_arm)
        ya = 2.0 * xa + rng.normal(0, 2.0, n_per_arm)
        yb = 2.0 * xb + rng.normal(0, 2.0, n_per_arm) + effect
        y, x = np.r_[ya, yb], np.r_[xa, xb]
        adj = cuped_adjust(y, x)
        aa, bb = adj[:n_per_arm], adj[n_per_arm:]
        est_raw.append(yb.mean() - ya.mean())
        est_cuped.append(bb.mean() - aa.mean())
        se_raw.append(np.sqrt(ya.var(ddof=1) / n_per_arm + yb.var(ddof=1) / n_per_arm))
        se_cuped.append(np.sqrt(aa.var(ddof=1) / n_per_arm + bb.var(ddof=1) / n_per_arm))
        rhos.append(np.corrcoef(y, x)[0, 1])
    est_raw, est_cuped = np.array(est_raw), np.array(est_cuped)
    return {"true_effect": effect, "sims": sims, "n_per_arm": n_per_arm, "corr_pre_post": float(np.mean(rhos)),
            "mean_est_raw": float(est_raw.mean()), "mean_est_cuped": float(est_cuped.mean()),
            "sd_est_raw": float(est_raw.std()), "sd_est_cuped": float(est_cuped.std()),
            "variance_reduction": float(1 - est_cuped.var() / est_raw.var()),
            "theory_variance_reduction": float(np.mean(rhos) ** 2),
            "ci_width_raw": float(3.92 * np.mean(se_raw)), "ci_width_cuped": float(3.92 * np.mean(se_cuped))}


def post_treatment_trap(df) -> dict:
    """Effect of gate_40 on 7-day retention, raw vs 'adjusted' for in-test game rounds (invalid)."""
    y = df.retention_7.astype(float).to_numpy()
    x = np.log1p(df.sum_gamerounds.to_numpy())
    t = (df.version == "gate_40").to_numpy()
    adj = cuped_adjust(y, x)
    return {"raw_diff": float(y[t].mean() - y[~t].mean()), "adjusted_diff": float(adj[t].mean() - adj[~t].mean()),
            "rounds_mean_control": float(df.sum_gamerounds[~t].mean()),
            "rounds_mean_treatment": float(df.sum_gamerounds[t].mean())}
