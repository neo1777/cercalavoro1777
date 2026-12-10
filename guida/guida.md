# Cercare lavoro con Claude: come lo faccio, cosa rende, cosa evitare

Nov 28, 2026 · neo1777

Da agosto cerco lavoro con Claude che fa quasi tutto il lavoro pesante: cerca gli annunci, li filtra, scrive le lettere, compila i moduli e tiene il registro. Io decido e premo invio. Qui racconto come è impostato, cosa rende e cosa no, così chi è a casa può copiarlo in un pomeriggio.

**Chi sono.** neo1777, 50 anni, vent'anni di IT tra sistemi, reti e assistenza, gli ultimi due su AI, agenti e server MCP. Niente laurea, inglese parlato sotto il B2. Cerco solo full remote e solo tempo indeterminato. Profilo atipico: tenetelo presente quando leggete i numeri.

- GitHub: [github.com/neo1777](https://github.com/neo1777)
- Sito: [neo1777.netlify.app](https://neo1777.netlify.app/)

**In breve.** Su 191 candidature (la maggior parte da agosto a fine novembre 2026) ho avuto 6 contatti veri e nessuna offerta, per ora. Ma lo strumento ha cambiato il modo di cercare: 587 annunci letti per intero, 398 scartati con un motivo scritto, zero candidature fuori dai miei vincoli. E i dati dicono chiaramente dove insistere.

## I numeri

Le mail mirate portano quattro volte i contatti veri dei portali: 8 su 100 contro 2 su 100, sulle candidature che hanno avuto almeno due settimane per ricevere risposta.

| Canale | Tutte (173) | Mandate entro il 13/11 (132) |
| --- | --- | --- |
| Portali | 25% risposte, 2% contatti veri | 26% risposte, 2% contatti veri |
| Mail a freddo | 18% risposte, 4% contatti veri | 29% risposte, 8% contatti veri |
| Inbound | 2 su 2 in contatto | 2 su 2 in contatto |
| Totale | 24% risposte, 3% contatti veri | 28% risposte, 5% contatti veri |

**Legenda.**

- **Portali:** LinkedIn (anche candidatura semplice), Indeed, siti di annunci, moduli sui siti aziendali.
- **Mail a freddo:** mail diretta all'azienda, anche senza annuncio, con un testo scritto per loro.
- **Inbound:** sono stati loro a cercarmi.
- **Risposte:** qualsiasi riscontro, rifiuti automatici compresi.
- **Contatti veri:** una persona che vuole parlarti (call, colloquio, domande).

Altri tre dati che pesano:

- **Candidatura semplice LinkedIn:** 33 invii, 0 contatti umani. Dal 16/11 la uso solo per annunci perfetti.
- **Silenzio:** più di 7 candidature su 10 non ricevono nessuna risposta.
- **Rifiuti motivati:** i pochi scritti da persone parlavano di distanza dalla sede, di seniority o di «prova in un contesto di lavoro». Uno ha scritto che il mio uso dell'AI era «tra i più avanzati che abbiamo letto».

Sono numeri piccoli e personali: un'indicazione, non una statistica.

## Il setup tecnico

Basta l'abbonamento Claude da 20 € al mese, l'app desktop e una cartella sul PC: niente server, niente codice da scrivere.

| Pezzo | A cosa serve |
| --- | --- |
| Claude desktop, modalità Cowork | Una chat che lavora su una cartella del tuo PC: legge e scrive file, usa un terminale Linux isolato, apre siti. |
| Una cartella di lavoro | Tutto vive lì: memoria, registro, CV, testi, report delle routine. |
| `STATO.md` | La memoria. La chat si dimentica le cose quando viene compattata; questo file no. Dentro: vincoli, account, regole, errori già fatti, prove da citare, un diario datato. Ogni sessione e ogni routine lo legge per prima cosa. |
| Tracker Excel | Il registro: un foglio per le candidature (stato, data, canale, note), uno per ogni annuncio visto e la decisione presa, uno per i colloqui. |
| Browser interno di Claude | Gmail e LinkedIn già autenticati: cerca, legge annunci, scrive mail e messaggi. |
| Estensione Claude in Chrome | Il tuo Chrome: serve per i moduli dei siti aziendali e per caricare i CV. Consensi, captcha e password restano tuoi. |
| Tre CV in PDF | Uno per famiglia di ruoli (nel mio caso: AI, automazione/IT Ops, sistemista). Claude sceglie quello giusto per annuncio. |
| Routine programmate | Prompt che partono da soli a orari fissi (sezione successiva). |

**Due account mail separati aiutano:** uno per candidarti, uno dove arrivano avvisi e notifiche dei portali. Se hai anche una mail di lavoro nello stesso browser, scrivilo nelle regole: «questo account non si apre mai». A me è servito più di una volta.

## Le routine programmate

Quattro routine girano da sole ogni settimana; nessuna invia niente, tutte lasciano un report e aggiornano la memoria.

| Routine | Quando | Cosa fa | Cosa lascia |
| --- | --- | --- | --- |
| Ricerca settimanale | lunedì 8:30 | Cerca su LinkedIn, portali (TechBoard, reteinformaticalavoro, Indeed…) e avvisi mail degli ultimi 7 giorni; legge ogni annuncio per intero; prepara testi completi e 8-10 mail a freddo verso aziende scelte; propone un'idea per un post. | Report datato, righe nel tracker, voce nel diario |
| Ricerca leggera | mar-ven 12:30 | Solo annunci delle ultime 48 ore e avvisi del giorno: serve ad arrivare tra i primi. | Report breve |
| Verifica esiti | mar e ven 9:00 | Controlla mail (anche Inviati e Spam), stati sui portali, visite al profilo, messaggi; aggiorna gli stati; segnala scadenze e solleciti. Il primo venerdì del mese calcola il tasso di risposta per canale. | Report, tracker aggiornato |
| Ricerca ChatGPT (gratuita) | lun e gio 8:00 | Un'attività programmata di ChatGPT free con i miei filtri: fino a 5 annunci, o «nessuna offerta valida». Un secondo paio d'occhi che non consuma la quota di Claude. | Un messaggio in chat |

Ogni routine ha un prompt lungo e preciso: filtri nell'ordine, fonti, cosa non fare, condizioni di uscita («una run che non lascia il report è fallita»). I prompt sono nella cartella [`kit/`](../kit/), ripuliti dai miei dati.

Io seguo tutto da una sola sessione Cowork: leggo i report, decido, approvo gli invii.

## Il flusso di una candidatura

Claude fa il lavoro, io faccio le scelte: ogni invio passa da un mio sì in chat.

1. **Trova** (Claude): la routine pesca l'annuncio e lo legge per intero, campi strutturati compresi. Il titolo da solo inganna spesso: «remoto» che nel testo diventa «ibrido a Roma».
2. **Filtra** (Claude): contratto, poi RAL, poi lingua, poi modalità. Un no a qualunque livello chiude. Esito: scartato (con il motivo scritto), «chiarire prima» (con la domanda da fare) o «candidarsi».
3. **Controlla i doppioni** (Claude): stesso annuncio su un altro portale, stessa azienda già contattata.
4. **Sceglie il canale** (Claude): mail diretta o modulo dell'azienda se esistono; candidatura semplice solo se l'annuncio è perfetto.
5. **Scrive il testo** (Claude): intero, su misura, con il paragrafo fisso delle mie prove e i limiti dichiarati.
6. **Approvo** (io): leggo, correggo, dico sì. Senza quel sì non parte niente.
7. **Invia** (Claude o io): Claude manda la mail e controlla che sia negli Inviati con l'allegato giusto. Nei moduli Claude compila tutto; consensi, captcha e il tasto finale li premo io.
8. **Registra e segue** (Claude): riga nel tracker con canale e scadenza, poi la verifica del martedì e del venerdì. Dopo 10 giorni lavorativi un solo sollecito, nella stessa conversazione.

## Strategia e lezioni

La lezione più utile: dove arrivi a una persona funzioni, dove arrivi a un filtro automatico no. Il resto viene da lì.

**1. Vincoli scritti, non preferenze.** Ho messo per iscritto cosa accetto: soglia RAL unica (la mia è 32.000 €), solo indeterminato, niente inglese parlato richiesto, solo full remote, più le eccezioni con le loro soglie. Le routine li applicano sempre nello stesso ordine. Una cifra sotto la soglia non va mai scritta da nessuna parte: il primo numero detto diventa l'ancora della trattativa.

**2. Ghost job e consulenze.** Claude riconosce in fretta gli annunci fantasma (testo generico, nessuna azienda, nessuna RAL, ripubblicati in loop) e distingue l'assunzione diretta dalla consulenza presso un cliente. Nel dubbio l'annuncio non si scarta: diventa «chiarire prima», con la domanda già scritta nel testo («la RAL arriva ad almeno 32.000?», «il contratto è con voi o con il cliente?»).

**3. Il paragrafo fisso con le prove.** Ogni testo contiene lo stesso paragrafo, approvato una volta: cosa ho fatto, con un link verificabile per ogni frase (una PR, una release, un repository). Le cifre si scrivono in forma che invecchia lentamente («oltre 150.000 stelle», non il numero esatto) e si ricontrollano alla fonte.

**4. Onestà calibrata.** Dichiaro i limiti veri (niente laurea, inglese parlato sotto B2) e quello che manca rispetto all'annuncio. Ma prima di scrivere «non l'ho mai usato» si controllano i repository: spesso c'è. Nessuna esperienza va dedotta: nei testi solo fatti confermati.

**5. Mail a freddo invece dei portali.** Liste di aziende scelte (open source, prodotto, R&D), un dettaglio vero da citare per ognuna, la mail all'indirizzo pubblico giusto. Sono quelle che portano contatti.

**6. Un solo sollecito.** Dopo 10 giorni lavorativi, nella stessa conversazione, con una novità vera (una PR nuova, un post). Due messaggi sono un contatto, tre sono pressione. Su 11 solleciti mandati insieme, uno ha avuto risposta in 13 minuti: un no gentile, ma da una persona.

**7. Farsi trovare.** Un post a settimana su lavoro vero, due o tre commenti utili sotto post di persone del settore, qualche contributo open source. È il canale più lento ma l'unico dove è l'azienda a cercare te.

**8. Misurare.** Ogni candidatura ha un canale (portale, mail a freddo, relazione, contributo, inbound). Il primo venerdì del mese si calcola cosa rende. Senza numeri ci si racconta aneddoti.

## Limiti, costi ed errori

Non fa miracoli e non trova lavoro al posto tuo: fa il lavoro ripetitivo meglio e più in fretta di me, e sbaglia meno, ma va controllato.

**Cosa non fa, e va bene così.** Non risolve captcha, non accetta consensi privacy, non inserisce password, non crea account, non attiva prove gratuite, non manda nulla senza il tuo sì. Su alcuni siti (moduli in shadow DOM, portali rotti) si blocca e serve la tua mano.

**Costi.** Il piano da 20 € basta, ma la quota finisce: le sessioni lunghe con il browser consumano molto. Per risparmiare: routine brevi e mirate, una sola sessione per seguire tutto, la ricerca gratuita di ChatGPT come supporto.

**Errori che ho fatto, così non li rifate.**

- **Account sbagliato.** Con più Gmail nello stesso browser gli indici cambiano: una volta il browser mi ha portato sulla mail di lavoro. Regola: controllare l'account dal titolo della scheda prima di fare qualsiasi cosa.
- **Dati persi nel tracker.** Due sessioni che scrivono lo stesso Excel si cancellano a vicenda. Regola: backup, copia di lavoro, controllo dell'impronta del file prima di salvare.
- **Fatti inventati.** Claude tende a riempire i buchi: un'esperienza dedotta, un numero vecchio. Regola scritta in memoria: nei testi solo fatti verificati o confermati da me.
- **Due tentativi non fanno una regola.** Un link che dà errore due volte non vuol dire che «non funziona mai».
- **L'italiano.** I testi vanno riletti: Claude scrive bene le mail formali ma tende a frasi lunghe e a parole da brochure. Chiedete frasi corte e niente aggettivi.

## Se hai appena perso il lavoro

Nelle prime due settimane conta più impostare bene che mandare tanto: 100 candidature dai portali valgono, nei miei numeri, 2 contatti.

1. **Prima la parte burocratica.** Se ti spetta, fai subito la domanda NASpI (il termine è di 68 giorni dalla fine del rapporto: verifica sul sito INPS). Toglie ansia e dà tempo per cercare bene.
2. **Scrivi i tuoi vincoli.** RAL minima, contratto, modalità, lingua, distanza. Messi per iscritto ti evitano di candidarti per disperazione a cose che poi rifiuteresti.
3. **Prepara le prove, non solo il CV.** Due o tre cose verificabili con un link: un progetto, una PR, un caso raccontato per intero (problema, cosa hai fatto, risultato). Un selezionatore mi ha scartato proprio perché mancava un caso concreto raccontato bene.
4. **Due o tre CV mirati**, uno per famiglia di ruoli, e un profilo LinkedIn coerente con quelli.
5. **Una lista di 20-30 aziende** dove ti piacerebbe lavorare, con l'indirizzo giusto per ognuna. Le mail mirate sono il canale che rende.
6. **Solo dopo, le routine.** Ricerca automatica, verifica degli esiti, un registro di tutto.
7. **Iscriviti dove sono gli altri a cercarti**: TechCompenso Talent Radar, i portali con profilo pubblico, e scrivi qualcosa ogni tanto su LinkedIn.
8. **Proteggi la testa.** I no arrivano a decine e quasi tutti da un filtro automatico, non da una persona che ha letto chi sei. Un registro con i numeri aiuta a vederlo.

## Il kit da copiare

Ho preparato un pacchetto di file modello, ripulito dai miei dati: si mette in piedi in circa un'ora. Lo trovate nella cartella [`kit/`](../kit/) di questo repository.

| File | Cosa contiene |
| --- | --- |
| `00_LEGGIMI.md` | Cosa serve e la messa in opera passo passo, in un'ora. |
| `01_STATO_modello.md` | La memoria da riempire: vincoli, account, regole del tracker, errori, prove, diario. |
| `02_Tracker_modello.xlsx` | Il registro: Candidature (con scadenze e «sollecita» automatici), Annunci, Colloqui, Riepilogo per canale. |
| `03`, `04`, `05` | I prompt delle tre routine: settimanale, leggera, verifica esiti. |
| `06_Prompt_ChatGPT_gratuito.md` | La correzione dei criteri per l'attività programmata di ChatGPT. |
| `07_Paragrafo_fisso_e_testi.md` | Il paragrafo con le prove, la struttura di una candidatura, il sollecito. |
| `08_Prompt_intervista.md` | Il prompt per farsi intervistare quando non sai in che ambito cercare. |
| `09_Scheda_azienda.md` | Valutare un'azienda con dati pubblici (stipendi, benefit veri, recensioni, cause) e un punteggio con formula dichiarata. |

**Come adattarlo.** Apri una sessione Cowork sulla cartella e scrivi: «Leggi STATO.md e il tracker, poi fammi le domande che ti servono per completare i vincoli e il paragrafo fisso». Rispondi con calma: la qualità di tutto il resto dipende da quella mezz'ora.

Se qualcuno lo prova, mi piacerebbe sapere come va: i numeri di più persone valgono più dei miei.
