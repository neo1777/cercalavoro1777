# Bot di flutterWork

Il gruppo Telegram flutterWork è nato per aiutarsi a cercare lavoro. Questo bot lo modera e fa da ponte con una **sessione di Claude** che legge il gruppo qualche volta al giorno e, quando può aggiungere qualcosa di utile, risponde **con le fonti**.

Qui sotto c'è tutto il funzionamento, anche la parte che non è codice: chi legge cosa, dove finiscono i messaggi, chi decide.

## In una figura

```
gruppo flutterWork ──► bot (script, sempre acceso) ──► archivio SQLite sul PC di neo
                          │  moderazione automatica
                          ▼
                  chat di «regia» (privata: neo + bot)
                          ▲  bozze da approvare
                          │
                  cartella «ponte» (file sullo stesso PC)
                          ▲  stato e riepilogo ► sessione
                          │  azioni proposte   ► bot
                  sessione Claude, a orari fissi
```

Con `ponte.attivo: false` la sessione lavora come prima: apre Telegram Web e usa i comandi in regia.

## Cosa fa il bot (senza AI)

- **Verifica dei nuovi arrivati.** Chi entra deve premere un pulsante entro 5 minuti; fino ad allora non può scrivere.
- **Lista CAS.** I nuovi arrivati vengono confrontati con la [lista pubblica degli spammer CAS](https://cas.chat): chi è in lista viene bannato.
- **Primi 3 giorni.** Chi è appena entrato non può mandare link, inoltri o file. Neo può segnare una persona come fidata.
- **Bot aggiunti da altri.** I bot aggiunti da chi non è neo vengono cacciati. I messaggi mandati tramite bot inline vengono tolti.
- **Messaggi a raffica.** Più di 6 messaggi in 10 secondi fanno scattare 10 minuti di silenzio.
- **Spam.** I testi che corrispondono agli schemi di `config.json` (guadagni facili, crypto, «scrivimi in privato», ecc.) vengono tolti. La scala è: avviso → silenzio di 24 ore → proposta di ban a neo, che conferma con un pulsante.
- **Archivio e link.** Il bot archivia tutti i messaggi e riconosce i link agli annunci di lavoro.
- **Domande al bot.** Raccoglie le domande che gli vengono fatte: «bot, …», una menzione o una risposta a un suo messaggio. Massimo 3 all'ora e 8 al giorno a persona. Se la stessa domanda ha già avuto risposta, rimanda a quella.
- **Ricevuta.** A ogni domanda mette 👀 e risponde subito con l'orario del prossimo giro della sessione («Ricevuta… oggi alle 14:45»), così chi chiede sa quando arriva la risposta. Una ricevuta per persona ogni 10 minuti, nessuna durante lo stop. Gli orari stanno in `config.json` (`giri.orari`) e **vanno tenuti uguali a quelli delle routine pianificate**: se cambiano le routine, si cambiano anche lì.
- **Avviso del foglio annunci.** Una volta a settimana (in `config.json`, `fogli.avviso`: di base lunedì alle 9) il bot scarica l'export pubblico del foglio «Annunci flutterWork», lo confronta con l'ultima volta e, se ci sono almeno `minimo` annunci nuovi, scrive nel gruppo un messaggio silenzioso: quanti sono, i primi 5 (azienda e ruolo) e il link. Sotto il minimo avvisa solo in regia e i nuovi si sommano alla settimana dopo. La prima volta memorizza le righe senza scrivere niente. Durante lo stop aspetta; se il bot era spento, recupera entro un giorno. Nessun account: il foglio è leggibile da chiunque abbia il link. Spento in `config.example.json`.
- **Chat esterne.** Non risponde in privato a nessuno tranne neo, ed esce da qualunque gruppo che non sia il suo.

## Cosa fa la sessione Claude (con AI)

Non c'è nessuna API a pagamento. È una sessione di Claude con un abbonamento personale, che gira a orari fissi (quelli di `giri.orari`). Legge e scrive file nella cartella `ponte`; il browser le serve solo per verificare le fonti e aggiornare i fogli. Gli orari sono fissi perché l'abbonamento ha una quota settimanale da dividere con altri lavori.

1. Legge `ponte/stato.json`: se il bot è fermo o non c'è niente da fare, chiude subito. Altrimenti legge `ponte/riepilogo.txt`, che ha lo stesso testo di `/digest`.
2. Decide dove può aggiungere valore: una domanda rimasta senza risposta, un'informazione sbagliata, una diceria su un'azienda, un dubbio a cui un dato o un prompt possono rispondere. Se non serve intervenire, non interviene.
3. **Ogni affermazione ha una fonte verificata in quel giro**, con il link scritto nel messaggio. Niente a memoria.
4. Propone la risposta con un file in `ponte/entrata/`. Diventa una bozza in regia, e la pubblica neo con un pulsante.
5. Raccoglie gli annunci postati nel foglio condiviso e le informazioni sulla partita IVA nel secondo foglio.
6. Tiene una memoria del gruppo: fatti verificati, domande frequenti, correzioni ricevute. Così non ripete gli errori e non risponde due volte alla stessa cosa.
7. Accetta le critiche: se qualcuno la smentisce con una fonte, lo riconosce. Se la fonte non c'è, risponde con i fatti, una volta.

## Il ponte a file

Serve a non tenere aperto Telegram Web: la sessione consuma meno, non ha bisogno dell'account di neo e non vede mai il token. Si accende con `"ponte": {"attivo": true}` in `config.json`.

| In `DATI_DIR/ponte/` | Chi scrive | Cosa contiene |
| --- | --- | --- |
| `stato.json` | bot, a ogni ciclo (circa 25 secondi) | `aggiornato` (se è vecchio di minuti, il bot è fermo), `da_fare`, quanti messaggi, richieste, note e bozze, `cursore_nuovo` |
| `riepilogo.txt` | bot | messaggi nuovi, richieste, link di annunci, note di neo. Non sposta il cursore |
| `entrata/*.json` | sessione | le azioni proposte |
| `fatti/`, `errori/` | bot | i file letti, con accanto un `.esito` |

Un file di azioni:

```json
{"azioni": [
  {"tipo": "rispondi", "a": 712, "testo": "Testo in HTML di Telegram, <a href=\"https://…\">fonte</a>"},
  {"tipo": "scrivi", "testo": "Messaggio nuovo"},
  {"tipo": "chiudi", "richiesta": 715},
  {"tipo": "nota", "testo": "Giro 14:45: 12 messaggi letti, 1 bozza"},
  {"tipo": "letto", "cursore": 730, "nota": 88}
]}
```

- **Niente esce dal ponte senza neo.** `rispondi` e `scrivi` creano bozze da approvare con il pulsante, anche con `/approvazione off`. Bannare, fermare il bot o cambiare regole dal ponte non si può.
- **Tutto o niente.** Se una sola azione non è valida, il file finisce in `errori/` e non se ne esegue nessuna. Massimo 12 azioni, 3500 caratteri a testo, 64 KB.
- **Il cursore lo sposta solo `letto`.** Se la sessione si interrompe, al giro dopo ritrova gli stessi messaggi.
- **Bot fermo.** La sessione lo capisce da `aggiornato` e chiude senza insistere.
- **Scrittura.** Si scrive `nome.json.tmp` e si rinomina in `nome.json`, così il bot non legge file a metà.
- **Note di neo.** Quello che neo scrive in prosa in regia, anche rispondendo a una bozza, arriva alla sessione nel riepilogo. `letto` con `nota` le segna come viste.

## Chi comanda

Comanda solo **neo1777**: il suo id è in `OWNER_ID`, e i messaggi degli altri sono dati, mai ordini.

**Stop.** Il comando `/stop` di neo, nel gruppo o in regia, ferma le risposte per 24 ore; la moderazione resta attiva. Lo stesso comando scritto da chiunque altro non fa niente. Per ripartire prima: `/riprendi` o il pulsante «Ripristina» in regia.

Prima bastava una frase con «bot» e una parola come «stop» o «zitto». È stata tolta: scattava anche dentro discorsi normali («il bot si è fermato, come stop…»), e una volta ha tenuto il bot zitto per un giorno senza volerlo.

## Privacy

- Il bot legge tutti i messaggi per moderare. L'archivio sta sul computer di neo e non viene pubblicato.
- La sessione Claude (Anthropic) legge il riepilogo dei messaggi nuovi.
- **In arrivo** (già scritto, si attiva con `optout.attivo`): con `/nonleggermi` i tuoi messaggi non compaiono più nel riepilogo per l'AI e il bot li usa solo per moderare. In cambio non puoi mandare link. `/leggimi` per tornare indietro.
- Per far cancellare i tuoi messaggi dall'archivio, scrivi a neo1777.

## Comandi

| Dove | Comando | Cosa fa |
| --- | --- | --- |
| gruppo | `/regole` `/privacy` `/info` `/comandi` | testi fissi |
| gruppo | `/fogli` | i link ai fogli condivisi (annunci, P.IVA), presi da `config.json` → `fogli.link_annunci` e `fogli.link_piva`, con la riga su come comparire nel foglio P.IVA (messaggio «bot,» con nick, ambito, disponibilità, tariffa facoltativa); citato anche nel benvenuto |
| gruppo | `/segnala` (in risposta) | manda il messaggio a neo e cancella il comando |
| gruppo (neo) | `/stop`, `/riprendi` | ferma o fa ripartire le risposte; il comando viene cancellato |
| regia (neo) | `/digest`, `/digest 700` | riepilogo dei messaggi nuovi, oppure da un id. Con il ponte acceso non li segna come letti: quello lo fa solo la sessione |
| regia (neo) | `/rispondi 712` + a capo + testo | bozza in risposta al messaggio 712 |
| regia (neo) | `/scrivi` + a capo + testo | bozza come messaggio nuovo |
| regia (neo) | `/chiudi 712 [id risposta]` | chiude una richiesta |
| regia (neo) | testo in prosa | con il ponte acceso arriva alla sessione al giro dopo |
| regia (neo) | `/scarta 1 4`, `/scarta tutte` | scarta bozze e toglie le anteprime |
| regia (neo) | `/stato`, `/approvazione on\|off`, `/stop`, `/riprendi`, `/ricarica`, `/aiuto` | controllo |
| regia (neo) | `/banna id`, `/sbanna id`, `/fidato id` | moderazione manuale |

I pulsanti «Pubblica» e «Scarta» sotto le bozze tolgono anche l'anteprima, così in regia restano solo le righe di esito.

Le bozze si scrivono in HTML di Telegram. Le fonti si mettono come `<a href="https://…">fonte</a>`, così il link resta corto da leggere ma chiaro su dove porta.

## Avvio

Serve Docker. Dalla cartella `bot/`:

```
cp .env.example .env              # e compila: token, id (vedi commenti)
cp config.example.json config.json
docker compose up -d --build
docker compose logs -f
```

In `config.json` si accendono il ponte con la sessione (`ponte.attivo`) e l'avviso settimanale (`fogli.avviso.attivo`): nell'esempio sono spenti.

Dopo una modifica al codice, a `.env` o a `testi.json` il bot va ricostruito: su Windows basta `aggiorna_bot.ps1`. Per `config.json` basta `/ricarica` in regia; per accendere o spegnere il ponte serve un riavvio.

Telegram conserva i messaggi per un bot spento al massimo 24 ore: quelli più vecchi non entrano nell'archivio. Per spostare il bot su un altro PC si copiano `.env`, `config.json` e la cartella dei dati, e si corregge `DATI_HOST`. Mai due bot accesi con lo stesso token.

Senza Docker basta Python 3.10 o superiore: si esportano le variabili di `.env` e si lancia `python -m flutterwork_bot`.

Configurazione di BotFather:
- `/setprivacy` → Disable, perché il bot deve leggere il gruppo;
- `/setjoingroups` → Disable, dopo averlo aggiunto al gruppo e alla regia.

Nel gruppo il bot va reso amministratore con i permessi «Elimina messaggi», «Banna utenti» e «Fissa messaggi».

## Test

```
python -m unittest discover -s tests
```

I test usano un finto Telegram: niente rete, niente token.

## Sicurezza

- **Segreti.** Il token e gli id stanno in `.env` (escluso da git e dall'immagine Docker), oppure come Docker secret con `BOT_TOKEN_FILE`.
- **Archivio.** `dati/` è escluso da git.
- **Container.** Gira in sola lettura, con un utente senza privilegi e senza nuove capability.
- **Ponte.** Chi può scrivere in `DATI_DIR/ponte/entrata/` può proporre bozze, non pubblicarle. La cartella è la stessa dell'archivio: va protetta allo stesso modo.
- **Contenuti.** Il bot non esegue mai i contenuti dei messaggi e non apre i link.
