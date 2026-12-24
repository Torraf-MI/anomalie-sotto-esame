"""Costi di transazione stimati dal turnover.

OSAP non pubblica il turnover dei portafogli, quindi lo si stima dalla regola di costruzione dell'articolo originale,
con valori tipici della letteratura (Novy-Marx e Velikov, 2016; Chen e Velikov, 2023):

* ribilanciamento annuale: circa il 7% di ogni lato sostituito al mese (valore, investimenti, accantonamenti);
* trimestrale o semestrale: 15%;
* mensile, segnali di bilancio, analisti ed eventi: 25%;
* mensile, segnali di prezzo, scambi e opzioni (momentum, volatilità, liquidità): 40%;
* inversione di breve periodo (``STreversal``): 90%.

Il costo mensile di un portafoglio long-short è ``2 lati x 2 operazioni (vendita e acquisto) x turnover x costo per
operazione``. Il costo per operazione è lo 0,50% per i portafogli a pesi uguali (pieni di titoli piccoli) e lo 0,25%
per quelli pesati per capitalizzazione. Sono stime volutamente semplici: per questo il report mostra anche il costo di
pareggio, quello che azzera il rendimento, e la sensibilità al costo.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

TURNOVER_SPECIALI = {"STreversal": 0.90}
TIPI_VELOCI = ("Prezzi", "Scambi", "Opzioni")


def turnover_mensile(segnali: pd.DataFrame) -> pd.Series:
    """Quota di ciascun lato del portafoglio sostituita in un mese (stima dalla regola di costruzione)."""
    rib = segnali["ribilanciamento"].fillna(12)
    veloce = segnali["tipo_dato"].isin(TIPI_VELOCI)
    tau = np.select([rib >= 12, rib >= 3, veloce], [0.07, 0.15, 0.40], default=0.25)
    s = pd.Series(tau, index=segnali.index, name="turnover")
    for k, v in TURNOVER_SPECIALI.items():
        if k in s.index:
            s[k] = v
    return s


def costo_operazione(segnali: pd.DataFrame, costo_pesi_uguali: float = 0.50, costo_capitalizzazione: float = 0.25
                     ) -> pd.Series:
    """Costo per operazione (in %) secondo i pesi del portafoglio originale."""
    return pd.Series(np.where(segnali["pesi"].eq("VW"), costo_capitalizzazione, costo_pesi_uguali),
                     index=segnali.index, name="costo")


def costo_mensile(turnover: pd.Series, costo: pd.Series | float) -> pd.Series:
    """Costo mensile in % del capitale di ciascun lato: 2 lati x 2 operazioni x turnover x costo."""
    return 4 * turnover * costo


def costo_pareggio(media_lorda: pd.Series, turnover: pd.Series) -> pd.Series:
    """Costo per operazione (in %) che azzera il rendimento medio lordo."""
    return (media_lorda / (4 * turnover)).where(media_lorda > 0, 0.0)
