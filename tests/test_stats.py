import numpy as np

from src import sequential
from src.stats import bayes_beta_binomial, mde_two_prop, power_two_prop, sample_size_two_prop, srm_test, two_prop_ztest


def test_ztest_matches_known_values():
    r = two_prop_ztest(8502, 44700, 8279, 45489)
    assert abs(r["diff"] + 0.0082) < 1e-4
    assert 0.001 < r["p_value"] < 0.002


def test_sample_size_and_power_are_consistent():
    n = sample_size_two_prop(0.19, 0.01)
    assert 20_000 < n < 30_000
    assert abs(power_two_prop(0.19, 0.01, n) - 0.8) < 0.01
    assert abs(mde_two_prop(0.19, n) - 0.01) < 0.0005


def test_srm_balanced_split_is_not_flagged():
    assert srm_test(50_000, 50_100)["p_value"] > 0.5


def test_bayes_symmetry():
    r = bayes_beta_binomial(100, 1000, 100, 1000, draws=50_000)
    assert abs(r["prob_b_better"] - 0.5) < 0.02


def test_fixed_horizon_keeps_alpha_and_peeking_inflates_it():
    z = sequential.simulate_z(0.2, 0.2, 20_000, 10, 4000, seed=3)
    fixed = sequential.reject(z, sequential.boundaries("fixed", 0, 10))[0].mean()
    naive = sequential.reject(z, sequential.boundaries("naive", 0, 10))[0].mean()
    assert 0.03 < fixed < 0.07
    assert naive > 0.12
    assert np.isfinite(z).all()
