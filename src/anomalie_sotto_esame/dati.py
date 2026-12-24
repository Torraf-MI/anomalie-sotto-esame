"""Dati pubblici: oltre 200 anomalie azionarie pubblicate e 153 fattori globali, Stati Uniti, Europa e Italia.

I file in ``dati_pubblici/`` sono una copia congelata delle fonti, con data di estrazione e checksum SHA-256 in
``fonti.json``. ``aggiorna()`` li ricostruisce dalle fonti ufficiali.

* ``osap_rendimenti.csv.gz``: rendimento mensile (in %) dei portafogli long-short delle 212 anomalie "predictor" di
  Open Source Asset Pricing (Chen e Zimmermann), release 2026.10, dal 1926 al 2025. Ogni portafoglio è costruito come
  nell'articolo originale (quantili, pesi e ribilanciamento), con il segno dell'articolo: un rendimento medio
  positivo vuol dire che l'anomalia funziona nella direzione pubblicata.
* ``osap_segnali.csv``: per ogni anomalia, autori, anno di pubblicazione, periodo del campione originale, t-statistic
  e rendimento riportati nell'articolo, tipo di dato, pesi, frequenza di ribilanciamento.
* ``jkp_fattori.csv.gz``: rendimento mensile (in %, dollari) dei 153 fattori di Jensen, Kelly e Pedersen (2023),
  pesi per capitalizzazione con tetto, con il segno della letteratura, per Stati Uniti, Europa e Italia, più il
  mercato (rendimento in eccesso). "Europa" è la media semplice, mese per mese, dei 15 paesi europei sviluppati
  disponibili: Austria, Belgio, Danimarca, Finlandia, Francia, Germania, Irlanda, Italia, Norvegia, Paesi Bassi,
  Portogallo, Regno Unito, Spagna, Svezia, Svizzera.
* ``jkp_dettagli.csv``: per ogni fattore JKP, nome, articolo, anno, periodo del campione originale, gruppo (uno dei 13
  cluster di JKP) e numero medio di titoli per lato in Italia, Europa e Stati Uniti.
* ``french.csv``: fattori di Fama e French (mercato, SMB, HML, RMW, CMA, momentum, tasso privo di rischio) per Stati
  Uniti ed Europa, dalla Data Library di Kenneth French, in %.
"""

from __future__ import annotations

import hashlib
import io
import json
import re
import urllib.request
import zipfile
from dataclasses import dataclass
from datetime import date
from importlib import resources
from pathlib import Path

import numpy as np
import pandas as pd

FILE_DATI = ("osap_rendimenti.csv.gz", "osap_segnali.csv", "jkp_fattori.csv.gz", "jkp_dettagli.csv", "french.csv")

OSAP_BASE = "https://huggingface.co/datasets/OpenSourceAP/CrossSection/resolve/main/"
OSAP_RENDIMENTI = OSAP_BASE + "Portfolios/Full%20Sets%20OP/PredictorLSretWide.parquet"
OSAP_SEGNALI = OSAP_BASE + "SignalDoc.csv"
JKP_BASE = "https://data.jkpfactors.com/public/"
JKP_DETTAGLI = "https://raw.githubusercontent.com/bkelly-lab/jkp-data/main/src/jkp/data/resources/factor_details.xlsx"
JKP_CLUSTER = "https://raw.githubusercontent.com/bkelly-lab/ReplicationCrisis/master/GlobalFactors/Cluster%20Labels.csv"
FRENCH_BASE = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/"
FRENCH_FILE = {
    "usa": ("F-F_Research_Data_5_Factors_2x3", "F-F_Momentum_Factor"),
    "europa": ("Europe_5_Factors", "Europe_Mom_Factor"),
}

