"""Small, dependency-light statistics used by the analysis and the app (numpy/scipy only)."""
from __future__ import annotations

import numpy as np
from scipy import stats


def srm_test(n_a: int, n_b: int, expected_share_a: float = 0.5) -> dict:
    """Sample-ratio mismatch: chi-square goodness of fit against the planned split."""
    n = n_a + n_b
    exp = np.array([n * expected_share_a, n * (1 - expected_share_a)])
    chi2, p = stats.chisquare([n_a, n_b], exp)
    return {"n_a": n_a, "n_b": n_b, "share_a": n_a / n, "chi2": float(chi2), "p_value": float(p)}


def two_prop_ztest(x_a: int, n_a: int, x_b: int, n_b: int) -> dict:
    """Pooled two-proportion z-test (two-sided) and an unpooled Wald CI for p_b - p_a."""
    p_a, p_b = x_a / n_a, x_b / n_b
    p = (x_a + x_b) / (n_a + n_b)
    se0 = np.sqrt(p * (1 - p) * (1 / n_a + 1 / n_b))
    z = (p_b - p_a) / se0
    se = np.sqrt(p_a * (1 - p_a) / n_a + p_b * (1 - p_b) / n_b)
    q = stats.norm.ppf(0.975)
    return {"p_a": p_a, "p_b": p_b, "diff": p_b - p_a, "rel_lift": (p_b - p_a) / p_a, "z": float(z),
            "p_value": float(2 * stats.norm.sf(abs(z))), "ci_low": p_b - p_a - q * se, "ci_high": p_b - p_a + q * se}


def bootstrap_diff_binary(x_a: int, n_a: int, x_b: int, n_b: int, n_boot: int = 10_000, seed: int = 42) -> dict:
    """Bootstrap of p_b - p_a. Resampling users of a binary metric = drawing Binomial(n, p_hat) counts."""
    rng = np.random.default_rng(seed)
    a = rng.binomial(n_a, x_a / n_a, n_boot) / n_a
    b = rng.binomial(n_b, x_b / n_b, n_boot) / n_b
    d = b - a
    return {"diff_mean": float(d.mean()), "ci_low": float(np.percentile(d, 2.5)), "ci_high": float(np.percentile(d, 97.5)),
            "p_b_lower": float((d < 0).mean()), "draws": d}


def bootstrap_diff_mean(a: np.ndarray, b: np.ndarray, stat=np.mean, n_boot: int = 2_000, seed: int = 42) -> dict:
    rng = np.random.default_rng(seed)
    d = np.array([stat(rng.choice(b, len(b))) - stat(rng.choice(a, len(a))) for _ in range(n_boot)])
    return {"diff": float(stat(b) - stat(a)), "ci_low": float(np.percentile(d, 2.5)), "ci_high": float(np.percentile(d, 97.5))}


def bayes_beta_binomial(x_a: int, n_a: int, x_b: int, n_b: int, prior=(1, 1), draws: int = 200_000, seed: int = 42) -> dict:
    """Beta-Binomial posterior: P(B > A), expected loss of shipping each arm, credible interval of the lift."""
    rng = np.random.default_rng(seed)
    pa = rng.beta(prior[0] + x_a, prior[1] + n_a - x_a, draws)
    pb = rng.beta(prior[0] + x_b, prior[1] + n_b - x_b, draws)
    d = pb - pa
    return {"prob_b_better": float((d > 0).mean()), "expected_loss_ship_b": float(np.maximum(pa - pb, 0).mean()),
            "expected_loss_ship_a": float(np.maximum(pb - pa, 0).mean()),
            "cred_low": float(np.percentile(d, 2.5)), "cred_high": float(np.percentile(d, 97.5))}


def sample_size_two_prop(p_base: float, mde_abs: float, alpha: float = 0.05, power: float = 0.8) -> int:
    """Users per arm to detect an absolute difference mde_abs (two-sided, equal arms)."""
    p2 = p_base + mde_abs
    za, zb = stats.norm.ppf(1 - alpha / 2), stats.norm.ppf(power)
    pbar = (p_base + p2) / 2
    num = (za * np.sqrt(2 * pbar * (1 - pbar)) + zb * np.sqrt(p_base * (1 - p_base) + p2 * (1 - p2))) ** 2
    return int(np.ceil(num / mde_abs ** 2))


def power_two_prop(p_base: float, mde_abs: float, n_per_arm: int, alpha: float = 0.05) -> float:
    p2 = p_base + mde_abs
    se = np.sqrt(p_base * (1 - p_base) / n_per_arm + p2 * (1 - p2) / n_per_arm)
    za = stats.norm.ppf(1 - alpha / 2)
    return float(stats.norm.sf(za - abs(mde_abs) / se) + stats.norm.cdf(-za - abs(mde_abs) / se))


def mde_two_prop(p_base: float, n_per_arm: int, alpha: float = 0.05, power: float = 0.8) -> float:
    """Smallest absolute difference detectable with the given users per arm (bisection on power)."""
    lo, hi = 1e-6, 0.5
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if power_two_prop(p_base, mid, n_per_arm, alpha) < power else (lo, mid)
    return hi
