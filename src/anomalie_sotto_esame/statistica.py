"""Strumenti statistici scritti da zero: t-statistic, test multipli, Sharpe ratio deflazionato, regressioni robuste,
bootstrap a blocchi e potenza dei test."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import stats

EULERO = 0.5772156649015329


@dataclass
class Media:
    n: int
    media: float
    t: float  # errori standard classici (come negli articoli)
    t_nw: float  # Newey-West
    sharpe: float  # mensile

    @property
    def p(self) -> float:
        """p-value bilaterale della t classica."""
        return float(2 * stats.norm.sf(abs(self.t))) if np.isfinite(self.t) else np.nan


def varianza_nw(x: np.ndarray, lag: int) -> float:
    """Varianza di lungo periodo di Newey-West (pesi di Bartlett) di una serie già centrata."""
    n = len(x)
    v = x @ x / n
    for k in range(1, min(lag, n - 1) + 1):
        v += 2 * (1 - k / (lag + 1)) * (x[k:] @ x[:-k]) / n
    return float(v)


def lag_nw(n: int) -> int:
    """Regola di Newey e West (1994): floor(4 (n/100)^(2/9))."""
    return int(np.floor(4 * (n / 100) ** (2 / 9)))


def media_t(x: pd.Series | np.ndarray, lag: int | None = None) -> Media:
    """Media di una serie di rendimenti con t classica e t di Newey-West."""
    v = np.asarray(pd.Series(x).dropna(), dtype=float)
    n = len(v)
    if n < 3:
        return Media(n, np.nan, np.nan, np.nan, np.nan)
    m, s = v.mean(), v.std(ddof=1)
    lw = varianza_nw(v - m, lag_nw(n) if lag is None else lag)
    t = m / (s / np.sqrt(n)) if s > 0 else np.nan
    t_nw = m / np.sqrt(lw / n) if lw > 0 else np.nan
    return Media(n, float(m), float(t), float(t_nw), float(m / s) if s > 0 else np.nan)


# ---------------------------------------------------------------------------------------------- test multipli


def benjamini_hochberg(p: np.ndarray, q: float = 0.05, dipendenza: bool = False) -> np.ndarray:
    """Rifiuti della procedura di Benjamini-Hochberg (o di Benjamini-Yekutieli se ``dipendenza``) al livello ``q``."""
    p = np.asarray(p, dtype=float)
    ok = np.isfinite(p)
    m = ok.sum()
    rifiuta = np.zeros(len(p), dtype=bool)
    if m == 0:
        return rifiuta
    c = np.sum(1 / np.arange(1, m + 1)) if dipendenza else 1.0
    idx = np.where(ok)[0][np.argsort(p[ok])]
    soglie = q * np.arange(1, m + 1) / (m * c)
    sotto = np.nonzero(p[idx] <= soglie)[0]
    if len(sotto):
        rifiuta[idx[: sotto.max() + 1]] = True
    return rifiuta


def holm(p: np.ndarray, alfa: float = 0.05) -> np.ndarray:
    """Rifiuti della procedura di Holm (controllo del family-wise error rate)."""
    p = np.asarray(p, dtype=float)
    ok = np.isfinite(p)
    m = ok.sum()
    rifiuta = np.zeros(len(p), dtype=bool)
    idx = np.where(ok)[0][np.argsort(p[ok])]
    for k, i in enumerate(idx):
        if p[i] > alfa / (m - k):
            break
        rifiuta[i] = True
    return rifiuta


def p_unilaterale(t: np.ndarray) -> np.ndarray:
    """p-value unilaterale (ipotesi alternativa: media positiva) da una t con distribuzione normale."""
    return stats.norm.sf(np.asarray(t, dtype=float))


# ------------------------------------------------------------------------------------- Sharpe ratio deflazionato


def sharpe_massimo_atteso(n_prove: float, varianza_sharpe: float) -> float:
    """Sharpe massimo atteso fra ``n_prove`` strategie senza alcun rendimento vero (Bailey e López de Prado, 2014)."""
    if n_prove <= 1:
        return 0.0
    z = (1 - EULERO) * stats.norm.ppf(1 - 1 / n_prove) + EULERO * stats.norm.ppf(1 - 1 / (n_prove * np.e))
    return float(np.sqrt(varianza_sharpe) * z)


def sharpe_probabilistico(sr: float, n: int, asimmetria: float, curtosi: float, sr_rif: float = 0.0) -> float:
    """Probabilità che lo Sharpe vero superi ``sr_rif``, tenendo conto di lunghezza, asimmetria e curtosi."""
    den = 1 - asimmetria * sr + (curtosi - 1) / 4 * sr**2
    if n < 3 or not np.isfinite(sr) or den <= 0:
        return np.nan
    return float(stats.norm.cdf((sr - sr_rif) * np.sqrt(n - 1) / np.sqrt(den)))


def sharpe_deflazionato(rendimenti: pd.DataFrame | dict, n_prove: float | None = None) -> pd.DataFrame:
    """Sharpe ratio deflazionato di ciascuna serie: lo Sharpe probabilistico rispetto al massimo atteso per caso.

    ``rendimenti`` contiene una serie per strategia (ciascuna sul proprio campione). La varianza degli Sharpe è
    quella osservata fra le strategie; ``n_prove`` è il numero di strategie provate (di base, quelle date).
    """
    serie = {k: pd.Series(v).dropna() for k, v in dict(rendimenti).items()}
    righe = {}
    for k, s in serie.items():
        x = s.to_numpy(dtype=float)
        sd = x.std(ddof=1)
        righe[k] = {"n": len(x), "sharpe": x.mean() / sd if sd > 0 else np.nan,
                    "asimmetria": stats.skew(x), "curtosi": stats.kurtosis(x, fisher=False)}
    df = pd.DataFrame(righe).T
    n = len(df) if n_prove is None else n_prove
    sr0 = sharpe_massimo_atteso(n, float(df["sharpe"].var(ddof=1)))
    df["sharpe_soglia"] = sr0
    df["dsr"] = [sharpe_probabilistico(r.sharpe, int(r.n), r.asimmetria, r.curtosi, sr0) for r in df.itertuples()]
    return df


def numero_effettivo(rendimenti: pd.DataFrame) -> float:
    """Numero effettivo di strategie indipendenti dagli autovalori della matrice di correlazione: (Σλ)² / Σλ²."""
    c = rendimenti.corr(min_periods=60).fillna(0).to_numpy()
    np.fill_diagonal(c, 1)
    lam = np.clip(np.linalg.eigvalsh(c), 0, None)
    return float(lam.sum() ** 2 / (lam**2).sum())


# ---------------------------------------------------------------------------------------------- regressioni


@dataclass
class Regressione:
    coef: pd.Series
    se: pd.Series
    n: int

    @property
    def t(self) -> pd.Series:
        return self.coef / self.se

    @property
    def p(self) -> pd.Series:
        return pd.Series(2 * stats.norm.sf(np.abs(self.t)), index=self.coef.index)


def ols(y: pd.Series, X: pd.DataFrame, cluster: pd.Series | None = None, lag: int | None = None) -> Regressione:
    """OLS con errori standard robusti: per cluster (``cluster``) oppure di Newey-West (``lag``, serie storiche)."""
    d = pd.concat([y.rename("_y"), X], axis=1).dropna()
    if cluster is not None:
        d = d.join(cluster.rename("_g"), how="inner")
    Y = d["_y"].to_numpy(float)
    Xm = d[X.columns].to_numpy(float)
    n, k = Xm.shape
    XtX_inv = np.linalg.pinv(Xm.T @ Xm)
    b = XtX_inv @ Xm.T @ Y
    u = Y - Xm @ b
    if cluster is not None:
        g = d["_g"].to_numpy()
        S = np.zeros((k, k))
        for gruppo in np.unique(g):
            s = Xm[g == gruppo].T @ u[g == gruppo]
            S += np.outer(s, s)
        G = len(np.unique(g))
        S *= G / max(G - 1, 1) * (n - 1) / max(n - k, 1)
    else:
        L = lag_nw(n) if lag is None else lag
        Z = Xm * u[:, None]
        S = Z.T @ Z
        for j in range(1, L + 1):
            G_ = Z[j:].T @ Z[:-j]
            S += (1 - j / (L + 1)) * (G_ + G_.T)
    V = XtX_inv @ S @ XtX_inv
    return Regressione(pd.Series(b, index=X.columns), pd.Series(np.sqrt(np.diag(V)), index=X.columns), n)


def alfa_capm(r: pd.Series, mercato: pd.Series) -> tuple[float, float, float]:
    """Alfa mensile, t di Newey-West dell'alfa e beta rispetto al mercato."""
    d = pd.concat([r.rename("r"), mercato.rename("m")], axis=1).dropna()
    if len(d) < 24:
        return np.nan, np.nan, np.nan
    X = pd.DataFrame({"alfa": 1.0, "beta": d["m"]}, index=d.index)
    reg = ols(d["r"], X)
    return float(reg.coef["alfa"]), float(reg.t["alfa"]), float(reg.coef["beta"])


