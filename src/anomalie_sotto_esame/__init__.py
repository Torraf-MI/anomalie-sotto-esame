"""Anomalie sotto esame: quante strategie azionarie pubblicate sopravvivono fuori campione, dopo i costi, in Europa e
in Italia."""

from .analisi import Analisi, Configurazione, analizza
from .costi import costo_mensile, costo_pareggio, turnover_mensile
from .dati import Dati, aggiorna, carica, verifica
from .report import build_report, salva_grafici
from .statistica import (
    alfa_capm,
    benjamini_hochberg,
    differenza_sharpe,
    effetto_minimo,
    holm,
    media_t,
    sharpe_deflazionato,
)

__version__ = "0.1.0"
__all__ = [
    "Analisi", "Configurazione", "Dati", "aggiorna", "alfa_capm", "analizza", "benjamini_hochberg", "build_report",
    "carica", "costo_mensile", "costo_pareggio", "differenza_sharpe", "effetto_minimo", "holm", "media_t",
    "salva_grafici", "sharpe_deflazionato", "turnover_mensile", "verifica",
]
