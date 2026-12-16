# Decision memo: Cookie Cats first gate, level 30 vs level 40

**To:** Game product lead · **Decision needed:** where to place the first progress gate

## Recommendation
**Keep the gate at level 30.** Moving it to level 40 lowers 7-day retention by 0.82 percentage points
(19.02% → 18.20%, a 4.3% relative drop).

## Evidence
| | gate_30 | gate_40 | Difference | Confidence |
|---|---|---|---|---|
| Players | 44,700 | 45,489 | | |
| 7-day retention | 19.02% | 18.20% | −0.82 pp | p = 0.0016; 95% CI −1.34 to −0.31 pp; 99.9% probability gate_30 is better |
| 1-day retention | 44.82% | 44.23% | −0.59 pp | not significant (p = 0.074) |
| Game rounds, first 14 days (median) | 17 | 16 | ≈ 0 | not significant |

- Three independent methods (z-test, bootstrap, Bayesian) give the same answer.
- The test had enough players to detect an effect of 0.74 pp or more on 7-day retention.

## What it means
For every 100,000 new players, gate_40 would keep about **820 fewer players** active at day 7. Retained players
drive in-app purchases and ad revenue, so this loss compounds.

## Caveats
1. **Group sizes are slightly unbalanced** (49.56% vs 50.44%, p = 0.009). Before relying on this test for a smaller
   effect, check how players were assigned (for example app version, platform or a logging gap).
2. Only retention and total rounds were measured. Revenue per player was not, so the revenue impact above is directional.
3. One player with 49,854 rounds was excluded from the rounds analysis only.

## Next steps
- Investigate the assignment imbalance with the data engineering team.
- For future tests: fix the sample size in advance (about 24,700 players per arm to detect 1 pp at 80% power), and
  either look only at the end or use an O'Brien-Fleming stopping rule. Daily peeking at p < 0.05 would give a 22%
  false-alarm rate.
- Add a pre-experiment engagement metric to the logging so future tests can use CUPED to need fewer players.