# ------------------------------------------------------------------------------------------------- bootstrap


def indici_blocchi(n: int, blocco: int, rng: np.random.Generator) -> np.ndarray:
    """Indici di un campione bootstrap a blocchi mobili (circolari) di lunghezza ``blocco``."""
    k = int(np.ceil(n / blocco))
    inizi = rng.integers(0, n, size=k)
    return ((inizi[:, None] + np.arange(blocco)[None, :]) % n).ravel()[:n]


def differenza_sharpe(a: pd.Series, b: pd.Series, blocco: int = 12, repliche: int = 2000,
                      seed: int = 0) -> dict[str, float]:
    """Differenza fra gli Sharpe annualizzati di ``a`` e ``b`` sugli stessi mesi, con intervallo al 95% e p-value
    bilaterale da bootstrap a blocchi (che conserva la correlazione fra le due serie e l'autocorrelazione)."""
    d = pd.concat([a.rename("a"), b.rename("b")], axis=1).dropna().to_numpy(float)
    rng = np.random.default_rng(seed)

    def sr(x: np.ndarray) -> np.ndarray:
        return x.mean(axis=0) / x.std(axis=0, ddof=1) * np.sqrt(12)

    oss = sr(d)
    diff = oss[0] - oss[1]
    boot = np.empty(repliche)
    for i in range(repliche):
        s = sr(d[indici_blocchi(len(d), blocco, rng)])
        boot[i] = s[0] - s[1]
    centr = boot - boot.mean()
    p = float(np.mean(np.abs(centr) >= abs(diff)))
    lo, hi = np.quantile(boot, [0.025, 0.975])
    return {"sharpe_a": float(oss[0]), "sharpe_b": float(oss[1]), "differenza": float(diff),
            "ic_basso": float(lo), "ic_alto": float(hi), "p": p, "mesi": len(d)}


