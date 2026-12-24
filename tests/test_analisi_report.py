from anomalie_sotto_esame import build_report
from anomalie_sotto_esame.cli import main
from anomalie_sotto_esame.report import frase_verdetto


def test_imbuto_decrescente(analisi):
    n = analisi.imbuto["anomalie"].tolist()
    assert n[0] == 212 and all(a >= b for a, b in zip(n, n[1:]))


def test_decadimento_mclean_pontiff(analisi):
    d = analisi.decadimento
    assert d.loc["costante", "coef"] == 100 or abs(d.loc["costante", "coef"] - 100) < 1e-6
    assert d.loc["dopo", "coef"] < d.loc["fuori", "coef"] < 0


def test_costi_riducono(analisi):
    s = analisi.sensibilita_costi["sopravvivono"].tolist()
    assert all(a >= b for a, b in zip(s, s[1:]))
    t = analisi.anomalie
    ok = t["media_dopo"].notna()
    assert (t.loc[ok, "media_netta_dopo"] <= t.loc[ok, "media_dopo"] + 1e-12).all()


def test_aree(analisi):
    s = analisi.sintesi_aree
    assert set(s.index) == {"usa", "europa", "ita"}
    assert s.loc["ita", "potenza_media"] < s.loc["usa", "potenza_media"]


def test_report(analisi, tmp_path):
    p = build_report(analisi, tmp_path / "r.html")
    html = p.read_text(encoding="utf-8")
    assert "Cosa non funziona" in html and "plotly" in html
    v = frase_verdetto(analisi)
    assert v["n"] == 212


def test_cli(tmp_path, capsys):
    assert main(["--veloce", "--output", str(tmp_path / "r.html")]) == 0
    assert "anomalie pubblicate" in capsys.readouterr().out
