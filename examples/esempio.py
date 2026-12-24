"""Uso come libreria: le anomalie che reggono dopo la pubblicazione e il costo che le azzera."""

from anomalie_sotto_esame import Configurazione, analizza, build_report, carica, media_t

dati = carica()

# Una sola anomalia: il valore di Fama e French (1992), prima e dopo la pubblicazione
bm = dati.osap["BM"]
print("BM prima del 1992:", media_t(bm.loc[:"1991"]))
print("BM dal 1993:      ", media_t(bm.loc["1993":]))

# Tutto il protocollo, con costi dimezzati rispetto all'ipotesi di base
cfg = Configurazione(costo_pesi_uguali=0.25, costo_capitalizzazione=0.125, repliche=500)
a = analizza(cfg, dati)
print(a.imbuto.to_string(index=False))
vive = a.anomalie[a.anomalie["sopravvive"]]
print(vive[["autori", "anno", "media_dopo", "media_netta_dopo", "costo_pareggio"]])
build_report(a, "output/report_costi_dimezzati.html")
