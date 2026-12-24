import numpy as np
import pandas as pd
import pytest

from anomalie_sotto_esame import statistica as st


def test_media_t_classica_e_newey_west():
    rng = np.random.default_rng(0)
    x = rng.normal(1.0, 2.0, 5000)
    m = st.media_t(x)
    assert m.media == pytest.approx(x.mean())
    assert m.t == pytest.approx(x.mean() / (x.std(ddof=1) / np.sqrt(len(x))))
    assert abs(m.t_nw / m.t - 1) < 0.1  # senza autocorrelazione le due t coincidono quasi


def test_newey_west_piu_prudente_con_autocorrelazione():
    rng = np.random.default_rng(1)
    e = rng.normal(size=3000)
    x = 0.1 + np.convolve(e, np.ones(6) / 6, mode="same")
    m = st.media_t(x)
    assert abs(m.t_nw) < abs(m.t)


def test_benjamini_hochberg_esempio_noto():
    p = np.array([0.001, 0.008, 0.039, 0.041, 0.042, 0.06, 0.074, 0.205, 0.212, 0.216])
    # Esempio classico: al 5% BH rifiuta le prime due
    assert st.benjamini_hochberg(p, 0.05).tolist() == [True, True] + [False] * 8
    assert st.benjamini_hochberg(p, 0.05, dipendenza=True).sum() <= 2


def test_holm_piu_severo_di_bh():
    rng = np.random.default_rng(2)
    p = np.concatenate([rng.uniform(0, 0.01, 30), rng.uniform(0, 1, 170)])
    assert st.holm(p).sum() <= st.benjamini_hochberg(p).sum()


def test_sharpe_massimo_atteso_cresce_con_le_prove():
    assert st.sharpe_massimo_atteso(1, 0.01) == 0
    a, b = st.sharpe_massimo_atteso(100, 0.01), st.sharpe_massimo_atteso(10000, 0.01)
    assert 0 < a < b
    # Con varianza unitaria e 1000 prove, il massimo atteso è circa 3,26 (Bailey e López de Prado)
    assert st.sharpe_massimo_atteso(1000, 1.0) == pytest.approx(3.26, abs=0.02)


def test_dsr_rumore_puro_non_supera():
    rng = np.random.default_rng(3)
    serie = {i: pd.Series(rng.normal(0, 1, 300)) for i in range(200)}
    ds = st.sharpe_deflazionato(serie)
    assert (ds["dsr"] >= 0.95).mean() < 0.05


def test_ols_cluster_e_alfa():
    rng = np.random.default_rng(4)
    m = pd.Series(rng.normal(0.5, 4, 600))
    r = 0.3 + 0.8 * m + pd.Series(rng.normal(0, 1, 600))
    a, t, b = st.alfa_capm(r, m)
    assert a == pytest.approx(0.3, abs=0.15) and b == pytest.approx(0.8, abs=0.05) and t > 3


def test_differenza_sharpe_identiche():
    rng = np.random.default_rng(5)
    x = pd.Series(rng.normal(0.5, 3, 400))
    d = st.differenza_sharpe(x, x, repliche=200)
    assert d["differenza"] == pytest.approx(0) and d["p"] == 1.0


def test_potenza_ed_effetto_minimo():
    mde = st.effetto_minimo(5.0, 400)
    assert st.potenza_test(mde, 5.0, 400) == pytest.approx(0.8, abs=0.01)
    assert st.potenza_test(0.0, 5.0, 400) == pytest.approx(0.05, abs=0.001)
