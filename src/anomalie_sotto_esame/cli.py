"""Riga di comando: quante anomalie azionarie pubblicate sopravvivono fuori campione, dopo i costi e fuori dagli USA.

Esempi::

    anomalie-sotto-esame
    anomalie-sotto-esame --veloce
    anomalie-sotto-esame --aggiorna dati_aggiornati
    anomalie-sotto-esame --config esempi/configurazione.json --grafici docs/img --offline
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .analisi import Configurazione, analizza
from .dati import aggiorna, carica, verifica
from .report import build_report, frase_verdetto, salva_grafici

NOTA = ("Dati pubblici: Open Source Asset Pricing (Chen e Zimmermann), Global Factor Data (Jensen, Kelly e "
        "Pedersen), Kenneth French Data Library. Costi di transazione stimati. Non è un consiglio di investimento.")
CAMPI = ("soglia_t", "soglia_hlz", "q_fdr", "dsr_minimo", "prove_dsr", "costo_pesi_uguali", "costo_capitalizzazione",
         "inizio_portafoglio", "inizio_estero", "mesi_minimi", "blocco", "repliche", "seed")


def carica_config(percorso: str | Path) -> Configurazione:
    d = json.loads(Path(percorso).read_text(encoding="utf-8"))
    cfg = Configurazione()
    for k in CAMPI:
        if k in d:
            setattr(cfg, k, d[k])
    return cfg


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(prog="anomalie-sotto-esame", description=__doc__.splitlines()[0])
    p.add_argument("--config", help="File JSON con le ipotesi (soglie, costi, periodi, bootstrap)")
    p.add_argument("--dati", help="Cartella con i dati (predefinita: la copia congelata inclusa)")
    p.add_argument("--aggiorna", metavar="CARTELLA", help="Riscarica tutte le fonti in CARTELLA (richiede pyarrow)")
    p.add_argument("--output", default="output/report.html", help="Percorso del report HTML")
    p.add_argument("--grafici", help="Cartella dove salvare anche i grafici PNG (richiede kaleido)")
    p.add_argument("--offline", action="store_true", help="Include plotly.js nel report (funziona senza rete)")
    p.add_argument("--veloce", action="store_true", help="Meno repliche bootstrap: utile per provare")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    cfg = carica_config(args.config) if args.config else Configurazione()
    if args.veloce:
        cfg.repliche = 200
    cartella = args.dati
    if args.aggiorna:
        cartella = aggiorna(args.aggiorna)
        print(f"Dati riscaricati dalle fonti in {cartella}")
    elif not cartella and not all(verifica().values()):
        print("Attenzione: i dati inclusi non corrispondono ai checksum di fonti.json")
    a = analizza(cfg, carica(cartella))
    path = build_report(a, args.output, data_note=NOTA, offline=args.offline)
    if args.grafici:
        salva_grafici(a, args.grafici)
    v = frase_verdetto(a)
    print(f"{v['n']} anomalie pubblicate (Stati Uniti)")
    for _, r in a.imbuto.iterrows():
        print(f"  {r['passo']:<52} {r['anomalie']:>4}")
    print(f"Calo dopo la pubblicazione (McLean-Pontiff): {v['calo_dopo']} (t = {v['t_dopo']})")
    print(f"Costo per operazione di pareggio, anomalia mediana: {v['pareggio']}")
    print(f"Sopravvivono con costi dimezzati: {v['sen_025']}; senza costi: {v['sen_0']}")
    print(f"Anomalie pubblicate contro mercato, Sharpe annuo: lordo {v['sr_lordo']}, netto {v['sr_netto']}, "
          f"mercato {v['sr_mercato']}")
    print(f"Fattori significativi negli USA dal {v['inizio_estero']} che si ritrovano: Europa {v['eu_rep']} su "
          f"{v['su_usa']}, Italia {v['it_rep']} su {v['su_usa']} (potenza media in Italia {v['it_potenza']})")
    print(f"\nReport salvato in {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
