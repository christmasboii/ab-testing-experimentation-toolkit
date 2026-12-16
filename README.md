# A/B Testing & Experimentation Toolkit: Cookie Cats

> **Decision (measured on 90,189 randomised players):** moving the first progress gate from level 30 to level 40
> **lowers 7-day retention by 0.82 pp (19.02% → 18.20%, −4.3% relative)**: z-test p = 0.0016, bootstrap 95% CI
> −1.34 to −0.31 pp, and a 99.9% posterior probability that level 30 is better. **Recommendation: keep the gate at 30.**
> The toolkit also shows *why* teams get experiments wrong: checking results daily and stopping at the first p < 0.05
> gives a **22% false-positive rate instead of 5%**, and "adjusting" for an in-test metric removes **31% of the real effect**.

This project analyses a real mobile-game A/B test end to end, with the checks a product analytics team should run,
and packages them as a reusable Streamlit toolkit (sample-size planner, peeking simulator, Bayesian calculator).

**Stack:** pandas · NumPy · SciPy · matplotlib · Streamlit + Plotly · pytest

| Result | Peeking simulator | Power planner | CUPED & pitfalls |
|---|---|---|---|
| ![](docs/screenshots/01_cookie_cats_result.png) | ![](docs/screenshots/03_peeking_simulator.png) | ![](docs/screenshots/02_sample_size___power.png) | ![](docs/screenshots/04_cuped___pitfalls.png) |

## Architecture
```mermaid
flowchart LR
    A[cookie_cats.csv<br/>90,189 players] --> B[Data checks<br/>duplicates, SRM, outliers]
    B --> C[Retention 1d / 7d]
    C --> D[Two-proportion z-test]
    C --> E[Bootstrap CI<br/>10,000 resamples]
    C --> F[Bayesian Beta-Binomial<br/>P better, expected loss]
    B --> G[Game rounds<br/>Mann-Whitney + bootstrap]
    C --> H[Power & MDE]
    H --> I[Peeking simulation<br/>naive vs Pocock vs O'Brien-Fleming]
    G --> J[CUPED simulation<br/>+ post-treatment trap]
    D & E & F --> K[Decision memo]
    K --> L[Streamlit toolkit]
    I --> L
    J --> L
```

## Results (all numbers measured, from `reports/results.json`)

### 1. Data checks
| Check | Result |
|---|---|
| Duplicate user IDs | 0 |
| Sample ratio (planned 50/50) | 44,700 vs 45,489 (49.56% control), χ² p = **0.0086** |
| Extreme outlier | one control player with 49,854 rounds (p99 = 493); removed for the rounds analysis only |
| Players with 0 rounds | 4.4% |

The split is unbalanced beyond chance at the 1% level, though not at the stricter 0.1% level many experimentation
platforms use for SRM alerts. The data does not say how players were assigned, so I flag it in the decision memo
instead of ignoring it. The effect is large relative to the imbalance and consistent across methods.

### 2. Retention (gate_40 vs gate_30)
| Metric | gate_30 | gate_40 | Difference | z-test p | Bootstrap 95% CI | P(gate_40 better) |
|---|---|---|---|---|---|---|
| 1-day retention | 44.82% | 44.23% | −0.59 pp | 0.074 | −1.25 to +0.06 pp | 3.8% |
| **7-day retention** | **19.02%** | **18.20%** | **−0.82 pp** | **0.0016** | **−1.34 to −0.31 pp** | **0.1%** |

Frequentist, bootstrap and Bayesian results agree. Expected loss of shipping gate_40 is 0.82 pp of 7-day retention;
of keeping gate_30 it is ~0.00006 pp. The minimum detectable 7-day effect at this sample size (80% power) is 0.74 pp,
so the test was large enough for the effect it found; the 1-day effect (−0.59 pp) is below its 0.93 pp MDE.

Game rounds in the first 14 days: medians 17 vs 16, means 51.3 vs 51.3 after removing the outlier
(bootstrap CI of the mean difference −1.26 to +1.35), Mann-Whitney p = 0.051. No clear difference in total
play, even though 7-day retention differs.