PAESI_EUROPA = ("aut", "bel", "dnk", "fin", "fra", "deu", "irl", "ita", "nor", "nld", "prt", "gbr", "esp", "swe", "che")
AREE = {"usa": "Stati Uniti", "europa": "Europa", "ita": "Italia"}
# Fattori JKP senza citazione nel file dei dettagli: articolo di riferimento integrato a mano
ARTICOLI_MANCANTI = {
    "cop_at": "Ball, Gerakos, Linnainmaa e Nikolaev (2016)", "op_at": "Ball, Gerakos, Linnainmaa e Nikolaev (2015)",
    "gp_atl1": "Novy-Marx (2013)", "ope_bel1": "Fama e French (2015)",
    "iskew_capm_21d": "Boyer, Mitton e Vorkink (2010)", "iskew_hxz4_21d": "Boyer, Mitton e Vorkink (2010)",
    "ivol_capm_21d": "Ang, Hodrick, Xing e Zhang (2006)", "ivol_hxz4_21d": "Ang, Hodrick, Xing e Zhang (2006)",
    "niq_at_chg1": "Balakrishnan, Bartov e Faurel (2010)", "niq_be_chg1": "Balakrishnan, Bartov e Faurel (2010)",
    "saleq_gr1": "Hou, Xue e Zhang (2020)",
}
MIN_PAESI_EUROPA = 5  # mesi con meno paesi disponibili non entrano nella media europea

COLONNE_SEGNALI = {
    "Acronym": "segnale", "Authors": "autori", "Year": "anno", "Journal": "rivista", "LongDescription": "descrizione",
    "SampleStartYear": "inizio_campione", "SampleEndYear": "fine_campione", "T-Stat": "t_articolo",
    "Return": "rendimento_articolo", "Cat.Data": "tipo_dato", "Cat.Economic": "categoria",
    "Predictability in OP": "evidenza", "Stock Weight": "pesi", "Portfolio Period": "ribilanciamento",
    "LS Quantile": "quantile",
}
TIPI_DATO = {
    "Accounting": "Bilancio", "Price": "Prezzi", "Analyst": "Analisti", "Trading": "Scambi", "Other": "Altro",
    "Options": "Opzioni", "13F": "Fondi (13F)", "Event": "Eventi",
}
CLUSTER = {
    "Accruals": "Accantonamenti", "Debt Issuance": "Emissione di debito", "Investment": "Investimenti",
    "Low Leverage": "Leva bassa", "Low Risk": "Rischio basso", "Momentum": "Momentum",
    "Profit Growth": "Crescita dei profitti", "Profitability": "Redditività", "Quality": "Qualità",
    "Seasonality": "Stagionalità", "Short-Term Reversal": "Inversione di breve", "Size": "Dimensione",
    "Value": "Valore",
}


@dataclass
class Dati:
    """Tutte le serie, già allineate su un indice mensile (``PeriodIndex``)."""

    osap: pd.DataFrame  # mesi x 212 anomalie, rendimenti in %
    segnali: pd.DataFrame  # indice: segnale
    jkp: dict[str, pd.DataFrame]  # area -> mesi x 153 fattori, in %
    mercato: pd.DataFrame  # mesi x aree, rendimento in eccesso del mercato JKP, in %
    dettagli: pd.DataFrame  # indice: fattore JKP
    french: dict[str, pd.DataFrame]  # area -> mesi x fattori, in %

    @property
    def n_anomalie(self) -> int:
        return self.osap.shape[1]


def _cartella_dati() -> Path:
    return Path(str(resources.files("anomalie_sotto_esame") / "dati_pubblici"))


def checksum(percorso: str | Path) -> str:
    return hashlib.sha256(Path(percorso).read_bytes()).hexdigest()


def verifica(cartella: str | Path | None = None) -> dict[str, bool]:
    """Confronta i file con i checksum di ``fonti.json``: ``True`` se il file è quello congelato."""
    c = Path(cartella) if cartella else _cartella_dati()
    fonti = json.loads((c / "fonti.json").read_text(encoding="utf-8"))
    return {f: (c / f).exists() and checksum(c / f) == fonti["file"][f]["sha256"] for f in FILE_DATI}


def _mesi(s: pd.Series | pd.Index) -> pd.PeriodIndex:
    return pd.PeriodIndex(pd.to_datetime(pd.Series(s).astype(str)), freq="M")


