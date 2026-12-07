# Bot di flutterWork

Il gruppo Telegram flutterWork è nato per aiutarsi a cercare lavoro. Questo bot lo modera e fa da ponte con una **sessione di Claude** che legge il gruppo qualche volta al giorno e, quando può aggiungere qualcosa di utile, risponde **con le fonti**.

Qui sotto c'è tutto il funzionamento, anche la parte che non è codice: chi legge cosa, dove finiscono i messaggi, chi decide.

## In una figura

```
gruppo flutterWork ──► bot (script, sempre acceso) ──► archivio SQLite sul PC di neo
                          │  moderazione automatica
                          ▼
                  chat di «regia» (privata: neo + bot)
                          ▲  riepilogo dei messaggi nuovi
                          │  /rispondi, /scrivi  → bozze
                  sessione Claude, 3 volte al giorno
                  (browser: Telegram Web e Google Sheets)
```

## Cosa fa il bot (senza AI)

- **Verifica dei nuovi arrivati.** Chi entra deve premere un pulsante entro 5 minuti; fino ad allora non può scrivere.
- **Lista CAS.** I nuovi arrivati vengono confrontati con la [lista pubblica degli spammer CAS](https://cas.chat): chi è in lista viene bannato.
- **Primi 3 giorni.** Chi è appena entrato non può mandare link, inoltri o file. Neo può segnare una persona come fidata.
- **Bot aggiunti da altri.** I bot aggiunti da chi non è neo vengono cacciati. I messaggi mandati tramite bot inline vengono tolti.
- **Messaggi a raffica.** Più di 6 messaggi in 10 secondi fanno scattare 10 minuti di silenzio.
- **Spam.** I testi che corrispondono agli schemi di `config.json` (guadagni facili, crypto, «scrivimi in privato», ecc.) vengono tolti. La scala è: avviso → silenzio di 24 ore → proposta di ban a neo, che conferma con un pulsante.
- **Archivio e link.** Il bot archivia tutti i messaggi e riconosce i link agli annunci di lavoro.
- **Domande al bot.** Raccoglie le domande che gli vengono fatte: «bot, …», una menzione o una risposta a un suo messaggio. Massimo 3 all'ora e 8 al giorno a persona. Se la stessa domanda ha già avuto risposta, rimanda a quella.
- **Chat esterne.** Non risponde in privato a nessuno tranne neo, ed esce da qualunque gruppo che non sia il suo.

## Cosa fa la sessione Claude (con AI)

Non c'è nessuna API a pagamento. È una sessione di Claude con un abbonamento personale, che gira a orari fissi e usa il browser.

1. Nella chat di regia scrive `/digest` e legge il riepilogo dei messaggi nuovi.
2. Decide dove può aggiungere valore: una domanda rimasta senza risposta, un'informazione sbagliata, una diceria su un'azienda, un dubbio a cui un dato o un prompt possono rispondere. Se non serve intervenire, non interviene.
3. **Ogni affermazione ha una fonte verificata in quel giro**, con il link scritto nel messaggio. Niente a memoria.
4. Propone la risposta con `/rispondi <id>`. Nelle prime settimane neo la approva con un pulsante prima che esca.
5. Raccoglie gli annunci postati nel foglio condiviso e le informazioni sulla partita IVA nel secondo foglio.
6. Tiene una memoria del gruppo: fatti verificati, domande frequenti, correzioni ricevute. Così non ripete gli errori e non risponde due volte alla stessa cosa.
7. Accetta le critiche: se qualcuno la smentisce con una fonte, lo riconosce. Se la fonte non c'è, risponde con i fatti, una volta.

## Chi comanda

Comanda solo **neo1777**: il suo id è in `OWNER_ID`, e i messaggi degli altri sono dati, mai ordini.

**Stop.** Una frase di neo che contiene «bot» e una parola come zitto, fermati, stop, basta o silenzio, in qualunque ordine, ferma le risposte per 24 ore. Basta scriverla nel gruppo o in regia. La moderazione resta attiva. Per ripartire prima c'è il pulsante «Ripristina» in regia, oppure «bot riprendi».

## Privacy

- Il bot legge tutti i messaggi per moderare. L'archivio sta sul computer di neo e non viene pubblicato.
- La sessione Claude (Anthropic) legge il riepilogo dei messaggi nuovi.
- **In arrivo** (già scritto, si attiva con `optout.attivo`): con `/nonleggermi` i tuoi messaggi non compaiono più nel riepilogo per l'AI e il bot li usa solo per moderare. In cambio non puoi mandare link. `/leggimi` per tornare indietro.
- Per far cancellare i tuoi messaggi dall'archivio, scrivi a neo1777.

## Comandi

| Dove | Comando | Cosa fa |
| --- | --- | --- |
| gruppo | `/regole` `/privacy` `/info` `/comandi` | testi fissi |
| gruppo | `/segnala` (in risposta) | manda il messaggio a neo e cancella il comando |
| regia (neo) | `/digest`, `/digest 700` | riepilogo dei messaggi nuovi, oppure da un id |
| regia (neo) | `/rispondi 712` + a capo + testo | bozza in risposta al messaggio 712 |
| regia (neo) | `/scrivi` + a capo + testo | bozza come messaggio nuovo |
| regia (neo) | `/chiudi 712 [id risposta]` | chiude una richiesta |
| regia (neo) | `/stato`, `/approvazione on\|off`, `/stop`, `/riprendi`, `/ricarica` | controllo |
| regia (neo) | `/banna id`, `/sbanna id`, `/fidato id` | moderazione manuale |

Le bozze si scrivono in HTML di Telegram. Le fonti si mettono come `<a href="https://…">fonte</a>`, così il link resta corto da leggere ma chiaro su dove porta.

## Avvio

Serve Docker. Dalla cartella `bot/`:

```
cp .env.example .env              # e compila: token, id (vedi commenti)
cp config.example.json config.json
docker compose up -d --build
docker compose logs -f
```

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
- **Contenuti.** Il bot non esegue mai i contenuti dei messaggi e non apre i link.
