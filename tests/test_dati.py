import pandas as pd

from anomalie_sotto_esame import costi, verifica
from anomalie_sotto_esame.dati import anno_articolo, leggi_french


def test_checksum_copia_congelata():
    assert all(verifica().values())


def test_dimensioni(dati):
    assert dati.osap.shape[1] == 212 and len(dati.segnali) == 212
    assert dati.osap.index.min() == pd.Period("1926-01", "M")
    for area in ("usa", "europa", "ita"):
        assert dati.jkp[area].shape[1] == 153
    assert dati.dettagli["anno"].notna().all()
    assert {"mercato", "hml", "mom", "rf"} <= set(dati.french["europa"].columns)


def test_segnali_coerenti(dati):
    s = dati.segnali
    assert (s["inizio_campione"] <= s["fine_campione"]).all()
    assert (s["fine_campione"] <= s["anno"] + 1).all()


def test_mercato_jkp_coerente_con_french(dati):
    x = pd.concat([dati.mercato["usa"], dati.french["usa"]["mercato"]], axis=1).dropna()
    assert x.corr().iloc[0, 1] > 0.95


def test_leggi_french():
    testo = "Intestazione\n\n,Mkt-RF,SMB\n199001 , 1.5 , -0.2\n199002 ,-99.99, 0.1\n\n Annual\n,Mkt-RF,SMB\n1990,1,2\n"
    df = leggi_french(testo)
    assert len(df) == 2 and df.iloc[0, 0] == 1.5 and pd.isna(df.iloc[1, 0])


def test_anno_articolo():
    assert anno_articolo("Fama and French (1992)") == 1992
    assert pd.isna(anno_articolo(None))


def test_costi(dati):
    tau = costi.turnover_mensile(dati.segnali)
    assert tau["STreversal"] == 0.9 and tau["BM"] == 0.07
    c = costi.costo_mensile(tau, 0.5)
    assert c["BM"] == 4 * 0.07 * 0.5
    be = costi.costo_pareggio(pd.Series({"BM": 0.28}), tau)
    assert be["BM"] == 1.0
