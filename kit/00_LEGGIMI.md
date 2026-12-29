# Kit ricerca lavoro con Claude — da copiare e adattare

Di neo1777 — github.com/neo1777 · neo1777.netlify.app
Versione del 29/12/2026. Ripulito dai miei dati: dove trovi `<...>` metti i tuoi.

## Cosa serve
- Abbonamento Claude (basta il piano da 20 €/mese) e l'app **Claude desktop** con la modalità **Cowork**.
- Una cartella sul PC, per esempio `Documenti\RicercaLavoro`, condivisa con Cowork.
- Facoltativo ma utile: l'estensione **Claude in Chrome** (per i moduli dei siti aziendali e il caricamento dei CV).
- I tuoi CV in PDF (meglio 2-3 versioni, una per famiglia di ruoli). Se il CV è in LaTeX, scrivi in STATO sez. 5 dov'è il repository: la skill `cercalavoro` ne fa versioni su misura per annuncio.
- Due indirizzi email se puoi: uno per candidarti, uno per avvisi e portali.

## I file del kit
| File | Cosa farci |
|---|---|
| `01_STATO_modello.md` | Copialo nella cartella come `STATO.md` e riempi le sezioni 1-5. È la memoria: Claude lo legge sempre per primo. |
| `02_Tracker_modello.xlsx` | Copialo come `Tracker_candidature.xlsx`. Fogli: Candidature, Annunci, Colloqui. |
| `03_Routine_settimanale.md` | Prompt della ricerca completa del lunedì. |
| `04_Routine_leggera.md` | Prompt della ricerca breve mar-ven (annunci delle ultime 48 ore). |
| `05_Routine_verifica_esiti.md` | Prompt del controllo risposte mar e ven. |
| `06_Prompt_ChatGPT_gratuito.md` | Attività programmata gratuita su ChatGPT, come secondo paio d'occhi. |
| `07_Paragrafo_fisso_e_testi.md` | Come scrivere il paragrafo con le prove e i testi su misura. |
| `08_Prompt_intervista.md` | Il prompt per farsi intervistare quando non sai in che ambito cercare. |
| `09_Scheda_azienda.md` | Valutare un'azienda con dati pubblici: stipendi, benefit veri, recensioni, notizie e cause, con un punteggio che chiunque può rifare. |

## Messa in opera in un'ora
1. **15 min — STATO.md.** Scrivi i vincoli (sezione 1) in modo netto: RAL minima, contratto, modalità, lingua. Poi gli account (sezione 2), le prove da citare (sezione 5).
2. **10 min — tracker e CV.** Copia il tracker, metti i CV in `CV/`.
3. **10 min — prima sessione Cowork.** Apri Cowork sulla cartella e scrivi: «Leggi STATO.md e il tracker. Fammi le domande che ti servono per completare la sezione 1 e il paragrafo fisso». Rispondi.
4. **15 min — routine.** In Cowork chiedi: «Crea un'attività programmata con questo prompt, ogni lunedì alle 8:30» incollando `03_…` adattato. Poi `04_…` (mar-ven 12:30) e `05_…` (mar e ven 9:00).
5. **10 min — accessi.** Nel browser di Claude fai il login a Gmail e LinkedIn (le password le metti tu). Verifica quale indice Gmail (`u/0`, `u/1`…) corrisponde a quale account e scrivilo in STATO sezione 2.

## Quando cresce (dopo qualche settimana)
Tre cose che a me sono servite dopo quattro mesi, a dicembre 2026:
- **Le regole delle routine in un file, non nel prompt.** Metti in `Routine/` un file con le regole comuni e uno per routine; il prompt dell'attività programmata dice solo di leggerli ed eseguirli. Così cambi una regola in un punto solo e non devi rifare le attività. Le mie tre avevano le stesse regole copiate tre volte, e una rimasta vecchia ha fatto saltare il controllo di una casella di posta.
- **`STATO.md` corto.** Lo legge ogni sessione, quindi ogni riga costa quota. Il mio era arrivato a 434 KB; tenendo solo ciò che vale oggi e spostando il diario vecchio in `Archivio/` è sceso a 16 KB, senza cancellare niente.
- **La ricerca leggera non serve tutti i giorni.** 38 giri leggeri mi hanno portato circa 14 candidature, 15 settimanali circa 24. Ora la leggera gira due volte a settimana invece di quattro. Prova e misura con i tuoi numeri.

## Regole d'oro
- Ogni invio passa da un tuo sì in chat. Captcha, consensi, password: sempre tu.
- Nei testi solo fatti veri e verificabili. Rileggi prima di approvare.
- Misura: ogni candidatura ha un canale. Il primo venerdì del mese guarda cosa rende.
- Pochi portali, tante persone: mail mirate, contatti, farsi trovare.
