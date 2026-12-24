# Anomalie sotto esame

**La letteratura ha pubblicato centinaia di strategie azionarie che "battono il mercato": il valore, il momentum, la
redditività, gli accantonamenti, le revisioni degli analisti. Quante reggono a una verifica seria? Il progetto prende
212 anomalie pubblicate, ricostruite come negli articoli originali, e le mette alla prova fuori campione, dopo la
pubblicazione, con le correzioni per test multipli, al netto dei costi di transazione e fuori dagli Stati Uniti, in
Europa e in Italia.**

Ogni anomalia nasce da un articolo con una t-statistic sopra 2 su un certo campione. Il problema è noto: i ricercatori
ne provano molte e pubblicano quelle che funzionano, i dati sono sempre gli stessi, e una volta pubblicata un'anomalia
gli investitori la sfruttano. Il progetto usa i rendimenti mensili dei portafogli di Open Source Asset Pricing (Chen e
Zimmermann, Federal Reserve), i 153 fattori globali di Jensen, Kelly e Pedersen per Stati Uniti, 15 paesi europei e
Italia, e i fattori di Kenneth French, e produce un **report HTML interattivo** con dieci grafici.

![212 anomalie pubblicate: quante superano ogni prova](docs/img/imbuto.png)

## Il verdetto in breve

- **Ho messo alla prova 212 strategie pubblicate. Al netto dei costi ne sopravvivono 2.** 186 si replicano nel
  campione dell'articolo (t > 1,96), 159 hanno ancora un rendimento positivo dopo la pubblicazione, 45 restano
  significative con la correzione di Benjamini-Hochberg. Con costi di transazione stimati dal turnover ne restano 2
  (il dividend yield previsto di Litzenberger e Ramaswamy e il volume trend di Haugen e Baker).
- **Dopo la pubblicazione un'anomalia rende in media il 56% in meno** (regressione di McLean e Pontiff, t = −2,6): dal
  8,2% all'anno nel campione dell'articolo al 3,7%. Fuori campione ma prima della pubblicazione il calo è del 26%. Sono
  quasi esattamente i numeri di McLean e Pontiff (2016), −26% e −58%, ritrovati su più del doppio delle anomalie e
  dieci anni di dati in più. Per il 93% delle anomalie la t-statistic dopo la pubblicazione è più bassa.
- **La soglia conta.** Nello stesso campione le anomalie significative sono 186 con t > 1,96, 123 con la soglia t > 3 di
  Harvey, Liu e Zhu, 95 con la correzione di Holm e 11 con lo Sharpe ratio deflazionato di Bailey e López de Prado.
- **I costi decidono quasi tutto.** Il costo per operazione che azzera il rendimento dopo la pubblicazione è, per
  l'anomalia mediana, lo 0,29%. Le anomalie con gli Sharpe più alti sono segnali mensili di prezzo, analisti e opzioni:
  nessuna delle 11 che superano lo Sharpe deflazionato resta significativa al netto, e 9 su 11 rendono meno dello
  0,5% l'anno. Senza costi sopravvivrebbero 45
  anomalie, con lo 0,10% per operazione 31, con lo 0,25% 10.
- **Seguire la letteratura in tempo reale non avrebbe battuto il mercato.** Un portafoglio che dal 1980 detiene a pesi
  uguali tutte le anomalie già pubblicate ha uno Sharpe annuo di 0,96 al lordo contro 0,57 del mercato americano
  (differenza non significativa, p = 0,07) e di 0,00 al netto dei costi (il mercato vince, p = 0,03).
- **In Europa i fattori reggono, in Italia il campione è troppo piccolo.** Dal 1991 i fattori JKP significativi negli
  Stati Uniti sono 37: 31 si ritrovano nella media di 15 paesi europei, 12 in Italia. Ma in Italia, con 100-250 titoli
  per lato, serve un premio di almeno il 6,3% l'anno per riconoscerlo con l'80% di probabilità, contro un premio
  mediano americano del 2,3%: la potenza media dei test è del 24%. Non vedere un effetto in Italia non vuol dire che
  non ci sia.
- **Anche fuori dagli Stati Uniti i fattori rendono meno dopo la pubblicazione**: −1,3 punti l'anno in Europa
  (t = −1,9) e −2,0 in Italia (t = −2,3) per i fattori pubblicati dal 1996.

## Cosa fa

