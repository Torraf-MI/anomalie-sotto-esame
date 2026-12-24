"""Grafici interattivi (plotly) e report HTML: quante anomalie pubblicate sopravvivono a una verifica seria."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from jinja2 import Environment, PackageLoader, select_autoescape
from plotly.offline import get_plotlyjs, get_plotlyjs_version
from plotly.subplots import make_subplots

from .analisi import Analisi
from .dati import AREE

BLU, ARANCIO, ACQUA, ROSSO = "#2a78d6", "#eb6834", "#1baf7a", "#e34948"
VIOLA, GRIGIO, GIALLO = "#8a5cd1", "#8c8b86", "#e8a317"
TESTO, TESTO_SECONDARIO, GRIGLIA = "#222222", "#52514e", "#e6e5e1"
PLOTLY_CDN = f"https://cdn.plot.ly/plotly-{get_plotlyjs_version()}.min.js"
COLORI_AREE = {"usa": BLU, "europa": ACQUA, "ita": ARANCIO}
COLORI_TIPI = {"Bilancio": BLU, "Prezzi": ARANCIO, "Analisti": VIOLA, "Scambi": ACQUA, "Opzioni": ROSSO,
               "Eventi": GIALLO, "Fondi (13F)": "#5b8c2a", "Altro": GRIGIO}


def _num(x: float, dec: int = 0, segno: bool = False) -> str:
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "n.d."
    s = f"{x:+,.{dec}f}" if segno else f"{x:,.{dec}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".").replace("-", "−")


def _pct(x: float, dec: int = 0, segno: bool = False) -> str:
    """Una quota (0,25) come percentuale (25%)."""
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "n.d."
    return _num(100 * x, dec, segno) + "%"


def _pp(x: float, dec: int = 1, segno: bool = False) -> str:
    """Un valore già in punti percentuali (2,5) con il simbolo %."""
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "n.d."
    return _num(x, dec, segno) + "%"


def _p(x: float) -> str:
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "n.d."
    return "<0,001" if x < 0.001 else _num(x, 3)


def _layout(fig: go.Figure, titolo: str, altezza: int = 440) -> go.Figure:
    fig.update_layout(
        title={"text": titolo, "x": 0, "font": {"size": 15, "color": TESTO}},
        height=altezza, template="plotly_white",
        font={"family": "Segoe UI, Helvetica, Arial, sans-serif", "size": 12, "color": TESTO_SECONDARIO},
        margin={"l": 70, "r": 20, "t": 70, "b": 55}, separators=",.",
        hoverlabel={"bgcolor": "white", "font_color": TESTO}, legend={"orientation": "h", "y": -0.17, "x": 0},
    )
    fig.update_xaxes(gridcolor=GRIGLIA, zeroline=False)
    fig.update_yaxes(gridcolor=GRIGLIA, zerolinecolor="#bdbcb6")
    return fig


# ---------------------------------------------------------------------------------------------------------------
# Grafici
# ---------------------------------------------------------------------------------------------------------------

def grafico_imbuto(a: Analisi) -> go.Figure:
    im = a.imbuto
    colori = [GRIGIO, BLU, BLU, ARANCIO, ROSSO]
    fig = go.Figure(go.Bar(
        y=im["passo"][::-1], x=im["anomalie"][::-1], orientation="h", marker_color=colori[::-1],
        text=[f"<b>{n}</b>  ({_pct(q)})" for n, q in zip(im["anomalie"][::-1], im["quota"][::-1])],
        textposition="outside", cliponaxis=False, hovertemplate="%{y}: %{x}<extra></extra>"))
    fig.update_xaxes(title="Anomalie", range=[0, im["anomalie"].max() * 1.22])
    _layout(fig, "212 anomalie pubblicate: quante superano ogni prova", 420)
    fig.update_layout(margin={"l": 330}, showlegend=False)
    return fig


def grafico_soglie(a: Analisi) -> go.Figure:
    fig = make_subplots(rows=1, cols=2, column_widths=[0.55, 0.45], horizontal_spacing=0.14,
                        subplot_titles=("Nel campione originale, soglie sempre più severe",
                                        "Sharpe deflazionato e strategie provate"))
    s = a.soglie
    fig.add_bar(y=s["soglia"][::-1], x=s["anomalie"][::-1], orientation="h", marker_color=BLU,
                text=s["anomalie"][::-1], textposition="outside", cliponaxis=False, showlegend=False,
                hovertemplate="%{y}: %{x}<extra></extra>", row=1, col=1)
    d = a.dsr_prove
    fig.add_scatter(x=d["prove"], y=d["superano"], mode="lines+markers+text", text=d["superano"],
                    textposition="top center", line={"color": ROSSO, "width": 2.5}, showlegend=False,
                    customdata=d["soglia_sharpe_annuo"],
                    hovertemplate="%{x} prove: %{y} anomalie superano<br>soglia Sharpe annuo %{customdata:.2f}"
                                  "<extra></extra>", row=1, col=2)
    fig.update_xaxes(title="Anomalie", range=[0, 230], row=1, col=1)
    fig.update_xaxes(title="Strategie provate (scala log)", type="log", tickvals=list(d["prove"]),
                     ticktext=[_num(v) for v in d["prove"]], row=1, col=2)
    fig.update_yaxes(title="Superano il DSR al 95%", rangemode="tozero", row=1, col=2)
    _layout(fig, "La soglia conta: da 186 a 11 anomalie significative nello stesso campione", 430)
    fig.update_layout(margin={"l": 240})
    return fig


def grafico_decadimento(a: Analisi) -> go.Figure:
    e = a.eventi
    dec = a.decadimento
    fig = go.Figure()
    fig.add_vrect(x0=0.5, x1=e.index.max() + 0.5, fillcolor="rgba(227,73,72,0.06)", line_width=0)
    fig.add_bar(x=e.index, y=e["media"], marker_color="rgba(42,120,214,0.35)", name="Media dell'anno",
                error_y={"type": "data", "array": 1.96 * e["se"], "color": "rgba(82,81,78,0.35)", "thickness": 1},
                hovertemplate="Anno %{x}: %{y:.0f}<extra></extra>")
    fig.add_scatter(x=e.index, y=e["tendenza"], mode="lines", line={"color": BLU, "width": 3},
                    name="Media mobile a 3 anni")
    fig.add_hline(y=100, line={"dash": "dot", "color": GRIGIO})
    for liv, nome, col in ((100 + dec.loc["dopo", "coef"], "Dopo la pubblicazione", ROSSO),):
        fig.add_hline(y=liv, line={"dash": "dash", "color": col},
                      annotation_text=f"{nome}: {_num(liv)} (McLean-Pontiff)", annotation_position="bottom right")
    fig.add_annotation(x=0.01, y=0.98, xref="paper", yref="paper", xanchor="left", showarrow=False,
                       text="100 = rendimento medio nel campione dell'articolo · area rossa: dopo la pubblicazione",
                       font={"size": 11})
    fig.update_xaxes(title="Anni dalla pubblicazione dell'articolo")
    fig.update_yaxes(title="Rendimento, in % di quello del campione")
    _layout(fig, "Dopo la pubblicazione le anomalie rendono circa la metà", 440)
    return fig


def grafico_dispersione(a: Analisi) -> go.Figure:
    t = a.anomalie
    fig = go.Figure()
    for tipo, g in t.groupby("tipo_dato"):
        fig.add_scatter(
            x=g["t_campione"], y=g["t_dopo"], mode="markers", name=tipo,
            marker={"color": COLORI_TIPI.get(tipo, GRIGIO), "size": 8, "opacity": 0.75,
                    "line": {"width": np.where(g["sopravvive"], 2, 0), "color": TESTO}},
            text=g.index + " · " + g["autori"].astype(str) + " (" + g["anno"].astype(int).astype(str) + ")",
            customdata=np.c_[g["t_netto_dopo"]],
            hovertemplate="%{text}<br>t nel campione %{x:.1f} · t dopo %{y:.1f} · t netto %{customdata[0]:.1f}"
                          "<extra></extra>")
    m = max(t["t_campione"].max(), t["t_dopo"].max()) + 1
    fig.add_scatter(x=[0, m], y=[0, m], mode="lines", line={"dash": "dot", "color": GRIGIO}, name="Stessa t")
    for y, testo in ((1.96, "t = 1,96"),):
        fig.add_hline(y=y, line={"dash": "dash", "color": ROSSO}, annotation_text=testo)
    fig.add_vline(x=1.96, line={"dash": "dash", "color": ROSSO})
    fig.update_xaxes(title="t-statistic nel campione originale")
    fig.update_yaxes(title="t-statistic dopo la pubblicazione (lordo)")
    _layout(fig, "Le t-statistic dopo la pubblicazione sono più basse quasi per tutte", 500)
    return fig


def grafico_costi(a: Analisi) -> go.Figure:
    fig = make_subplots(rows=1, cols=2, horizontal_spacing=0.12,
                        subplot_titles=("Sopravvivono dopo la pubblicazione, al variare del costo",
                                        "Costo per operazione che azzera il rendimento"))
    s = a.sensibilita_costi
    fig.add_scatter(x=s["costo"], y=s["sopravvivono"], mode="lines+markers+text", text=s["sopravvivono"],
                    textposition="top right", line={"color": ROSSO, "width": 2.5}, showlegend=False,
                    hovertemplate="Costo %{x:.2f}%: %{y} anomalie<extra></extra>", row=1, col=1)
    fig.add_vline(x=a.cfg.costo_pesi_uguali, line={"dash": "dot", "color": GRIGIO}, row=1, col=1)
    t = a.anomalie
    be = t["costo_pareggio"].clip(upper=2)
    fig.add_histogram(x=be, xbins={"start": 0, "end": 2.05, "size": 0.1}, marker_color=BLU, showlegend=False,
                      hovertemplate="%{x}%: %{y} anomalie<extra></extra>", row=1, col=2)
    fig.add_vline(x=float(t["costo_pareggio"].median()), line={"dash": "dash", "color": ROSSO}, row=1, col=2,
                  annotation_text=f"mediana {_pp(t['costo_pareggio'].median(), 2)}")
    fig.update_xaxes(title="Costo per operazione, % (pesi uguali)", row=1, col=1)
    fig.update_yaxes(title="Anomalie (FDR 5%)", row=1, col=1)
    fig.update_xaxes(title="Costo di pareggio, % (troncato a 2%)", row=1, col=2)
    fig.update_yaxes(title="Anomalie", row=1, col=2)
    _layout(fig, "I costi decidono quasi tutto", 430)
    return fig


def grafico_portafoglio(a: Analisi) -> go.Figure:
    p = a.portafoglio
    x = p.index.to_timestamp()
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.68, 0.32], vertical_spacing=0.06)
    for col, nome, colore in (("mercato", "Mercato azionario USA (in eccesso)", GRIGIO),
                              ("lordo", "Tutte le anomalie già pubblicate, lordo", BLU),
                              ("netto", "Tutte le anomalie già pubblicate, netto dei costi", ROSSO)):
        fig.add_scatter(x=x, y=(1 + p[col] / 100).cumprod(), name=nome, line={"color": colore, "width": 2.2},
                        hovertemplate="%{x|%m/%Y}: %{y:.2f}<extra>" + nome + "</extra>", row=1, col=1)
    fig.add_scatter(x=x, y=p["n"], name="Anomalie nel portafoglio", line={"color": VIOLA, "width": 1.8},
                    fill="tozeroy", fillcolor="rgba(138,92,209,0.12)", row=2, col=1)
    fig.update_yaxes(type="log", title="Valore di 1 investito nel 1980", tickvals=[0.5, 1, 2, 5, 10, 20, 50],
                     ticktext=["0,5", "1", "2", "5", "10", "20", "50"], row=1, col=1)
    fig.update_yaxes(title="Anomalie", row=2, col=1)
    _layout(fig, "Seguire la letteratura in tempo reale: al lordo meno rischio del mercato, al netto nessun guadagno",
            560)
    return fig


def grafico_aree(a: Analisi) -> go.Figure:
    g = a.globale
    usa = g[g["area"] == "usa"].set_index("fattore")
    fig = make_subplots(rows=1, cols=2, shared_yaxes=False, horizontal_spacing=0.09,
                        subplot_titles=("Europa (15 paesi) contro Stati Uniti", "Italia contro Stati Uniti"))
    for i, area in enumerate(("europa", "ita"), start=1):
        x = g[g["area"] == area].set_index("fattore").join(usa[["t_nw"]], rsuffix="_usa")
        fig.add_scatter(x=x["t_nw_usa"], y=x["t_nw"], mode="markers", name=AREE[area],
                        marker={"color": COLORI_AREE[area], "size": 7, "opacity": 0.75},
                        text=x.index + " · " + x["gruppo"].astype(str),
                        hovertemplate="%{text}<br>t USA %{x:.1f} · t " + AREE[area] + " %{y:.1f}<extra></extra>",
                        row=1, col=i)
        fig.add_hline(y=1.96, line={"dash": "dash", "color": ROSSO}, row=1, col=i)
        fig.add_vline(x=1.96, line={"dash": "dash", "color": ROSSO}, row=1, col=i)
        fig.update_xaxes(title="t-statistic negli Stati Uniti", row=1, col=i)
    fig.update_yaxes(title="t-statistic nell'area", row=1, col=1)
    inizio = a.cfg.inizio_estero[:4]
    _layout(fig, f"153 fattori dal {inizio}: in Europa reggono, in Italia il campione è troppo piccolo", 470)
    return fig


def grafico_gruppi(a: Analisi) -> go.Figure:
    gr = a.gruppi.pivot(index="gruppo", columns="area", values="media")[list(AREE)]
    q = a.gruppi.pivot(index="gruppo", columns="area", values="quota_bh")[list(AREE)]
    ordine = gr["usa"].sort_values().index
    gr, q = gr.loc[ordine], q.loc[ordine]
    testo = [[f"{_pp(v, 1)}<br>{_pct(s)} sig." for v, s in zip(rv, rs)] for rv, rs in zip(gr.values, q.values)]
    fig = go.Figure(go.Heatmap(
        z=gr.values, x=[AREE[c] for c in gr.columns], y=list(gr.index), text=testo, texttemplate="%{text}",
        colorscale=[[0, ROSSO], [0.5, "#ffffff"], [1, BLU]], zmid=0, colorbar={"title": "% annuo"},
        hovertemplate="%{y}, %{x}: %{z:.1f}% annuo<extra></extra>"))
    _layout(fig, "Rendimento medio annuo per gruppo di fattori e quota significativa (FDR 5%)", 540)
    fig.update_layout(margin={"l": 170})
    return fig


def grafico_potenza(a: Analisi) -> go.Figure:
    g = a.globale
    usa = g[g["area"] == "usa"].set_index("fattore")["media"] * 12
    fig = go.Figure()
    for area in ("ita", "europa"):
        x = g[g["area"] == area].set_index("fattore")
        fig.add_scatter(x=usa.reindex(x.index), y=x["effetto_minimo"] * 12, mode="markers", name=AREE[area],
                        marker={"color": COLORI_AREE[area], "size": 7, "opacity": 0.75}, text=x.index,
                        hovertemplate="%{text}<br>media USA %{x:.1f}% · effetto minimo visibile %{y:.1f}%"
                                      "<extra></extra>")
    m = float(usa.max()) + 0.5
    fig.add_scatter(x=[0, m], y=[0, m], mode="lines", line={"dash": "dot", "color": GRIGIO},
                    name="Sopra la linea: invisibile anche se vero")
    fig.update_xaxes(title="Rendimento medio annuo negli Stati Uniti, stesso periodo (%)")
    fig.update_yaxes(title="Effetto minimo riconoscibile (80% di potenza), % annuo")
    _layout(fig, "In Italia molti effetti non si vedrebbero anche se fossero veri", 470)
    return fig


def grafico_mercati(a: Analisi) -> go.Figure:
    m = a.mercati
    fig = go.Figure()
    x = [AREE[k] for k in m.index]
    fig.add_bar(x=x, y=m["sharpe_b"], name="Mercato (in eccesso)", marker_color=GRIGIO,
                text=[_num(v, 2) for v in m["sharpe_b"]], textposition="outside")
    fig.add_bar(x=x, y=m["sharpe_a"], name="Tutti i 153 fattori a pesi uguali (lordo)",
                marker_color=[COLORI_AREE[k] for k in m.index],
                text=[_num(v, 2) for v in m["sharpe_a"]], textposition="outside")
    fig.update_yaxes(title="Sharpe ratio annuo")
    _layout(fig, f"Fattori contro mercato dal {a.cfg.inizio_estero[:4]}, lordo dei costi", 420)
    fig.update_layout(barmode="group")
    return fig


def _grafici(a: Analisi) -> dict[str, go.Figure]:
    return {"imbuto": grafico_imbuto(a), "soglie": grafico_soglie(a), "decadimento": grafico_decadimento(a),
            "dispersione": grafico_dispersione(a), "costi": grafico_costi(a), "portafoglio": grafico_portafoglio(a),
            "aree": grafico_aree(a), "gruppi": grafico_gruppi(a), "potenza": grafico_potenza(a),
            "mercati": grafico_mercati(a)}


def salva_grafici(a: Analisi, cartella: str | Path) -> list[Path]:
    """Salva i grafici in PNG (richiede kaleido)."""
    out = Path(cartella)
    out.mkdir(parents=True, exist_ok=True)
    percorsi = []
    for nome, fig in _grafici(a).items():
        p = out / f"{nome}.png"
        fig.write_image(p, width=1100, height=fig.layout.height or 440, scale=2)
        percorsi.append(p)
    return percorsi


# ---------------------------------------------------------------------------------------------------------------
# Contesto del modello HTML
# ---------------------------------------------------------------------------------------------------------------

def frase_verdetto(a: Analisi) -> dict:
    """I numeri chiave del verdetto, già formattati."""
    t, im, dec = a.anomalie, a.imbuto.set_index("passo")["anomalie"], a.decadimento
    c = a.confronto_portafoglio
    g = a.globale
    s, sen = a.sintesi_aree, a.sensibilita_costi.set_index("costo")["sopravvivono"]
    return {
        "n": len(t), "replicate": int(t["replica"].sum()), "hlz": int(t["hlz"].sum()),
        "dsr": int(t["dsr_ok"].sum()), "bh_dopo": int(im.iloc[3]), "positive_dopo": int(im.iloc[2]),
        "sopravvivono": int(t["sopravvive"].sum()), "sig_netto_semplice": int(t["sig_netto"].sum()),
        "sopravvissute": ", ".join(f"{k} ({t.loc[k, 'autori']}, {int(t.loc[k, 'anno'])})"
                                   for k in t.index[t["sopravvive"]]),
        "calo_fuori": _pct(-dec.loc["fuori", "coef"] / 100), "calo_dopo": _pct(-dec.loc["dopo", "coef"] / 100),
        "t_dopo": _num(dec.loc["dopo", "t"], 1), "p_dopo": _p(dec.loc["dopo", "p"]),
        "media_campione": _pp(t["media_campione"].mean() * 12), "media_dopo": _pp(t["media_dopo"].mean() * 12),
        "media_netta": _pp(t["media_netta_dopo"].mean() * 12),
        "pareggio": _pp(t["costo_pareggio"].median(), 2),
        "sen_0": int(sen.get(0.0, 0)), "sen_010": int(sen.get(0.10, 0)), "sen_025": int(sen.get(0.25, 0)),
        "port_lordo": _pp(c["lordo"].media * 12), "port_netto": _pp(c["netto"].media * 12, 1),
        "port_mercato": _pp(c["mercato"].media * 12),
        "sr_lordo": _num(c["sharpe_lordo_vs_mercato"]["sharpe_a"], 2),
        "sr_netto": _num(c["sharpe_netto_vs_mercato"]["sharpe_a"], 2),
        "sr_mercato": _num(c["sharpe_lordo_vs_mercato"]["sharpe_b"], 2),
        "p_sr_lordo": _p(c["sharpe_lordo_vs_mercato"]["p"]), "p_sr_netto": _p(c["sharpe_netto_vs_mercato"]["p"]),
        "usa_bh": int(s.loc["usa", "sig_bh"]), "eu_bh": int(s.loc["europa", "sig_bh"]),
        "it_bh": int(s.loc["ita", "sig_bh"]), "su_usa": int(s.loc["usa", "su_usa"]),
        "eu_rep": int(s.loc["europa", "replicano_usa"]), "it_rep": int(s.loc["ita", "replicano_usa"]),
        "it_potenza": _pct(s.loc["ita", "potenza_media"]), "eu_potenza": _pct(s.loc["europa", "potenza_media"]),
        "usa_potenza": _pct(s.loc["usa", "potenza_media"]),
        "corr_eu": _num(s.loc["europa", "correlazione_t_usa"], 2),
        "corr_it": _num(s.loc["ita", "correlazione_t_usa"], 2),
        "inizio_estero": a.cfg.inizio_estero[:4],
        "mde_it": _pp(g.loc[g["area"] == "ita", "effetto_minimo"].median() * 12, 1),
        "mde_eu": _pp(g.loc[g["area"] == "europa", "effetto_minimo"].median() * 12, 1),
        "mde_usa": _pp(g.loc[g["area"] == "usa", "effetto_minimo"].median() * 12, 1),
        "media_usa_fattori": _pp(g.loc[g["area"] == "usa", "media"].median() * 12, 1),
    }


def _tabella_anomalie(t: pd.DataFrame, maschera: pd.Series, ordina: str) -> list[dict]:
    out = []
    for k, r in t[maschera].sort_values(ordina, ascending=False).iterrows():
        out.append({
            "segnale": k, "articolo": f"{r['autori']} ({int(r['anno'])})", "descrizione": r["descrizione"],
            "tipo": r["tipo_dato"], "pesi": r["pesi"], "t_campione": _num(r["t_campione"], 1),
            "media_campione": _pp(r["media_campione"] * 12), "t_dopo": _num(r["t_dopo"], 1),
            "media_dopo": _pp(r["media_dopo"] * 12), "netto": _pp(r["media_netta_dopo"] * 12),
            "t_netto": _num(r["t_netto_dopo"], 1), "turnover": _pct(r["turnover"]),
            "pareggio": _pp(r["costo_pareggio"], 2), "dsr": _pct(r["dsr"], 0),
        })
    return out


def contesto(a: Analisi) -> dict:
    t, d = a.anomalie, a.dati
    v = frase_verdetto(a)
    kpi = [
        ("Anomalie pubblicate", str(v["n"]), "Open Source Asset Pricing, Stati Uniti, 1926-2025"),
        ("Sopravvivono, al netto dei costi", str(v["sopravvivono"]),
         f"dopo la pubblicazione, FDR 5%; {v['sen_025']} con costi dimezzati"),
        ("Calo dopo la pubblicazione", v["calo_dopo"], f"McLean-Pontiff, t = {v['t_dopo']}"),
        ("Costo di pareggio mediano", v["pareggio"], "per operazione: oltre, il rendimento sparisce"),
        ("Replicano in Europa", f"{v['eu_rep']} su {v['su_usa']}", f"fattori significativi in USA dal "
                                                                   f"{v['inizio_estero']}"),
        ("Replicano in Italia", f"{v['it_rep']} su {v['su_usa']}", f"potenza media dei test {v['it_potenza']}"),
    ]
    dec = a.decadimento
    decadimento = [{"voce": n, "coef": _num(dec.loc[k, "coef"], 1, k != "costante"), "se": _num(dec.loc[k, "se"], 1),
                    "t": _num(dec.loc[k, "t"], 2), "p": _p(dec.loc[k, "p"])}
                   for k, n in (("costante", "Campione originale (= 100)"),
                                ("fuori", "Fuori campione, prima della pubblicazione"),
                                ("dopo", "Dopo la pubblicazione"))]
    per_tipo = [{"tipo": k, "n": int(r["anomalie"]), "campione": _pp(r["media_campione"]),
                 "dopo": _pp(r["media_dopo"]), "calo": _pct(r["calo"]), "netto": _pp(r["media_netta_dopo"]),
                 "sopr": int(r["sopravvivono"])} for k, r in a.per_tipo.iterrows()]
    c = a.confronto_portafoglio
    port = []
    for k, nome in (("lordo", "Anomalie pubblicate, lordo"), ("netto", "Anomalie pubblicate, netto"),
                    ("mercato", "Mercato USA (in eccesso)")):
        m = c[k]
        port.append({"nome": nome, "media": _pp(m.media * 12), "t": _num(m.t_nw, 2),
                     "sharpe": _num(m.sharpe * np.sqrt(12), 2)})
    decenni = [{"decennio": f"{int(i)}-{int(i) + 9}", **{k: _pp(r[k]) for k in ("lordo", "netto", "mercato")}}
               for i, r in c["decenni"].iterrows()]
    sint = []
    for area, r in a.sintesi_aree.iterrows():
        sint.append({"area": AREE[area], "fattori": int(r["fattori"]), "media": _pp(r["media_annua"]),
                     "positivi": int(r["positivi"]), "sig": int(r["sig_t196"]), "bh": int(r["sig_bh"]),
                     "rep": f"{int(r['replicano_usa'])} su {int(r['su_usa'])}" if area != "usa" else "—",
                     "potenza": _pct(r["potenza_media"]), "corr": _num(r["correlazione_t_usa"], 2)})
    dec_aree = [{"area": AREE[k], "fattori": int(r["fattori"]), "prima": _pp(r["media_prima"]),
                 "var": _pp(r["variazione_dopo"], 1, True), "t": _num(r["t"], 2)}
                for k, r in a.decadimento_aree.iterrows()]
    mercati = [{"area": AREE[k], "fattori": _pp(r["media_fattori"]), "t": _num(r["t_fattori"], 1),
                "mercato": _pp(r["media_mercato"]), "sr_f": _num(r["sharpe_a"], 2), "sr_m": _num(r["sharpe_b"], 2),
                "diff": _num(r["differenza"], 2, True), "ic": f"{_num(r['ic_basso'], 2)} / {_num(r['ic_alto'], 2)}",
                "p": _p(r["p"])} for k, r in a.mercati.iterrows()]
    sens = [{"costo": _pp(r["costo"], 2), "n": int(r["sopravvivono"]), "media": _pp(r["media_netta"])}
            for _, r in a.sensibilita_costi.iterrows()]
    controlli = [{"area": AREE[k[0]], "coppia": k[1], "corr": _num(v_, 2)} for k, v_ in a.controlli.items()]
    migliori_dopo = _tabella_anomalie(t, t["bh_dopo"], "t_dopo")
    imbuto = [{"passo": r["passo"], "n": int(r["anomalie"]), "quota": _pct(r["quota"])} for _, r in a.imbuto.iterrows()]
    soglie = [{"soglia": r["soglia"], "n": int(r["anomalie"])} for _, r in a.soglie.iterrows()]
    dsr = [{"prove": _num(r["prove"]), "soglia": _num(r["soglia_sharpe_annuo"], 2), "n": int(r["superano"])}
           for _, r in a.dsr_prove.iterrows()]
    italia = a.globale[(a.globale["area"] == "ita") & a.globale["bh"]].sort_values("t_nw", ascending=False)
    italia = [{"fattore": r["fattore"], "nome": r["nome"], "gruppo": r["gruppo"], "media": _pp(r["media"] * 12),
               "t": _num(r["t_nw"], 1)} for _, r in italia.iterrows()]
    return {
        "v": v, "kpi": kpi, "cfg": a.cfg, "costo_ew": _pp(a.cfg.costo_pesi_uguali, 2),
        "costo_vw": _pp(a.cfg.costo_capitalizzazione, 2), "oggi": date.today().strftime("%d/%m/%Y"),
        "ultimo_mese": str(d.osap.index.max()), "decadimento": decadimento,
        "oss_mp": _num(dec.attrs.get("osservazioni", 0)), "anomalie_mp": dec.attrs.get("anomalie", 0),
        "per_tipo": per_tipo, "portafoglio": port, "decenni": decenni, "sintesi_aree": sint,
        "dec_aree": dec_aree, "mercati": mercati, "sensibilita": sens, "controlli": controlli,
        "migliori_dopo": migliori_dopo, "sopravvissute": _tabella_anomalie(t, t["sopravvive"], "t_netto_dopo"),
        "dsr_ok": _tabella_anomalie(t, t["dsr_ok"], "dsr"), "imbuto": imbuto, "soglie": soglie, "dsr": dsr,
        "italia": italia, "n_fattori": a.sintesi_aree.loc["usa", "fattori"],
        "alfa_netto": _pp(c["alfa_netto"][0] * 12, 1), "t_alfa_netto": _num(c["alfa_netto"][1], 2),
    }


def build_report(a: Analisi, output: str | Path, data_note: str = "", offline: bool = False) -> Path:
    env = Environment(loader=PackageLoader("anomalie_sotto_esame", "templates"),
                      autoescape=select_autoescape(["html"]))
    grafici = {k: f.to_html(full_html=False, include_plotlyjs=False, config={"displaylogo": False})
               for k, f in _grafici(a).items()}
    html = env.get_template("report.html.j2").render(
        **contesto(a), grafici=grafici, data_note=data_note,
        plotly_inline=get_plotlyjs() if offline else None, plotly_cdn=PLOTLY_CDN)
    p = Path(output)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(html, encoding="utf-8")
    return p
