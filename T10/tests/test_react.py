import numpy as np
import pandas as pd

from t10 import react


def fake(n=600, effect=0.0, seed=0):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2021-01-01", periods=n)
    t, r = rng.normal(size=n), rng.normal(size=n)
    ret = 0.01 * rng.normal(size=n) + effect * t
    return pd.DataFrame({"ret": ret, "ret_lag": 0.01 * rng.normal(size=n), "fc_tmean_rev": t, "fc_rain_rev": r}, index=idx)


def test_finds_a_planted_effect():
    out = react.one_test(fake(effect=0.005), react.REV, shuffles=99)
    assert out["p"] < 0.001 and out["p_shuffle"] <= 0.02 and out["b_temp"] > 0


def test_finds_nothing_in_noise():
    ps = [react.one_test(fake(seed=s), react.REV)["p"] for s in range(40)]
    assert np.mean(np.array(ps) < 0.05) < 0.2


def test_benjamini_hochberg():
    p = pd.Series({"a": 0.001, "b": 0.02, "c": 0.5})
    assert list(react.benjamini_hochberg(p, 0.1)) == [True, True, False]
