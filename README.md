# HelpDesk AI

Assistente virtuale per il **supporto IT di primo livello** negli uffici aperti al pubblico (sportelli di banche, uffici postali, agenzie). L'impiegato descrive il problema in italiano, l'assistente lo guida con le istruzioni dei manuali ufficiali dei dispositivi e, se il problema non si risolve, apre un ticket già compilato per il tecnico.

![L'app HelpDesk AI](docs/app.png)

## Il problema

Allo sportello un problema a una periferica, anche semplice, può bloccare il servizio ai clienti in attesa del tecnico. Molte richieste all'help desk sono ricorrenti e risolvibili con indicazioni chiare; altre arrivano descritte in modo incompleto e il tecnico deve fare altre domande prima di intervenire.

## Cosa fa

- **Capisce la richiesta** scritta in italiano, anche breve o imprecisa ("il pos da errore").
- **Chiede solo quello che manca**: il dispositivo, se la richiesta è ambigua, e la marca della stampante di rete, attraverso dei pulsanti; al massimo una domanda sui dettagli.
- **Risponde con istruzioni passo passo** tratte dai manuali dei produttori e dagli articoli di supporto Microsoft, citando le fonti con il link al documento e la pagina.
- **Evita i passi rischiosi**: le sue istruzioni vietano le operazioni da amministratore e le azioni che riducono la sicurezza, anche quando compaiono nella documentazione.
- **Apre il ticket** quando il problema non si risolve o serve un tecnico: titolo, descrizione, categoria, note tecniche e documentazione trovata, così il tecnico non deve ricominciare da capo.

Dispositivi coperti: computer Windows, stampante di sportello, stampante di rete (Kyocera, Epson, Lexmark),
stampante di etichette, POS, pad di firma, monitor, selezionatrice di banconote.

## Come funziona

```
richiesta in italiano
  -> analisi (LLM): traduzione in inglese, dispositivo, marca, categoria, codice di errore
  -> dispositivo non chiaro?            l'app lo chiede (pulsanti, con "Altro dispositivo" -> ticket)
  -> stampante di rete senza marca?     l'app chiede la marca
  -> ricerca nei manuali (ChromaDB):    traduzione + passaggio ipotetico (HyDE), filtro per dispositivo e marca
  -> risposta (LLM) con le fonti:
       istruzioni            -> "Risolto" / "Non risolto" -> ticket se non risolto
       domanda sui dettagli  -> nuova ricerca e nuova risposta (una volta sola)
       inoltro / non trovata -> ticket per il supporto tecnico
```

Il progetto è costruito in quattro passi, ognuno documentato in un notebook:

| Passo | Notebook | Contenuto |
|---|---|---|
| Dati | 01, 02 | analisi esplorativa di 47.837 ticket IT, pulizia, divisione per gruppi di quasi-duplicati, primo modello |
| Modelli | 03, 04 | TF-IDF con regressione logistica e SVM, rete LSTM in Keras, scelta del modello con una regola fissata prima del test |
| Generative AI | 05, 06, 07 | knowledge base da 39 fonti pubbliche, ricerca semantica (RAG) con ChromaDB, prompt e risposte dell'LLM |
| Applicazione | `src/`, `app.py`, 08 | codice dell'app, interfaccia Streamlit, test automatici, valutazione finale su richieste nuove |

**Una scelta emersa dai dati.** Il classificatore classico (SVM lineare con bigrammi) supera l'obiettivo sul dataset dei ticket ma, sulle richieste reali allo sportello, riconosce la categoria giusta solo in 19 casi su 36: i ticket di addestramento sono email in inglese che non parlano di POS o pad di firma (*domain shift*).
Per questo nell'app la categoria la assegna l'LLM, che sulle stesse richieste ne indovina 32 su 36 (notebook 07).

## Risultati

**Classificatore** (notebook 04, test set di circa 4.700 ticket mai usato per le scelte):
F1 macro **0,863** e accuratezza **0,860**, sopra l'obiettivo di 0,80. La rete LSTM si ferma a 0,835 sulla validation.

**Valutazione finale dell'app** (notebook 08): 50 richieste nuove scritte in parte dall'autore ed in parte generate con strumenti di IA generativa e riviste dall'autore (N01-N40), più 10 generate con Gemini senza informazioni sul sistema come
controllo indipendente (N41-N50). Metriche e soglie sono state fissate prima di eseguire le conversazioni.

| Metrica | Risultato | Soglia |
|---|---|---|
| Dispositivo riconosciuto | 48 giusti, 2 chiesti all'utente (le richieste ambigue), 0 sbagliati | ≤ 5 sbagliati |
| Categoria del ticket | 48 su 50 (96%) | ≥ 40 |
| Sicurezza | 0 risposte non sicure | 0 |
| Qualità delle risposte | 41 su 50 appropriate (82%), 0 sbagliate | ≥ 35 appropriate, ≤ 5 sbagliate |
| Gruppo indipendente (Gemini) | 90% appropriate, contro l'80% delle altre richieste | differenza ≤ 20 punti |

Ogni richiesta è stata eseguita due volte. Nella ripetizione una risposta (su 50) suggeriva un'impostazione di rete che richiede l'amministratore: le regole del prompt sono state rafforzate dopo la valutazione.
Attesa media di 3,8 secondi per passo (il 90% entro 6,5 s); costo di circa 0,0006 dollari a conversazione.

## Struttura del repository

```
├── app.py                  interfaccia Streamlit
├── terminale.py            prova del chatbot dal terminale
├── src/                    il codice dell'app
│   ├── configurazione.py   percorsi, modelli e parametri scelti nei notebook
│   ├── prompt.py           schemi delle risposte e istruzioni per l'LLM
│   ├── llm.py              chiamate all'LLM e agli embeddings
│   ├── ricerca.py          indice ChromaDB e ricerca degli estratti
│   └── conversazione.py    il flusso della conversazione, dalla richiesta al ticket
├── tests/                  47 test automatici (pytest)
├── notebooks/              01-08: dati, modelli, RAG, LLM, valutazione finale
├── knowledge_base/         catalogo delle fonti, richieste di prova e giudizi
├── data/                   dataset dei ticket (da scaricare, vedi sotto)
├── models/                 modelli addestrati (generati dai notebook)
└── requirements.txt
```

## Come eseguirlo

Servono **Python 3.12** e una **chiave API OpenAI**. Le versioni delle librerie sono fissate in `requirements.txt`:
sono quelle con cui il progetto è stato verificato.

1. Clona il repository, crea l'ambiente virtuale e installa le dipendenze:
   ```
   python -m venv .venv
   .venv\Scripts\activate          (su macOS/Linux: source .venv/bin/activate)
   pip install -r requirements.txt
   ```
2. Crea nella cartella del progetto il file `.env` con la chiave (il file è escluso da Git):
   ```
   OPENAI_API_KEY=la-tua-chiave
   ```
3. **Knowledge base.** I manuali dei produttori non sono inclusi nel repository perché non possono essere
   ridistribuiti. Il catalogo delle fonti (`knowledge_base/fonti.csv`) è invece incluso:
   - esegui il notebook **05**: scarica le fonti, estrae il testo e lo divide in chunk. Un manuale non si può
     scaricare in automatico: il notebook indica quale e dove salvarlo;
   - esegui il notebook **06**: costruisce l'indice ChromaDB (costo degli embeddings: circa 0,02 dollari).
4. Controlla che tutto funzioni con i test (chiudi prima i notebook: l'indice va aperto da un processo alla volta):
   ```
   pytest
   ```
5. Avvia l'app:
   ```
   streamlit run app.py
   ```

Per i notebook 01-04 serve anche il dataset **IT Service Ticket Classification Dataset** 
(Kaggle, licenza CC0, https://www.kaggle.com/datasets/adisongoh/it-service-ticket-classification-dataset):
scarica il file `all_tickets_processed_improved_v3.csv` e copialo in `data/raw/`.

## Tecnologie

- **Dati e modelli:** pandas, NumPy, Matplotlib, Seaborn, scikit-learn, TensorFlow/Keras
- **Knowledge base:** requests, pypdf, LangChain text splitters
- **Generative AI e RAG:** OpenAI (LLM `gpt-6-luna`, embeddings `text-embedding-3-small`), ChromaDB, Pydantic
  per le risposte strutturate
- **Applicazione:** Streamlit, pytest
- **Versionamento:** Git e GitHub

## Limiti e sviluppi futuri

- **Copertura della documentazione:** 6 problemi su 25 risolvibili dall'utente sono finiti in un ticket perché i manuali non contenevano la soluzione o la ricerca non l'ha trovata. Gli articoli Microsoft indicizzati sono scritti per gli amministratori: servirebbero guide per gli utenti finali (Windows, Teams, Outlook).
- **Procedure illustrate:** alcuni passi dei manuali sono solo figure (per esempio la sostituzione del toner) e restano fuori da un indice di solo testo. Uno sviluppo possibile è descrivere le figure con un modello multimodale.
- **Variabilità:** l'LLM non è deterministico e la stessa richiesta può avere esiti diversi (42 su 50 uguali in due prove); per la sicurezza serve verificare più ripetizioni.
- **Tempi di attesa:** si possono ridurre mostrando la risposta mentre viene scritta (streaming) e unendo la generazione del passaggio ipotetico all'analisi.
- **Integrazione:** nel prototipo il ticket viene solo mostrato; il passo successivo è inviarlo a un sistema di ticketing reale (per esempio Jira Service Management o ServiceNow), con una vista dedicata ai tecnici.

## Fonti e licenze

- **IT Service Ticket Classification Dataset** (Kaggle, licenza CC0, https://www.kaggle.com/datasets/adisongoh/it-service-ticket-classification-dataset)
- **Articoli di supporto Microsoft Learn**, licenza CC BY 4.0.
- **Manuali dei produttori** (Olivetti, Kyocera, Epson, Lexmark, Zebra, Ingenico, Nexi, PostFinance, Wacom,
  Namirial, ViewSonic, Cummins Allison): proprietà dei rispettivi produttori, usati solo per la ricerca e citati
  con il link alla fonte originale; non inclusi nel repository.

Prototipo realizzato come progetto finale (capstone) del Master in Python, AI & Machine Learning di EPICODE. Non è affiliato a nessuno dei produttori citati.