| Area | Contenuto |
|---|---|
| **Dati** | Open Source Asset Pricing, release 2026.10: rendimenti mensili 1926-2025 dei portafogli long-short di 212 anomalie "predictor", costruite come nell'articolo, con autori, anno, campione, t-statistic originale e regola di costruzione. Jensen-Kelly-Pedersen Global Factor Data: 153 fattori e mercato per Stati Uniti, 15 paesi europei e Italia. Fattori di Fama e French per Stati Uniti ed Europa. Copia congelata con checksum SHA-256 |
| **Campione originale** | t classica e di Newey-West, soglia t > 3 di Harvey-Liu-Zhu, Benjamini-Hochberg e Holm sulle 212 anomalie, Sharpe ratio deflazionato con sensibilità al numero di strategie provate |
| **Fuori campione** | Tre periodi per anomalia (campione, fuori campione prima della pubblicazione, dopo); regressione di McLean e Pontiff sul rendimento normalizzato con errori per cluster di mese; profilo per anno dalla pubblicazione; alfa CAPM |
| **Costi** | Turnover stimato dalla regola di ribilanciamento e dal tipo di segnale, costo per operazione per pesi uguali e di capitalizzazione, costo di pareggio, sensibilità da 0 a 1% |
| **Benchmark** | Portafoglio "letteratura in tempo reale" contro il mercato: differenza degli Sharpe con bootstrap a blocchi |
| **Europa e Italia** | 153 fattori dal 1991, Benjamini-Hochberg per area, replica dei fattori americani, potenza dei test ed effetto minimo riconoscibile, decadimento dopo la pubblicazione, confronto con il mercato |
| **Report** | HTML in italiano con 10 grafici interattivi Plotly e tutte le tabelle |

Test statistici, Sharpe deflazionato, regressioni robuste e bootstrap sono scritti da zero su `numpy` e `scipy`.
Grafici `plotly`, report `jinja2`.

## Avvio rapido

```bash
git clone https://github.com/Torraf-MI/anomalie-sotto-esame.git
cd anomalie-sotto-esame
pip install -e ".[png]"

# Report con la copia congelata dei dati (24 dicembre 2026), circa 30 secondi
anomalie-sotto-esame

# Prova veloce
anomalie-sotto-esame --veloce

# Tutte le fonti riscaricate (OSAP, JKP, French)
pip install -e ".[aggiorna]"
anomalie-sotto-esame --aggiorna dati_aggiornati

# Ipotesi da JSON (qui costi dimezzati), con i grafici anche in PNG
anomalie-sotto-esame --config esempi/configurazione.json --grafici output/img --offline
```

Il report viene salvato in `output/report.html`. Un esempio già generato:
[`docs/report_esempio.html`](docs/report_esempio.html).

## Uso come libreria

```python
from anomalie_sotto_esame import Configurazione, analizza, carica, media_t, sharpe_deflazionato

dati = carica()                                   # copia congelata dei dati
media_t(dati.osap["BM"].loc["1993":])             # il valore di Fama e French dopo il 1992: media, t, t di Newey-West

a = analizza(Configurazione(costo_pesi_uguali=0.25), dati)
a.imbuto                                          # quante anomalie superano ogni prova
a.anomalie.query("sopravvive")                    # le sopravvissute, con costo di pareggio
a.decadimento                                     # regressione di McLean e Pontiff
a.sintesi_aree                                    # Stati Uniti, Europa e Italia a confronto
```

Esempio completo in [`examples/esempio.py`](examples/esempio.py).

## Protocollo di valutazione

Scritto prima di guardare i risultati, ed è quello che il codice esegue con le impostazioni predefinite.