### 3. Sample-size planning (7-day retention, baseline 19.0%, α = 0.05, 80% power)
| Effect to detect | 2 pp | 1 pp | 0.82 pp | 0.5 pp | 0.25 pp |
|---|---|---|---|---|---|
| Users per arm | 6,283 | 24,660 | 36,547 | 97,682 | 388,796 |

### 4. Peeking: what happens if you check the test every day (20,000 simulated tests, 14 looks, 45K users per arm)
| Method | False positive rate (A/A) | Power at −0.82 pp | Average sample used |
|---|---|---|---|
| Fixed horizon (look once at the end) | 5.2% | 88.3% | 100% |
| **Naive peeking (stop at first p < 0.05)** | **22.1%** | 93.1% | 41% |
| Pocock boundary (z = 2.61 at every look) | 5.0% | 77.7% | 62% |
| O'Brien-Fleming boundary (strict early, z = 2.11 at the end) | 5.1% | 86.9% | 71% |

Naive peeking's false-positive rate grows with the number of looks: 8.6% at 2 looks, 19.0% at 10, 32.4% at 50.
O'Brien-Fleming keeps the error rate at 5%, loses only 1.4 pp of power vs a fixed test and stops early on average.
Boundary constants are calibrated on one set of simulations and evaluated on a fresh set.

### 5. Variance reduction and a common mistake
| | Result |
|---|---|
| **CUPED** (simulation; pre-period engagement drawn from the real game-round distribution, ρ = 0.83) | variance of the estimate **−73%** (theory ρ² = 69%), 95% CI width 0.142 → 0.078, both unbiased (true effect 0.050; raw 0.050, CUPED 0.050) |
| **Post-treatment adjustment** (real data) | 7-day effect −0.82 pp raw, −0.57 pp after "adjusting" for game rounds played during the test: **31% of the effect disappears**, because rounds are affected by the gate |

Cookie Cats has no pre-experiment metric, so the CUPED part is a clearly labelled simulation. The point it makes on
real data is the opposite one: a covariate measured after assignment is not a valid CUPED covariate.

## Problems found and fixed
- **Sample-ratio mismatch** (p = 0.0086) noticed before reading any result; reported with its uncertainty.
- **One player with 49,854 rounds** pulled the control mean from 51.3 to 52.5; removed for rounds only and disclosed.
- **"Observed power" trap avoided**: I report the minimum detectable effect for the sample, not post-hoc power for
  the observed effect, which is just a restatement of the p-value.
- **Segmenting by game rounds is invalid** for the same reason as the post-treatment adjustment; I did not report
  "effect by engagement level" even though it would make an attractive chart.

## Run it
```bash
pip install -r requirements.txt
kaggle datasets download -d yufengsui/mobile-games-ab-testing -p data --unzip
python -m src.analysis           # ~10 s; writes reports/ and exports/
streamlit run app/streamlit_app.py
pytest -q
```
The app reads only `reports/` and `exports/` (aggregated counts), so it runs on Streamlit Community Cloud without the
raw data. **Data:** "Mobile Games: A/B Testing" (Kaggle, from a DataCamp project; licence not stated), so the
user-level file is not included in this repo.

## CV bullets
- Analysed a 90K-player mobile-game A/B test with frequentist, bootstrap and Bayesian methods; found moving the first gate to level 40 cut 7-day retention by 0.82 pp (p = 0.002, 99.9% posterior) and recommended keeping level 30.
- Ran data-quality checks before analysis (sample-ratio mismatch p = 0.009, a 49,854-round outlier) and showed that adjusting for an in-test metric would have hidden 31% of the true effect.
- Built a Streamlit experimentation toolkit (power planner, Bayesian calculator, peeking simulator) showing that daily peeking raises false positives from 5% to 22%, fixed with O'Brien-Fleming boundaries at 87% power.

See also [DECISION_MEMO.md](DECISION_MEMO.md), [CASE_STUDY.md](CASE_STUDY.md) and [INTERVIEW_PREP.md](INTERVIEW_PREP.md).
