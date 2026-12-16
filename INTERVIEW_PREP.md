# Interview prep: A/B testing toolkit

**1. What was the result and how confident are you?**
Moving the gate to level 40 reduced 7-day retention from 19.02% to 18.20% (−0.82 pp). The z-test gives p = 0.0016,
the bootstrap 95% CI is −1.34 to −0.31 pp, and the Bayesian posterior gives 99.9% probability that level 30 is better.
Three methods agree, so I recommended keeping level 30.

**2. What is a sample-ratio mismatch and what did you find?**
A check that the groups have the planned sizes. Here 44,700 vs 45,489 on a planned 50/50 split, chi-square p = 0.009.
SRM usually means a bug in assignment or logging, which can bias results. It is below 0.01 but above the 0.001 alert
level many platforms use, so I flagged it as a caveat and a follow-up, not a reason to discard the test.

**3. Why use three methods? Aren't they redundant?**
They answer different questions. The z-test gives a p-value; the bootstrap gives a CI without assuming normality;
the Bayesian model gives what managers actually ask: "how likely is B better, and what do we lose if we're wrong?"
Agreement between them makes the recommendation robust.

**4. How do you choose a sample size?**
From the baseline rate, the smallest effect worth detecting, α and power. For 19% retention, detecting 1 pp needs
about 24,700 users per arm at α = 0.05 and 80% power; 0.5 pp needs about 97,700. The effect size should come from
the business: the smallest change worth shipping.

**5. What's wrong with checking the results every day?**
Each look is another chance for noise to cross p < 0.05. In my simulation of A/A tests with 14 daily looks, stopping
at the first significant result gave 22% false positives instead of 5%; with 50 looks, 32%.

**6. How do you allow early looks safely?**
Group-sequential boundaries. Pocock uses one stricter threshold at every look (z = 2.61 for 14 looks); O'Brien-Fleming
is very strict early and close to 1.96 at the end (2.11). Both keep 5% error. O'Brien-Fleming loses little power
(86.9% vs 88.3% fixed) and still stops early on average. Always-valid methods like mSPRT are another option.

**7. What is CUPED?**
Controlled-experiment using pre-experiment data: subtract θ × (pre-period metric − its mean) from the outcome, with
θ = cov(Y, X) / var(X). It removes variance explained by the pre-period metric, so CIs shrink by about ρ². In my
simulation with ρ = 0.83, variance fell 73% and the CI width almost halved, with no bias.

**8. Why didn't you use game rounds as the CUPED covariate?**
Rounds were measured during the test and are affected by the gate. Adjusting for them on the real data changed the
effect from −0.82 to −0.57 pp, removing 31% of a real effect. Covariates must be measured before assignment.

**9. Why not report "observed power"?**
Power computed at the observed effect is a one-to-one function of the p-value and adds nothing. I report the
minimum detectable effect for the sample instead (0.74 pp for 7-day retention), which says what the test could find.

**10. What would you do next?**
Find the cause of the SRM, add revenue per player as a guardrail metric, log a pre-period engagement metric for CUPED,
and pre-register the sample size and stopping rule for the next test.
