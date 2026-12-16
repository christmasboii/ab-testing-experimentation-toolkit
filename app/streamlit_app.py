"""A/B testing toolkit: Cookie Cats results + reusable calculators. Run: streamlit run app/streamlit_app.py"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src import sequential  # noqa: E402
from src.stats import (  # noqa: E402
    bayes_beta_binomial,
    mde_two_prop,
    sample_size_two_prop,
    srm_test,
    two_prop_ztest,
)

st.set_page_config(page_title="A/B testing toolkit", layout="wide")
R = json.loads((ROOT / "reports" / "results.json").read_text())
V = pd.read_csv(ROOT / "exports" / "variant_summary.csv")

st.title("A/B testing toolkit: Cookie Cats gate experiment")
st.caption(f"{R['n_users']:,} players randomised to the first progress gate at level 30 (control) or level 40")

t1, t2, t3, t4, t5 = st.tabs(["Cookie Cats result", "Sample size & power", "Peeking simulator", "CUPED & pitfalls",
                              "Calculator (your test)"])

with t1:
    s = R["srm"]
    if s["p_value"] < 0.01:
        st.warning(f"Sample ratio check: {s['n_a']:,} vs {s['n_b']:,} users ({s['share_a']:.2%} in control), "
                   f"chi-square p = {s['p_value']:.4f}. Below 0.01, though above the 0.001 alert level many teams use. "
                   "Worth asking how players were assigned before trusting small effects.")
    for m, label in [("retention_1", "1-day retention"), ("retention_7", "7-day retention")]:
        f, b, by = R[m]["frequentist"], R[m]["bootstrap"], R[m]["bayesian"]
        st.subheader(label)
        c = st.columns(5)
        c[0].metric("gate_30", f"{f['p_a']:.2%}")
        c[1].metric("gate_40", f"{f['p_b']:.2%}", f"{f['diff'] * 100:+.2f} pp")
        c[2].metric("p-value (z-test)", f"{f['p_value']:.4f}")
        c[3].metric("Bootstrap 95% CI (pp)", f"{b['ci_low'] * 100:+.2f} to {b['ci_high'] * 100:+.2f}")
        c[4].metric("P(gate_40 better)", f"{by['prob_b_better']:.1%}")
        img = ROOT / "reports" / f"bootstrap_{m}.png"
        if img.exists():
            st.image(str(img), width=560)
    st.info("Decision: keep the gate at level 30. Moving it to 40 lowers 7-day retention by 0.82 pp (4.3% relative); "
            "all three methods agree. See DECISION_MEMO.md.")
    st.dataframe(V, hide_index=True)

with t2:
    c1, c2, c3, c4 = st.columns(4)
    base = c1.number_input("Baseline rate", 0.01, 0.99, 0.19, 0.01)
    mde = c2.number_input("Minimum detectable effect (pp, absolute)", 0.05, 20.0, 1.0, 0.05) / 100
    alpha = c3.selectbox("alpha", [0.01, 0.05, 0.10], index=1)
    power = c4.selectbox("power", [0.8, 0.9], index=0)
    n = sample_size_two_prop(base, mde, alpha, power)
    st.metric("Users needed per arm", f"{n:,}")
    grid = np.linspace(max(mde / 4, 0.0005), mde * 3, 40)
    st.plotly_chart(px.line(x=grid * 100, y=[sample_size_two_prop(base, g, alpha, power) for g in grid], log_y=True,
                            labels={"x": "MDE (pp)", "y": "users per arm (log)"}, title="Sample size vs effect size"),
                    width="stretch")
    have = st.number_input("Or: users per arm you can get", 1000, 10_000_000, 45_000, 1000)
    st.write(f"With {have:,} users per arm you can detect about **{mde_two_prop(base, have, alpha, power) * 100:.2f} pp**.")

with t3:
    st.write("Simulated A/A tests (no real difference). Checking the p-value at every look and stopping at the first "
             "p < 0.05 inflates false positives. Group-sequential boundaries fix it.")
    c1, c2, c3 = st.columns(3)
    looks = c1.slider("Number of looks", 1, 50, 14)
    n_arm = c2.number_input("Users per arm (total)", 2000, 200_000, 45_000, 1000)
    sims = c3.select_slider("Simulations", [1000, 2000, 5000], 2000)
    z = sequential.simulate_z(0.19, 0.19, int(n_arm), looks, sims, seed=1)
    rate = sequential.reject(z, sequential.boundaries("naive", 0, looks))[0].mean()
    st.metric("False positive rate with naive peeking", f"{rate:.1%}", f"{(rate - 0.05) * 100:+.1f} pp vs 5%",
              delta_color="inverse")
    st.dataframe(pd.DataFrame(R["sequential"]).round(4), hide_index=True, width="stretch")
    pk = pd.DataFrame(R["peeking_fpr_by_looks"])
    st.plotly_chart(px.line(pk, x="looks", y="naive_false_positive_rate", markers=True,
                            title="False positive rate vs number of peeks (10,000 simulated A/A tests per point)")
                    .add_hline(y=0.05, line_dash="dot"), width="stretch")

with t4:
    cs = R["cuped_simulation"]
    st.subheader("CUPED variance reduction (simulation calibrated to Cookie Cats engagement)")
    c = st.columns(4)
    c[0].metric("Pre/post correlation", f"{cs['corr_pre_post']:.2f}")
    c[1].metric("Variance reduction", f"{cs['variance_reduction']:.0%}", f"theory ρ² = {cs['theory_variance_reduction']:.0%}",
                delta_color="off")
    c[2].metric("95% CI width", f"{cs['ci_width_cuped']:.3f}", f"raw {cs['ci_width_raw']:.3f}", delta_color="off")
    c[3].metric("Mean estimate (true 0.05)", f"{cs['mean_est_cuped']:.3f}", f"raw {cs['mean_est_raw']:.3f}", delta_color="off")
    st.subheader("Pitfall: adjusting for a post-treatment variable (real data)")
    tr = R["post_treatment_trap"]
    st.write(f"Raw 7-day retention effect: **{tr['raw_diff'] * 100:+.2f} pp**. 'Adjusted' for game rounds played during "
             f"the test: **{tr['adjusted_diff'] * 100:+.2f} pp**. Game rounds are themselves affected by the gate, so "
             "the adjustment removes part of the real effect. CUPED covariates must be measured before assignment.")

with t5:
    c1, c2, c3, c4 = st.columns(4)
    na = c1.number_input("Control users", 1, 10**8, 44700)
    xa = c2.number_input("Control conversions", 0, 10**8, 8502)
    nb = c3.number_input("Treatment users", 1, 10**8, 45489)
    xb = c4.number_input("Treatment conversions", 0, 10**8, 8279)
    if xa <= na and xb <= nb:
        f, by, s = two_prop_ztest(xa, na, xb, nb), bayes_beta_binomial(xa, na, xb, nb, draws=100_000), srm_test(na, nb)
        c = st.columns(5)
        c[0].metric("Lift (pp)", f"{f['diff'] * 100:+.2f}", f"{f['rel_lift']:+.1%} relative", delta_color="off")
        c[1].metric("p-value", f"{f['p_value']:.4f}")
        c[2].metric("95% CI (pp)", f"{f['ci_low'] * 100:+.2f} to {f['ci_high'] * 100:+.2f}")
        c[3].metric("P(treatment better)", f"{by['prob_b_better']:.1%}")
        c[4].metric("SRM p-value", f"{s['p_value']:.4f}")
        fig = go.Figure()
        fig.add_trace(go.Bar(x=["control", "treatment"], y=[xa / na, xb / nb]))
        fig.update_layout(yaxis_tickformat=".1%", height=300)
        st.plotly_chart(fig, width="stretch")