1. **Le anomalie.** Le 212 anomalie che Open Source Asset Pricing classifica come "predictor" (evidenza chiara o
   probabile nell'articolo originale), con il portafoglio long-short dell'articolo: stessi quantili, stessi pesi, stesso
   ribilanciamento, segno pubblicato. Un rendimento positivo vuol dire che l'anomalia funziona nella direzione
   dell'articolo.
2. **Tre periodi.** Per ogni anomalia: il campione dichiarato dagli autori, gli anni dopo il campione fino all'anno di
   pubblicazione compreso, e gli anni successivi fino a dicembre 2025.
3. **Nel campione.** t classica (quella degli articoli) contro 1,96 e contro 3; Benjamini-Hochberg al 5% e Holm al 5%
   sulle 212; Sharpe ratio deflazionato con 212 prove e la varianza degli Sharpe osservata, superato se almeno 95%.
4. **Dopo la pubblicazione.** Test unilaterale sul rendimento medio (l'ipotesi è il segno pubblicato), con
   Benjamini-Hochberg al 5% sulle 212. **Un'anomalia sopravvive se lo supera al netto dei costi.**
5. **Costi.** Turnover mensile di ciascun lato: 7% per i segnali ribilanciati ogni anno, 15% trimestrali o semestrali,
   25% mensili di bilancio, analisti ed eventi, 40% mensili di prezzo, scambi e opzioni, 90% per l'inversione di breve.
   Costo mensile = 2 lati × 2 operazioni × turnover × costo per operazione; costo per operazione 0,50% per i
   portafogli a pesi uguali e 0,25% per quelli pesati per capitalizzazione.
6. **Decadimento.** Rendimento mensile diviso per la media nel campione (100 = come nel campione), regredito su
   "fuori campione" e "dopo la pubblicazione" (McLean e Pontiff, 2016), errori per cluster di mese, anomalie con media
   positiva nel campione.
7. **Benchmark.** Il mercato azionario americano (Fama-French, in eccesso sul tasso privo di rischio) contro un
   portafoglio che ogni mese detiene a pesi uguali tutte le anomalie pubblicate negli anni precedenti, dal 1980.
   Differenza degli Sharpe con bootstrap a blocchi di 12 mesi, 2.000 repliche.
8. **Europa e Italia.** I 153 fattori JKP (pesi di capitalizzazione con tetto, in dollari) dal gennaio 1991, con
   almeno 10 anni di dati: t di Newey-West, Benjamini-Hochberg per area, quota dei fattori significativi negli Stati
   Uniti (stesso periodo) che si ritrovano, potenza dei test contro il rendimento americano, decadimento dopo la
   pubblicazione per i fattori pubblicati dal 1996.

## Risultati

### L'imbuto

| Passo | Anomalie | Quota |
|---|---:|---:|
| Pubblicate (Open Source Asset Pricing) | 212 | 100% |
| Replicate nel campione originale (t > 1,96) | 186 | 88% |
| Rendimento ancora positivo dopo la pubblicazione | 159 | 75% |
| Significative dopo la pubblicazione (FDR 5%) | 45 | 21% |
| Significative anche al netto dei costi (FDR 5%) | 2 | 1% |

Guardando un'anomalia per volta, senza correzione per test multipli, le "vive" al netto sarebbero 16.

### La soglia, nello stesso campione

![Soglie e Sharpe deflazionato](docs/img/soglie.png)

| Soglia nel campione originale | Anomalie |
|---|---:|
| t > 1,96 | 186 |
| Benjamini-Hochberg, FDR 5% | 182 |
| t > 3 (Harvey, Liu e Zhu) | 123 |
| Holm, errore familiare 5% | 95 |
| Sharpe deflazionato ≥ 95% | 11 |

Benjamini-Hochberg è indulgente perché le anomalie pubblicate hanno quasi tutte p-value piccolissimi: quelle che non
hanno funzionato non sono mai state pubblicate. Lo Sharpe deflazionato tiene conto della selezione: fra 212 strategie
senza rendimento vero, con la dispersione osservata, il migliore avrebbe uno Sharpe annuo di circa 1,44; con 10.000
prove la soglia sale a 2,0 e le anomalie che la superano scendono a 3.

### Dopo la pubblicazione

![Rendimento per anno dalla pubblicazione](docs/img/decadimento.png)

| Rendimento normalizzato (100 = campione) | Coefficiente | t |
|---|---:|---:|
| Fuori campione, prima della pubblicazione | −26 | −1,0 |
| Dopo la pubblicazione | −56 | −2,6 |

![t-statistic prima e dopo](docs/img/dispersione.png)

| Tipo di segnale | Anomalie | Nel campione, annuo | Dopo, annuo | Calo | Dopo, netto |
|---|---:|---:|---:|---:|---:|
| Bilancio | 99 | 7,0% | 3,3% | 52% | 0,6% |
| Prezzi | 45 | 11,0% | 4,1% | 62% | −2,9% |
| Analisti | 18 | 8,4% | 3,1% | 62% | −1,2% |
| Scambi | 13 | 8,4% | 2,9% | 66% | −3,7% |
| Opzioni | 9 | 11,2% | 4,0% | 64% | −4,5% |

I segnali di bilancio perdono un po' meno e, girando il portafoglio una volta l'anno, costano poco: sono gli unici
che in media restano positivi al netto.

### I costi

![Costi](docs/img/costi.png)

| Costo per operazione (pesi uguali) | Sopravvivono | Rendimento netto medio annuo |
|---|---:|---:|
| 0% | 45 | 3,7% |
| 0,10% | 31 | 2,8% |
| 0,25% | 10 | 1,4% |
| 0,50% (ipotesi di base) | 2 | −0,8% |
| 1,00% | 1 | −5,4% |

### La letteratura contro il mercato

![Portafoglio delle anomalie pubblicate contro il mercato](docs/img/portafoglio.png)

| Dal 1980 | Media annua | Sharpe annuo |
|---|---:|---:|
| Anomalie pubblicate, lordo | 4,8% | 0,96 |
| Anomalie pubblicate, netto | 0,0% | 0,00 |
| Mercato USA, in eccesso | 8,8% | 0,57 |

Il portafoglio long-short non impegna capitale e ha poca volatilità, per questo il confronto è sugli Sharpe: al lordo
le anomalie danno più rendimento per unità di rischio, ma non in modo significativo; al netto non danno nulla. Nel
decennio 2010-2019 il portafoglio netto ha perso l'1,6% l'anno mentre il mercato guadagnava il 13%.

### Europa e Italia

![Fattori in Europa e in Italia contro gli Stati Uniti](docs/img/aree.png)

| Dal 1991 | Fattori | Media annua | FDR 5% | Replicano i 37 significativi in USA | Potenza media | Effetto minimo visibile |
|---|---:|---:|---:|---:|---:|---:|
| Stati Uniti | 153 | 2,2% | 37 | — | 41% | 4,5% |
| Europa (15 paesi) | 153 | 2,1% | 58 | 31 | 52% | 3,2% |
| Italia | 153 | 2,5% | 26 | 12 | 24% | 6,3% |

![Potenza dei test](docs/img/potenza.png)

![Gruppi di fattori](docs/img/gruppi.png)

Momentum, redditività e qualità sono i gruppi più solidi in tutte e tre le aree; dimensione, inversione di breve e leva
bassa non rendono quasi nulla dal 1991. In Italia sono significativi 26 fattori, soprattutto momentum, qualità,
redditività e investimenti.

![Fattori contro mercato](docs/img/mercati.png)

Al lordo dei costi la media dei 153 fattori ha in Italia uno Sharpe di 0,97 contro 0,29 del mercato italiano
(p = 0,007): più che un successo dei fattori è la misura di quanto il mercato italiano abbia reso poco per il rischio
dal 1991. È un risultato lordo, su un mercato dove i costi per i titoli piccoli sono alti.

## Metodologia in breve

- **t di Newey-West** con il ritardo di Newey e West (1994), accanto alla t classica degli articoli.
- **Benjamini-Hochberg** (false discovery rate) e **Holm** (family-wise error rate), su test unilaterali dopo la
  pubblicazione.
- **Sharpe ratio deflazionato** (Bailey e López de Prado, 2014): Sharpe probabilistico, con asimmetria e curtosi,
  rispetto al massimo atteso fra N strategie senza rendimento, `√V[SR] · ((1−γ) Φ⁻¹(1−1/N) + γ Φ⁻¹(1−1/(Ne)))`.
- **McLean e Pontiff (2016)**: rendimento normalizzato sugli indicatori di periodo, OLS con errori per cluster di mese.
- **Costo di pareggio**: rendimento medio lordo / (4 × turnover).
- **Bootstrap a blocchi mobili circolari** di 12 mesi per la differenza degli Sharpe, sugli stessi mesi.
- **Potenza** del test bilaterale al 5% con la volatilità e la lunghezza della serie dell'area; effetto minimo
  riconoscibile con l'80% di potenza, `(z₀,₉₇₅ + z₀,₈) σ / √T`.

## Cosa non funziona

- **I costi sono stimati, non misurati.** OSAP non pubblica le posizioni, quindi il turnover viene dalla regola di
  ribilanciamento e il costo per operazione è fisso nel tempo, mentre gli spread sono scesi molto dopo il 2000. È il
  punto più debole del verdetto: dimezzando i costi le sopravvissute passano da 2 a 10. Per questo il report mostra la
  sensibilità e il costo di pareggio di ogni anomalia, che non dipende dall'ipotesi sul costo.
- **Pesi uguali.** L'87% dei portafogli replica l'articolo con pesi uguali: tanti titoli piccoli e poco liquidi. È
  fedele alla letteratura, non a quello che un gestore può comprare.
- **Il portafoglio "letteratura in tempo reale" è ingenuo**: tiene tutto a pesi uguali, senza scegliere, combinare o
  controllare i costi come farebbe un gestore.
- **Lo Sharpe deflazionato dipende da un numero che non si conosce**, quante strategie sono state davvero provate; 212
  è il minimo, e la varianza degli Sharpe viene dalle anomalie già selezionate.
- **Europa e Italia usano i fattori JKP, non le 212 anomalie**: 153 segnali costruiti in modo uniforme, pesati per
  capitalizzazione, in dollari e al lordo dei costi. La media europea è più diversificata di un paese solo, quindi
  ha t più alte a parità di rendimento.
- **L'anno di pubblicazione è quello della rivista.** Molti articoli circolavano anni prima come working paper: parte
  del calo attribuito alla pubblicazione cade già nel periodo "fuori campione".
- **Sopravvivenza dei dati.** Le anomalie di OSAP sono quelle che la letteratura cita ancora: le anomalie dimenticate
  perché smentite presto non ci sono, e questo rende il quadro, semmai, ottimista.

## Struttura

```
anomalie-sotto-esame/
├── src/anomalie_sotto_esame/
│   ├── dati.py            # copia congelata, checksum, aggiornamento dalle fonti (OSAP, JKP, French)
│   ├── statistica.py      # t, Newey-West, BH, Holm, Sharpe deflazionato, OLS robusti, bootstrap, potenza
│   ├── costi.py           # turnover, costo mensile, costo di pareggio
│   ├── analisi.py         # il protocollo: imbuto, McLean-Pontiff, portafoglio, Europa e Italia
│   ├── report.py          # 10 grafici plotly e contesto del report
│   ├── cli.py             # riga di comando
│   ├── templates/report.html.j2
│   └── dati_pubblici/     # dati congelati e fonti.json
├── tests/                 # 22 test
├── esempi/configurazione.json
├── examples/esempio.py
└── docs/                  # grafici PNG e report di esempio
```

## Test

```bash
pip install -e ".[dev]"
pytest
ruff check src tests
```

I test controllano i checksum dei dati congelati, le dimensioni e la coerenza delle fonti (campioni e anni di
pubblicazione, mercato JKP contro French), la lettura dei file di French, le t classica e di Newey-West, Benjamini-
Hochberg su un esempio noto, Holm più severo di BH, il massimo atteso di Bailey e López de Prado (3,26 con 1.000 prove),
che lo Sharpe deflazionato non premi il rumore puro, alfa e beta su dati simulati, il bootstrap, la potenza, i costi, e
che pipeline, riga di comando e report girino.

## Fonti dei dati

- Andrew Y. Chen e Tom Zimmermann, **Open Source Asset Pricing**, release 2026.10,
  [openassetpricing.com](https://www.openassetpricing.com), file `Portfolios/Full Sets OP/PredictorLSretWide.parquet` e
  `SignalDoc.csv` dal dataset Hugging Face `OpenSourceAP/CrossSection`. Citare Chen e Zimmermann (2022), "Open Source
  Cross-Sectional Asset Pricing", *Critical Finance Review*.
- Theis Ingerslev Jensen, Bryan Kelly e Lasse Heje Pedersen, **Global Factor Data**,
  [jkpfactors.com](https://jkpfactors.com): fattori mensili `all_factors` e `mkt`, pesi `vw_cap`, per Stati Uniti e 15
  paesi europei; dettagli dei fattori dal repository `bkelly-lab/jkp-data` e cluster da `bkelly-lab/ReplicationCrisis`.
  Citare Jensen, Kelly e Pedersen (2023), "Is There a Replication Crisis in Finance?", *Journal of Finance*. **I dati
  JKP sono distribuiti con licenza CC BY-NC 4.0**: l'estratto in `dati_pubblici/` mantiene quella licenza.
- Kenneth R. French, **Data Library**, [mba.tuck.dartmouth.edu](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/):
  5 fattori e momentum per Stati Uniti ed Europa.

Riferimenti: McLean e Pontiff (2016), *Journal of Finance*; Harvey, Liu e Zhu (2016), *Review of Financial Studies*;
Bailey e López de Prado (2014), *Journal of Portfolio Management*; Novy-Marx e Velikov (2016), *Review of Financial
Studies*; Chen e Velikov (2023), *Journal of Financial and Quantitative Analysis*.

Dati estratti il 24 dicembre 2026; file, data e checksum in `src/anomalie_sotto_esame/dati_pubblici/fonti.json`.

Non è un consiglio di investimento.

## Licenza

Codice: MIT. Dati OSAP e French: con citazione delle fonti. Dati JKP: CC BY-NC 4.0. Autore: Francesco Torraco.