def carica(cartella: str | Path | None = None) -> Dati:
    """Legge la copia congelata (o una cartella prodotta da :func:`aggiorna`)."""
    c = Path(cartella) if cartella else _cartella_dati()
    osap = pd.read_csv(c / "osap_rendimenti.csv.gz", index_col="mese")
    osap.index = _mesi(osap.index)
    segnali = pd.read_csv(c / "osap_segnali.csv", index_col="segnale")
    segnali = segnali.loc[[s for s in osap.columns if s in segnali.index]]
    lungo = pd.read_csv(c / "jkp_fattori.csv.gz")
    lungo["mese"] = _mesi(lungo["mese"])
    jkp, mercato = {}, {}
    for area, g in lungo.groupby("area"):
        w = g.drop(columns="area").set_index("mese").sort_index()
        mercato[area] = w.pop("mkt")
        jkp[area] = w
    dettagli = pd.read_csv(c / "jkp_dettagli.csv", index_col="fattore")
    ff = pd.read_csv(c / "french.csv")
    ff["mese"] = _mesi(ff["mese"])
    french = {a: g.drop(columns="area").set_index("mese").sort_index() for a, g in ff.groupby("area")}
    return Dati(osap=osap, segnali=segnali, jkp=jkp, mercato=pd.DataFrame(mercato), dettagli=dettagli, french=french)


# ------------------------------------------------------------------------------------------------ aggiornamento


def _scarica(url: str, timeout: int = 300) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "anomalie-sotto-esame/0.1"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def _jkp_url(paese: str, tema: str) -> str:
    return f"{JKP_BASE}%5B{paese}%5D_%5B{tema}%5D_%5Bmonthly%5D_%5Bvw_cap%5D.parquet"


def leggi_french(testo: str) -> pd.DataFrame:
    """Prima tabella mensile (righe AAAAMM) di un CSV della Data Library di Kenneth French."""
    righe, colonne = [], None
    for riga in testo.splitlines():
        campi = [x.strip() for x in riga.split(",")]
        if colonne is None:
            if len(campi) > 1 and campi[0] == "" and any(campi[1:]):
                colonne = campi[1:]
            continue
        if re.fullmatch(r"\d{6}", campi[0]):
            righe.append([campi[0]] + [float(x) for x in campi[1:]])
        elif righe:
            break
    df = pd.DataFrame(righe, columns=["mese"] + colonne).set_index("mese")
    df.index = pd.PeriodIndex([f"{m[:4]}-{m[4:]}" for m in df.index], freq="M")
    return df.replace(-99.99, np.nan)


def _french(area: str) -> pd.DataFrame:
    parti = []
    for nome in FRENCH_FILE[area]:
        z = zipfile.ZipFile(io.BytesIO(_scarica(FRENCH_BASE + nome + "_CSV.zip")))
        parti.append(leggi_french(z.read(z.namelist()[0]).decode("latin-1")))
    df = pd.concat(parti, axis=1, join="inner")
    df.columns = [c.strip().lower().replace("-", "_") for c in df.columns]
    df = df.rename(columns={"mkt_rf": "mercato", "wml": "mom"})
    return df[["mercato", "smb", "hml", "rmw", "cma", "mom", "rf"]]


def anno_articolo(citazione: str) -> float:
    m = re.search(r"(19|20)\d{2}", str(citazione))
    return float(m.group(0)) if m else np.nan


