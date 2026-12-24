"""Il protocollo: 212 anomalie americane nel campione originale, fuori campione e dopo la pubblicazione, con test
multipli, Sharpe deflazionato e costi; poi 153 fattori globali negli Stati Uniti, in Europa e in Italia."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from . import costi, statistica
from .dati import AREE, Dati


@dataclass
class Configurazione:
    soglia_t: float = 1.96  # significatività classica
    soglia_hlz: float = 3.0  # Harvey, Liu e Zhu (2016)
    q_fdr: float = 0.05  # false discovery rate di Benjamini-Hochberg
    dsr_minimo: float = 0.95  # Sharpe deflazionato
    prove_dsr: int | None = None  # strategie provate per il DSR (di base, le 212 anomalie)
    costo_pesi_uguali: float = 0.50  # costo per operazione, in %
    costo_capitalizzazione: float = 0.25
    inizio_portafoglio: int = 1980  # portafoglio "letteratura in tempo reale"
    inizio_estero: str = "1991-01"  # Europa e Italia: da quando ci sono abbastanza fattori
    mesi_minimi: int = 120  # un fattore estero entra solo con almeno 10 anni di dati
    eventi: tuple[int, int] = (-10, 20)  # anni relativi alla pubblicazione nel grafico del decadimento
    blocco: int = 12
    repliche: int = 2000
    seed: int = 7


@dataclass
class Analisi:
    cfg: Configurazione
    dati: Dati
    anomalie: pd.DataFrame  # una riga per anomalia OSAP
    imbuto: pd.DataFrame
    decadimento: pd.DataFrame  # regressione di McLean e Pontiff
    eventi: pd.DataFrame  # rendimento normalizzato per anno relativo alla pubblicazione
    portafoglio: pd.DataFrame  # mesi: lordo, netto, mercato, numero di anomalie
    confronto_portafoglio: dict
    sensibilita_costi: pd.DataFrame
    per_tipo: pd.DataFrame
    dsr_prove: pd.DataFrame
    soglie: pd.DataFrame
    globale: pd.DataFrame  # una riga per (fattore, area)
    sintesi_aree: pd.DataFrame
    gruppi: pd.DataFrame
    decadimento_aree: pd.DataFrame
    mercati: pd.DataFrame
    controlli: dict = field(default_factory=dict)


# ------------------------------------------------------------------------------------------------ Stati Uniti


def _periodi(segnali: pd.DataFrame, indice: pd.PeriodIndex) -> pd.DataFrame:
    """Per ogni mese e anomalia: 0 nel campione originale, 1 fuori campione prima della pubblicazione, 2 dopo,
    NaN prima del campione."""
    anno = indice.year.to_numpy()[:, None]
    ini = segnali["inizio_campione"].to_numpy()[None, :]
    fin = segnali["fine_campione"].to_numpy()[None, :]
    pub = segnali["anno"].to_numpy()[None, :]
    p = np.select([anno < ini, anno <= fin, anno <= pub], [np.nan, 0, 1], default=2)
    return pd.DataFrame(p, index=indice, columns=segnali.index)


def analisi_anomalie(d: Dati, cfg: Configurazione) -> tuple[pd.DataFrame, pd.DataFrame]:
    s = d.segnali
    r = d.osap[s.index]
    per = _periodi(s, r.index)
    tau = costi.turnover_mensile(s)
    c_op = costi.costo_operazione(s, cfg.costo_pesi_uguali, cfg.costo_capitalizzazione)
    c_mese = costi.costo_mensile(tau, c_op)
    netto = r - c_mese
    mkt = d.french["usa"]["mercato"]
    righe = {}
    for k in s.index:
        x, p = r[k], per[k]
        dentro, fuori, dopo = (statistica.media_t(x[p == i]) for i in (0, 1, 2))
        dopo_n = statistica.media_t(netto[k][p == 2])
        a, ta, b = statistica.alfa_capm(x[p == 2], mkt)
        righe[k] = {
            "n_campione": dentro.n, "media_campione": dentro.media, "t_campione": dentro.t,
            "t_nw_campione": dentro.t_nw, "sharpe_campione": dentro.sharpe,
            "n_fuori": fuori.n, "media_fuori": fuori.media, "t_fuori": fuori.t,
            "n_dopo": dopo.n, "media_dopo": dopo.media, "t_dopo": dopo.t, "t_nw_dopo": dopo.t_nw,
            "sharpe_dopo": dopo.sharpe, "media_netta_dopo": dopo_n.media, "t_netto_dopo": dopo_n.t,
            "alfa_capm_dopo": a, "t_alfa_dopo": ta, "beta_dopo": b,
        }
    t = s.join(pd.DataFrame(righe).T.astype(float))
    t["turnover"] = tau
    t["costo_operazione"] = c_op
    t["costo_mensile"] = c_mese
    t["costo_pareggio"] = costi.costo_pareggio(t["media_dopo"], tau)
    t["rapporto_dopo"] = t["media_dopo"] / t["media_campione"]

    # Campione originale: soglie, test multipli, Sharpe deflazionato
    p_camp = 2 * statistica.stats.norm.sf(t["t_campione"].abs())
    t["replica"] = (t["t_campione"] > cfg.soglia_t)
    t["hlz"] = t["t_campione"] > cfg.soglia_hlz
    t["bh_campione"] = statistica.benjamini_hochberg(np.where(t["media_campione"] > 0, p_camp, 1), cfg.q_fdr)
    t["holm_campione"] = statistica.holm(np.where(t["media_campione"] > 0, p_camp, 1), cfg.q_fdr)
    ds = statistica.sharpe_deflazionato({k: r[k][per[k] == 0] for k in s.index}, cfg.prove_dsr)
    t["dsr"] = ds["dsr"].astype(float)
    t["sharpe_soglia"] = ds["sharpe_soglia"].astype(float)
    t["dsr_ok"] = t["dsr"] >= cfg.dsr_minimo

    # Dopo la pubblicazione: lordo e netto, correzione per test multipli (unilaterale: l'ipotesi è il segno pubblicato)
    t["sig_dopo"] = t["t_dopo"] > cfg.soglia_t
    t["bh_dopo"] = statistica.benjamini_hochberg(statistica.p_unilaterale(t["t_dopo"]), cfg.q_fdr)
    t["sig_netto"] = t["t_netto_dopo"] > cfg.soglia_t
    t["bh_netto"] = statistica.benjamini_hochberg(statistica.p_unilaterale(t["t_netto_dopo"]), cfg.q_fdr)
    t["sopravvive"] = t["bh_netto"] & (t["media_netta_dopo"] > 0)
    return t, per


def imbuto(t: pd.DataFrame) -> pd.DataFrame:
    rep = t["replica"]
    passi = [
        ("Pubblicate (Open Source Asset Pricing)", pd.Series(True, index=t.index)),
        ("Replicate nel campione originale (t > 1,96)", rep),
        ("Rendimento ancora positivo dopo la pubblicazione", rep & (t["media_dopo"] > 0)),
        ("Significative dopo la pubblicazione (FDR 5%)", rep & t["bh_dopo"]),
        ("Significative anche al netto dei costi (FDR 5%)", rep & t["sopravvive"]),
    ]
    return pd.DataFrame([{"passo": n, "anomalie": int(m.sum()), "quota": m.mean()} for n, m in passi])


def decadimento_mp(d: Dati, t: pd.DataFrame, per: pd.DataFrame, cfg: Configurazione
                   ) -> tuple[pd.DataFrame, pd.DataFrame]:
    """McLean e Pontiff (2016): rendimento normalizzato per la media nel campione originale (100 = come nel
    campione), regredito sugli indicatori "fuori campione" e "dopo la pubblicazione", errori per cluster di mese.
    Solo anomalie con media positiva nel campione."""
    ok = t.index[t["media_campione"] > 0]
    r = d.osap[ok] / t.loc[ok, "media_campione"] * 100
    lungo = pd.DataFrame({"y": r.stack(), "periodo": per[ok].stack()}).dropna()
    lungo["mese"] = lungo.index.get_level_values(0).astype(str)
    X = pd.DataFrame({"costante": 1.0, "fuori": (lungo["periodo"] == 1) * 1.0,
                      "dopo": (lungo["periodo"] == 2) * 1.0}, index=lungo.index)
    reg = statistica.ols(lungo["y"], X, cluster=lungo["mese"])
    dec = pd.DataFrame({"coef": reg.coef, "se": reg.se, "t": reg.t, "p": reg.p})
    dec.attrs["osservazioni"] = reg.n
    dec.attrs["anomalie"] = len(ok)

    anni = per.index.year.to_numpy()[:, None] - t.loc[ok, "anno"].to_numpy()[None, :]
    ev = pd.DataFrame({"y": r.stack(), "anno_rel": pd.DataFrame(anni, index=r.index, columns=ok).stack()}).dropna()
    lo, hi = cfg.eventi
    ev = ev[(ev["anno_rel"] >= lo) & (ev["anno_rel"] <= hi)]
    g = ev.groupby("anno_rel")["y"]
    eventi = pd.DataFrame({"media": g.mean(), "se": g.std() / np.sqrt(g.count()), "n": g.count()})
    # Media mobile su 3 anni per leggere la tendenza
    eventi["tendenza"] = eventi["media"].rolling(3, center=True, min_periods=1).mean()
    return dec, eventi


def portafoglio_letteratura(d: Dati, t: pd.DataFrame, cfg: Configurazione) -> tuple[pd.DataFrame, dict]:
    """Ogni mese, a pesi uguali, tutte le anomalie già pubblicate (anno di pubblicazione precedente): quello che
    avrebbe ottenuto chi seguiva la letteratura in tempo reale."""
    r = d.osap[t.index]
    anno = r.index.year.to_numpy()[:, None]
    pubblicata = anno > t["anno"].to_numpy()[None, :]
    lordo = r.where(pubblicata)
    netto = (r - t["costo_mensile"]).where(pubblicata)
    mkt = d.french["usa"]["mercato"]
    p = pd.DataFrame({"lordo": lordo.mean(axis=1), "netto": netto.mean(axis=1), "n": lordo.notna().sum(axis=1)})
    p = p[(p.index.year >= cfg.inizio_portafoglio) & (p["n"] > 0)].join(mkt.rename("mercato"), how="inner")
    conf = {
        "lordo": statistica.media_t(p["lordo"]), "netto": statistica.media_t(p["netto"]),
        "mercato": statistica.media_t(p["mercato"]),
        "sharpe_lordo_vs_mercato": statistica.differenza_sharpe(p["lordo"], p["mercato"], cfg.blocco, cfg.repliche,
                                                                cfg.seed),
        "sharpe_netto_vs_mercato": statistica.differenza_sharpe(p["netto"], p["mercato"], cfg.blocco, cfg.repliche,
                                                                cfg.seed + 1),
        "alfa_netto": statistica.alfa_capm(p["netto"], p["mercato"]),
        "decenni": p[["lordo", "netto", "mercato"]].groupby((p.index.year // 10) * 10).mean() * 12,
    }
    return p, conf


def sensibilita(t: pd.DataFrame, cfg: Configurazione) -> pd.DataFrame:
    """Anomalie che sopravvivono dopo la pubblicazione (FDR 5%) al variare del costo per operazione."""
    righe = []
    rapporto = cfg.costo_capitalizzazione / cfg.costo_pesi_uguali
    scala = np.where(t["pesi"].eq("VW"), rapporto, 1.0)  # i titoli grandi costano meno, nella stessa proporzione
    for c in (0.0, 0.10, 0.25, 0.50, 0.75, 1.00):
        costo = 4 * t["turnover"] * c * scala
        netto = t["media_dopo"] - costo
        tn = t["t_dopo"] * netto / t["media_dopo"]
        sig = statistica.benjamini_hochberg(statistica.p_unilaterale(tn), cfg.q_fdr) & (netto > 0)
        righe.append({"costo": c, "sopravvivono": int(sig.sum()), "media_netta": float(netto.mean() * 12)})
    return pd.DataFrame(righe)


def soglie(t: pd.DataFrame) -> pd.DataFrame:
    """Quante anomalie superano, nel campione originale, soglie via via più severe."""
    passi = [
        ("t > 1,96 (la soglia degli articoli)", t["replica"]),
        ("Benjamini-Hochberg, FDR 5%", t["bh_campione"]),
        ("t > 3 (Harvey, Liu e Zhu)", t["hlz"]),
        ("Holm, errore familiare 5%", t["holm_campione"]),
        ("Sharpe deflazionato > 95%", t["dsr_ok"]),
    ]
    return pd.DataFrame([{"soglia": n, "anomalie": int(m.sum())} for n, m in passi])


def per_tipo(t: pd.DataFrame) -> pd.DataFrame:
    g = t.groupby("tipo_dato")
    out = pd.DataFrame({
        "anomalie": g.size(),
        "media_campione": g["media_campione"].mean() * 12,
        "media_dopo": g["media_dopo"].mean() * 12,
        "media_netta_dopo": g["media_netta_dopo"].mean() * 12,
        "sopravvivono": g["sopravvive"].sum(),
    })
    out["calo"] = 1 - out["media_dopo"] / out["media_campione"]
    return out.sort_values("anomalie", ascending=False)


def dsr_per_prove(d: Dati, t: pd.DataFrame, per: pd.DataFrame) -> pd.DataFrame:
    """Quante anomalie superano il DSR se le strategie davvero provate fossero di più delle 212 pubblicate."""
    serie = {k: d.osap[k][per[k] == 0] for k in t.index}
    righe = []
    for n in (212, 500, 1000, 5000, 10000):
        ds = statistica.sharpe_deflazionato(serie, n)
        righe.append({"prove": n, "soglia_sharpe_annuo": float(ds["sharpe_soglia"].iloc[0] * np.sqrt(12)),
                      "superano": int((ds["dsr"] >= 0.95).sum())})
    return pd.DataFrame(righe)


# --------------------------------------------------------------------------------------- Europa e Italia (JKP)


def analisi_globale(d: Dati, cfg: Configurazione) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    inizio = pd.Period(cfg.inizio_estero, freq="M")
    det = d.dettagli
    righe = []
    for area in AREE:
        f = d.jkp[area].loc[inizio:]
        for k in f.columns:
            x = f[k].dropna()
            m = statistica.media_t(x)
            vol = x.std(ddof=1)
            righe.append({"fattore": k, "area": area, "n": m.n, "media": m.media, "t": m.t, "t_nw": m.t_nw,
                          "sharpe": m.sharpe, "volatilita": vol,
                          "effetto_minimo": statistica.effetto_minimo(vol, m.n)})
    g = pd.DataFrame(righe)
    g = g[g["n"] >= cfg.mesi_minimi].copy()
    g["sig"] = g["t_nw"] > cfg.soglia_t
    g["bh"] = False
    for idx in g.groupby("area").groups.values():
        g.loc[idx, "bh"] = statistica.benjamini_hochberg(statistica.p_unilaterale(g.loc[idx, "t_nw"]), cfg.q_fdr)
    g = g.join(det[["nome", "gruppo", "anno", "articolo"]], on="fattore")

    usa = g[g["area"] == "usa"].set_index("fattore")
    # Potenza: con la volatilità e la lunghezza dell'area, il rendimento americano dello stesso periodo si vedrebbe?
    g["potenza_media_usa"] = [
        statistica.potenza_test(usa["media"].get(r.fattore, np.nan), r.volatilita, int(r.n)) for r in g.itertuples()
    ]
    sint = []
    for area in AREE:
        x = g[g["area"] == area]
        sig_usa = usa.index[usa["bh"]]
        rep = x[x["fattore"].isin(sig_usa)]
        sint.append({
            "area": area, "fattori": len(x), "media_annua": x["media"].mean() * 12,
            "positivi": int((x["media"] > 0).sum()), "sig_t196": int(x["sig"].sum()), "sig_bh": int(x["bh"].sum()),
            "replicano_usa": int(rep["bh"].sum()), "su_usa": len(rep),
            "potenza_media": float(x["potenza_media_usa"].mean()),
            "correlazione_t_usa": float(np.corrcoef(x.set_index("fattore")["t_nw"].reindex(usa.index).fillna(0),
                                                    usa["t_nw"])[0, 1]),
        })
    sint = pd.DataFrame(sint).set_index("area")

    gr = g.groupby(["gruppo", "area"]).agg(fattori=("fattore", "size"), media=("media", "mean"),
                                           quota_bh=("bh", "mean")).reset_index()
    gr["media"] *= 12

    # Decadimento dopo la pubblicazione in ciascuna area (fattori pubblicati dal 1996, con almeno 5 anni prima)
    dec = []
    for area in AREE:
        f = d.jkp[area].loc[inizio:]
        stack = f.stack().rename("y").reset_index()
        stack.columns = ["mese", "fattore", "y"]
        stack = stack.join(det["anno"], on="fattore")
        stack = stack[stack["anno"] >= inizio.year + 5]
        stack["dopo"] = (stack["mese"].dt.year > stack["anno"]) * 1.0
        # effetto fisso per fattore: si toglie la media del fattore prima della pubblicazione
        pre = stack[stack["dopo"] == 0].groupby("fattore")["y"].mean()
        stack = stack[stack["fattore"].isin(pre.index)]
        X = pd.get_dummies(stack["fattore"], dtype=float)
        X["dopo"] = stack["dopo"]
        reg = statistica.ols(stack["y"], X, cluster=stack["mese"].astype(str))
        dec.append({"area": area, "fattori": stack["fattore"].nunique(), "media_prima": float(pre.mean() * 12),
                    "variazione_dopo": float(reg.coef["dopo"] * 12), "t": float(reg.t["dopo"])})
    dec = pd.DataFrame(dec).set_index("area")
    return g, sint, gr, dec


def confronto_mercati(d: Dati, cfg: Configurazione) -> pd.DataFrame:
    """In ogni area: il portafoglio a pesi uguali di tutti i fattori contro il mercato, sugli stessi mesi."""
    inizio = pd.Period(cfg.inizio_estero, freq="M")
    righe = []
    for i, area in enumerate(AREE):
        f = d.jkp[area].loc[inizio:]
        tutti = f.mean(axis=1)
        mkt = d.mercato[area].loc[inizio:]
        ds = statistica.differenza_sharpe(tutti, mkt, cfg.blocco, cfg.repliche, cfg.seed + 10 + i)
        m = statistica.media_t(tutti)
        righe.append({"area": area, "media_fattori": m.media * 12, "t_fattori": m.t_nw,
                      "media_mercato": mkt.mean() * 12, **ds})
    return pd.DataFrame(righe).set_index("area")


def controlli(d: Dati) -> dict:
    """Coerenza fra le fonti: correlazione fra fattori JKP e French che misurano la stessa cosa."""
    out = {}
    coppie = {"valore (be_me vs HML)": ("be_me", "hml"), "momentum (ret_12_1 vs MOM)": ("ret_12_1", "mom"),
              "redditività (ope_be vs RMW)": ("ope_be", "rmw"), "investimenti (at_gr1 vs CMA)": ("at_gr1", "cma")}
    for area in ("usa", "europa"):
        for nome, (j, f) in coppie.items():
            x = pd.concat([d.jkp[area][j], d.french[area][f]], axis=1).dropna()
            out[(area, nome)] = float(x.corr().iloc[0, 1])
        x = pd.concat([d.mercato[area], d.french[area]["mercato"]], axis=1).dropna()
        out[(area, "mercato")] = float(x.corr().iloc[0, 1])
    # OSAP contro JKP per due anomalie classiche, negli Stati Uniti
    for nome, (o, j) in {"OSAP BM vs JKP be_me": ("BM", "be_me"), "OSAP Mom12m vs JKP ret_12_1": ("Mom12m", "ret_12_1")
                         }.items():
        x = pd.concat([d.osap[o], d.jkp["usa"][j]], axis=1).dropna()
        out[("usa", nome)] = float(x.corr().iloc[0, 1])
    return out


def analizza(cfg: Configurazione, d: Dati) -> Analisi:
    t, per = analisi_anomalie(d, cfg)
    dec, ev = decadimento_mp(d, t, per, cfg)
    port, conf = portafoglio_letteratura(d, t, cfg)
    g, sint, gr, dec_aree = analisi_globale(d, cfg)
    return Analisi(
        cfg=cfg, dati=d, anomalie=t, imbuto=imbuto(t), decadimento=dec, eventi=ev, portafoglio=port,
        confronto_portafoglio=conf, sensibilita_costi=sensibilita(t, cfg), per_tipo=per_tipo(t),
        dsr_prove=dsr_per_prove(d, t, per), soglie=soglie(t), globale=g, sintesi_aree=sint, gruppi=gr,
        decadimento_aree=dec_aree,
        mercati=confronto_mercati(d, cfg), controlli=controlli(d),
    )
