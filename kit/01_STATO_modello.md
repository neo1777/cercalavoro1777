# STATO — memoria della ricerca lavoro di <NOME>

> **Se sei una sessione nuova o una routine: leggi questo file per primo.**
> È la memoria che sopravvive alle sessioni: la chat viene compattata e dimentica, questo file no.
> Qui c'è solo ciò che è verificato. Il riquadro datato più recente della sezione 6 prevale su tutto il resto.

## 1. Il mandato — vincoli, non preferenze

| vincolo | dettaglio |
|---|---|
| Modalità | <es. solo full remote; oppure in sede solo se raggiungibile a piedi> |
| Retribuzione | soglia unica **<RAL_MINIMA> €** lordi annui. Fasce a cavallo → «Chiarire prima» con la domanda «si arriva ad almeno <RAL_MINIMA>?». **Una cifra sotto soglia non si scrive mai, in nessun canale e in nessuna forma, neanche come domanda o forchetta: una cifra scritta diventa la base da cui parte la trattativa.** |
| Contratto | <es. solo tempo indeterminato; no determinato, no somministrazione, no Co.Co.Co.; P.IVA solo se …> |
| Lingua | <es. inglese tecnico in lettura sì; ruoli che richiedono inglese parlato fluente si scartano> |
| Eccezioni | <es. trasferte occasionali spesate ok se RAL ≥ …; in sede tutti i giorni solo se ≥ …> |
| Bersaglio | Ruoli che cerco: <elenco>. Ruoli che NON voglio: <elenco>. |
| Titolo di studio | <es. diploma …> |

**Ordine dei filtri:** contratto → RAL → lingua → modalità. Un no a qualunque livello chiude la valutazione. Ogni scarto si scrive con il motivo.

**Regola per i «Chiarire prima»:** se esiste un canale per fare prima la domanda (recruiter, mail nell'annuncio, messaggio alla pagina aziendale), si fa la domanda; altrimenti si prepara la candidatura con la domanda scritta dentro.

**Limiti veri da dichiarare sempre nei testi:** <es. niente laurea, inglese parlato sotto B2>.

## 2. Gli account — sbagliarli è il rischio più grave

| dove | account | uso |
|---|---|---|
| Gmail `u/<n>` (browser di Claude) | <mail candidature> | canale ufficiale di candidatura |
| Gmail `u/<n>` | <mail portali> | avvisi LinkedIn/Indeed, conferme |
| Gmail `u/<n>` | <mail di lavoro, se presente> | **NON APRIRE MAI** |
| LinkedIn, Indeed, … | <mail> | portali |

> Gli indici Gmail cambiano: si verificano ogni volta dal titolo della scheda prima di cercare.

## 3. Regole di scrittura sul tracker

1. Backup prima di ogni scrittura (cartella `Backup_tracker/`).
2. Si lavora su una copia in `/tmp`, annotando lo sha256 del file; prima di ricopiarlo si rilegge lo sha256 sul disco: se è cambiato, un'altra sessione ha scritto → si rifà il lavoro.
3. Mai aprire il file con `data_only=True` (si perdono le formule).
4. Riga nuova = dopo l'ultima riga con la colonna Azienda piena; ID = massimo + 1.
5. Stati ammessi in Candidature: Da mandare, Inviata, Follow-up fatto, In contatto, Colloquio, Offerta, Rifiutata, Silenzio, Ritirata. In Annunci: Candidarsi, Chiarire prima, Valutare, Candidata, Scartato.
6. Canale (una sola parola): Portale, Mail a freddo, Relazione, Contributo, Inbound.

## 4. Errori commessi e corretti — non ripeterli
- <data>: <errore> → <regola nuova>.

## 5. Le prove da citare, in ordine di forza
1. <prova più forte, con link verificabile>
2. <…>

**Paragrafo fisso** (approvato, da inserire parola per parola in ogni testo): vedi `Da_inviare/paragrafo_fisso.md`.

**CV**: i PDF in `CV/`, uno per famiglia di ruoli. Se il CV è scritto in LaTeX (facoltativo):

| voce | valore |
|---|---|
| repository del CV di default | <percorso, es. ~/progetti/cv> |
| file principale | <es. main.tex>; versione inglese, se c'è: <es. main_en.tex> |
| compilazione | <es. latexmk -pdf -interaction=nonstopmode main.tex> |

Le versioni su misura partono dall'ultimo commit di quel repository e cambiano poco: titolo, profilo, ordine delle competenze e dei punti. Mai fatti nuovi.

## 6. Diario — un riquadro datato per ogni giornata, il più recente in cima
> Massimo una dozzina di righe a riquadro: il dettaglio sta nei report. I riquadri più vecchi di due settimane si spostano in `Archivio/STATO_storico.md` (prima si copiano, si rilegge la copia, poi si tolgono); quello che è ancora aperto resta qui.
> ### <GG/MM/AAAA> — <chi: sessione o routine>
> - <cosa è successo, cosa è cambiato nel tracker, scadenze>

## 7. Regole ricavate dall'esperienza
- Nei testi solo fatti verificati o confermati da <NOME>: nessuna esperienza dedotta.
- Prima di scrivere «non ho mai usato X» si controllano progetti e repository.
- Due tentativi falliti non fanno una regola: si scrive cosa si è provato.
- Un solo sollecito dopo 10 giorni lavorativi, nella stessa conversazione.
- Nessun invio, messaggio o modulo senza il sì di <NOME> in chat. Captcha, consensi, password: sempre <NOME>.
