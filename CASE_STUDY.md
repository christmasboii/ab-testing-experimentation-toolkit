# Case study: one gate, two levels, and the mistakes that hide in A/B tests

**Situation.** Cookie Cats, a mobile puzzle game, makes players wait (or pay) at a "gate". The team tested moving the
first gate from level 30 to level 40 on 90,189 new players. The question: does a later gate keep more players?

**Approach.**
1. Checked the data before looking at results: duplicates, the planned 50/50 split (sample-ratio mismatch test) and outliers.
2. Measured 1-day and 7-day retention with three methods: a two-proportion z-test, a bootstrap (10,000 resamples) and a
   Bayesian Beta-Binomial model that gives the probability each version is better and the expected loss of choosing it.
3. Built the tools a team needs for the next test: a sample-size planner, a simulation of what happens when people
   check results every day, and a CUPED variance-reduction demo.

**Findings.**
| | Result |
|---|---|
| Decision metric | 7-day retention −0.82 pp with gate_40 (p = 0.0016, 99.9% posterior that gate_30 is better) |
| Data quality | Split 49.56% / 50.44% (SRM p = 0.009); one player with 49,854 rounds |
| Peeking | Checking daily for 14 days and stopping at p < 0.05: 22% false positives instead of 5% |
| Fix | O'Brien-Fleming boundaries: 5.1% false positives, 87% power, stops at 71% of the sample on average |
| Pitfall | Adjusting for in-test game rounds shrinks the effect by 31%, because rounds are affected by the gate |

**Recommendation.** Keep the gate at level 30. For future tests: plan the sample size, use a sequential boundary if
results will be checked early, log a pre-experiment metric for CUPED, and investigate the assignment imbalance.

**What I learned.** The hard part of A/B testing is rarely the p-value. It is the checks before it (is the split
right?) and the discipline around it (when to look, what to adjust for).
