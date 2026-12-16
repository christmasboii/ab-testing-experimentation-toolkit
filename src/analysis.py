"""Full Cookie Cats analysis: python -m src.analysis

Writes reports/results.json, reports/*.csv, charts, and small aggregated exports/ for the app
(the raw user-level file is not redistributed).
"""
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from scipy import stats as st  # noqa: E402

from src import cuped, sequential  # noqa: E402
from src.config import ALPHA, CONTROL, DATA, EXPORTS, N_BOOT, REPORTS, SEED, TREATMENT  # noqa: E402
from src.stats import (  # noqa: E402
    bayes_beta_binomial,
    bootstrap_diff_binary,
    bootstrap_diff_mean,
    mde_two_prop,
    power_two_prop,
    sample_size_two_prop,
    srm_test,
    two_prop_ztest,
)


def main():
    REPORTS.mkdir(exist_ok=True)
    EXPORTS.mkdir(exist_ok=True)
    df = pd.read_csv(DATA)
    out = {"n_users": len(df), "duplicate_userids": int(df.userid.duplicated().sum())}
    a, b = df[df.version == CONTROL], df[df.version == TREATMENT]
    out["srm"] = srm_test(len(a), len(b))

    # data quality: game rounds
    out["rounds"] = {"max": int(df.sum_gamerounds.max()), "p99": float(df.sum_gamerounds.quantile(0.99)),
                     "zero_rounds_share": float((df.sum_gamerounds == 0).mean())}
    outlier = df.sum_gamerounds.idxmax()
    clean = df.drop(index=outlier)
    a_c, b_c = clean[clean.version == CONTROL], clean[clean.version == TREATMENT]
    out["rounds"]["outlier_user_version"] = df.loc[outlier, "version"]
    mw = st.mannwhitneyu(b_c.sum_gamerounds, a_c.sum_gamerounds)
    out["rounds"]["mean_control_raw"] = float(a.sum_gamerounds.mean())
    out["rounds"]["mean_control_clean"] = float(a_c.sum_gamerounds.mean())
    out["rounds"]["mean_treatment"] = float(b_c.sum_gamerounds.mean())
    out["rounds"]["median_control"] = float(a_c.sum_gamerounds.median())
    out["rounds"]["median_treatment"] = float(b_c.sum_gamerounds.median())
    out["rounds"]["mann_whitney_p"] = float(mw.pvalue)
    out["rounds"]["bootstrap_mean_diff"] = bootstrap_diff_mean(a_c.sum_gamerounds.to_numpy(), b_c.sum_gamerounds.to_numpy())

    # retention: frequentist, bootstrap, Bayesian
    for m in ["retention_1", "retention_7"]:
        xa, na, xb, nb = int(a[m].sum()), len(a), int(b[m].sum()), len(b)
        z = two_prop_ztest(xa, na, xb, nb)
        bs = bootstrap_diff_binary(xa, na, xb, nb, N_BOOT, SEED)
        by = bayes_beta_binomial(xa, na, xb, nb)
        draws = bs.pop("draws")
        out[m] = {"frequentist": z, "bootstrap": bs, "bayesian": by,
                  "power_at_observed_effect": power_two_prop(xa / na, z["diff"], min(na, nb), ALPHA),
                  "mde_80pct_power_abs": mde_two_prop(xa / na, min(na, nb), ALPHA, 0.8)}
        plt.figure(figsize=(6, 3.2))
        plt.hist(draws * 100, bins=60, color="#4C72B0")
        plt.axvline(0, color="k", lw=1)
        plt.axvline(bs["ci_low"] * 100, color="r", ls="--")
        plt.axvline(bs["ci_high"] * 100, color="r", ls="--")
        plt.title(f"Bootstrap: {m} difference, gate_40 - gate_30 (pp)")
        plt.xlabel("percentage points")
        plt.tight_layout()
        plt.savefig(REPORTS / f"bootstrap_{m}.png", dpi=150)
        plt.close()

    # planning: what sample would a 1pp / 0.5pp drop in 7-day retention need?
    p7 = out["retention_7"]["frequentist"]["p_a"]
    out["planning_retention_7"] = [{"mde_pp": m, "users_per_arm": sample_size_two_prop(p7, m / 100)}
                                   for m in (2, 1, 0.82, 0.5, 0.25)]

    # peeking simulation at this test's scale and observed 7-day effect
    n_arm = min(len(a), len(b))
    out["sequential"] = sequential.run(p7, out["retention_7"]["frequentist"]["diff"], n_arm, looks=14, sims=20_000, seed=SEED)
    out["peeking_fpr_by_looks"] = sequential.fpr_by_looks(p7, n_arm)
    pd.DataFrame(out["sequential"]).to_csv(REPORTS / "sequential_methods.csv", index=False)
    pd.DataFrame(out["peeking_fpr_by_looks"]).to_csv(REPORTS / "peeking_fpr_by_looks.csv", index=False)

    # CUPED (simulation) and the post-treatment trap (real data)
    out["cuped_simulation"] = cuped.simulate(df.sum_gamerounds.to_numpy(), n_per_arm=20_000, effect=0.05, sims=300, seed=SEED)
    out["post_treatment_trap"] = cuped.post_treatment_trap(clean)

    # small aggregated exports for the app
    agg = df.groupby("version").agg(users=("userid", "size"), ret1=("retention_1", "sum"), ret7=("retention_7", "sum"),
                                    rounds_mean=("sum_gamerounds", "mean")).reset_index()
    agg.to_csv(EXPORTS / "variant_summary.csv", index=False)
    bins = [0, 1, 5, 10, 20, 30, 40, 50, 75, 100, 200, 500, 1_000_000]
    h = clean.assign(bucket=pd.cut(clean.sum_gamerounds, bins, right=False)).groupby(["version", "bucket"], observed=False).agg(
        users=("userid", "size"), ret7=("retention_7", "mean")).reset_index()
    h["bucket"] = h.bucket.astype(str)
    h.to_csv(EXPORTS / "rounds_buckets.csv", index=False)

    (REPORTS / "results.json").write_text(json.dumps(out, indent=2, default=float))
    print(json.dumps({k: out[k] for k in ["srm", "retention_1", "retention_7"]}, indent=1, default=float)[:3000])
    print(pd.DataFrame(out["sequential"]).to_string())
    print(pd.DataFrame(out["peeking_fpr_by_looks"]).to_string())
    print(json.dumps(out["cuped_simulation"], indent=1), json.dumps(out["post_treatment_trap"], indent=1), out["rounds"])
    print(out["planning_retention_7"])


if __name__ == "__main__":
    main()