def intervallo_media(x: pd.Series, blocco: int = 12, repliche: int = 2000, seed: int = 0) -> tuple[float, float]:
    """Intervallo al 95% della media di una serie con bootstrap a blocchi."""
    v = pd.Series(x).dropna().to_numpy(float)
    rng = np.random.default_rng(seed)
    m = np.array([v[indici_blocchi(len(v), blocco, rng)].mean() for _ in range(repliche)])
    lo, hi = np.quantile(m, [0.025, 0.975])
    return float(lo), float(hi)


# ---------------------------------------------------------------------------------------------------- potenza


def effetto_minimo(volatilita: float, n: int, alfa: float = 0.05, potenza: float = 0.8) -> float:
    """Rendimento medio minimo che un test bilaterale al livello ``alfa`` riconosce con probabilità ``potenza``."""
    if n < 3 or not np.isfinite(volatilita):
        return np.nan
    return float((stats.norm.ppf(1 - alfa / 2) + stats.norm.ppf(potenza)) * volatilita / np.sqrt(n))


def potenza_test(media_vera: float, volatilita: float, n: int, alfa: float = 0.05) -> float:
    """Probabilità che un test bilaterale riconosca una media positiva ``media_vera`` con ``n`` osservazioni."""
    if n < 3 or not np.isfinite(volatilita) or volatilita <= 0:
        return np.nan
    nc = media_vera / (volatilita / np.sqrt(n))
    z = stats.norm.ppf(1 - alfa / 2)
    return float(stats.norm.sf(z - nc) + stats.norm.cdf(-z - nc))