def aggiorna(cartella: str | Path) -> Path:
    """Riscarica tutte le fonti e scrive in ``cartella`` gli stessi file della copia congelata, con ``fonti.json``.

    Servono la rete e ``pyarrow`` (``pip install -e ".[aggiorna]"``) per leggere i file parquet di OSAP e JKP.
    """
    c = Path(cartella)
    c.mkdir(parents=True, exist_ok=True)

    # Open Source Asset Pricing
    wide = pd.read_parquet(io.BytesIO(_scarica(OSAP_RENDIMENTI)))
    wide["mese"] = _mesi(wide.pop("date")).astype(str)
    wide = wide.set_index("mese").dropna(how="all")
    wide.round(4).to_csv(c / "osap_rendimenti.csv.gz", compression={"method": "gzip", "mtime": 0})
    doc = pd.read_csv(io.BytesIO(_scarica(OSAP_SEGNALI)))
    doc = doc[doc["Cat.Signal"] == "Predictor"][list(COLONNE_SEGNALI)].rename(columns=COLONNE_SEGNALI)
    doc["tipo_dato"] = doc["tipo_dato"].map(TIPI_DATO).fillna(doc["tipo_dato"])
    doc["evidenza"] = doc["evidenza"].str.replace(r"^\d_", "", regex=True)
    doc.sort_values("segnale").to_csv(c / "osap_segnali.csv", index=False)

    # Jensen, Kelly e Pedersen
    def paese(p: str) -> tuple[pd.DataFrame, pd.Series]:
        f = pd.read_parquet(io.BytesIO(_scarica(_jkp_url(p, "all_factors"))))
        m = pd.read_parquet(io.BytesIO(_scarica(_jkp_url(p, "mkt"))))
        f["mese"] = _mesi(f["date"])
        m["mese"] = _mesi(m["date"])
        w = f.pivot_table(index="mese", columns="name", values="ret") * 100
        w["mkt"] = m.set_index("mese")["ret"] * 100
        n = f.groupby("name")["n_stocks"].mean()
        return w, n

    blocchi, titoli = [], {}
    usa, titoli["usa"] = paese("usa")
    europei = {p: paese(p) for p in PAESI_EUROPA}
    ita, titoli["ita"] = europei["ita"]
    pannello = pd.concat({p: v[0] for p, v in europei.items()}, names=["paese", "mese"])
    conta = pannello.groupby(level="mese").count()
    europa = pannello.groupby(level="mese").mean().where(conta >= MIN_PAESI_EUROPA)
    titoli["europa"] = pd.concat({p: v[1] for p, v in europei.items()}, axis=1).sum(axis=1)
    for area, w in (("usa", usa), ("europa", europa), ("ita", ita)):
        w = w.dropna(how="all").round(4)
        w.insert(0, "area", area)
        blocchi.append(w.reset_index().assign(mese=lambda d: d["mese"].astype(str)))
    pd.concat(blocchi).to_csv(c / "jkp_fattori.csv.gz", index=False, compression={"method": "gzip", "mtime": 0})

    det = pd.read_excel(io.BytesIO(_scarica(JKP_DETTAGLI)))
    det = det[det["abr_jkp"].notna()].drop_duplicates("abr_jkp")
    clu = pd.read_csv(io.BytesIO(_scarica(JKP_CLUSTER))).set_index("characteristic")["cluster"]
    det["cite"] = det["cite"].fillna(det["abr_jkp"].map(ARTICOLI_MANCANTI))
    det = pd.DataFrame({
        "fattore": det["abr_jkp"], "nome": det["name_new"], "articolo": det["cite"],
        "anno": det["cite"].map(anno_articolo), "campione_originale": det["in-sample period"],
        "gruppo": det["abr_jkp"].map(clu).map(CLUSTER),
    }).set_index("fattore")
    for area, n in titoli.items():
        det[f"titoli_{area}"] = n.reindex(det.index).round(0)
    det.sort_index().to_csv(c / "jkp_dettagli.csv")

    # Kenneth French
    ff = pd.concat({a: _french(a) for a in FRENCH_FILE}, names=["area", "mese"]).reset_index()
    ff["mese"] = ff["mese"].astype(str)
    ff.to_csv(c / "french.csv", index=False)

    fonti = {
        "data_estrazione": date.today().isoformat(),
        "osap": {
            "fonte": "Chen, A. Y. e Zimmermann, T., Open Source Asset Pricing, release 2026.10, "
                     "https://www.openassetpricing.com (copia su Hugging Face OpenSourceAP/CrossSection)",
            "file": [OSAP_RENDIMENTI, OSAP_SEGNALI],
            "nota": "Portafogli long-short 'original paper' (Full Sets OP) delle anomalie con Cat.Signal = Predictor. "
                    "Citare Chen e Zimmermann (2022), Critical Finance Review.",
        },
        "jkp": {
            "fonte": "Jensen, T. I., Kelly, B. e Pedersen, L. H., Global Factor Data, https://jkpfactors.com",
            "file": [_jkp_url("{paese}", "all_factors"), _jkp_url("{paese}", "mkt"), JKP_DETTAGLI, JKP_CLUSTER],
            "paesi_europa": list(PAESI_EUROPA),
            "nota": "Fattori mensili, pesi per capitalizzazione con tetto, in dollari. Licenza CC BY-NC 4.0: citare "
                    "Jensen, Kelly e Pedersen (2023), Journal of Finance.",
        },
        "french": {
            "fonte": "Kenneth R. French, Data Library, https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/",
            "file": [FRENCH_BASE + n + "_CSV.zip" for v in FRENCH_FILE.values() for n in v],
        },
        "file": {f: {"sha256": checksum(c / f), "byte": (c / f).stat().st_size} for f in FILE_DATI},
    }
    (c / "fonti.json").write_text(json.dumps(fonti, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return c
