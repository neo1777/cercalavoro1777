# Scrittura: candidature, mail a freddo, solleciti

Si basa su kit/07, che resta la fonte. Ogni testo per un'azienda segue la stessa sequenza: struttura → humanizer → controlla_testo.py → pacchetto di approvazione.

## Cosa non si tocca mai

- **Il paragrafo fisso** (`Da_inviare/paragrafo_fisso.md`): va inserito parola per parola. Humanizer non lo riscrive. Se l'utente vuole cambiarlo, si fa una versione nuova e la si fa riapprovare.
- **La firma** (`Da_inviare/firma.md`).
- Fatti, nomi, numeri, date, link e la domanda sulla RAL.

## Candidatura

La struttura in 5 parti (150-250 parole) è quella di `<radice>/kit/07_Paragrafo_fisso_e_testi.md`. I limiti da dichiarare sono quelli di STATO sez. 1. Oggetto: «Candidatura <ruolo> · <nome e cognome>», più il codice dell'annuncio se c'è.

## Mail a freddo (120-200 parole)

1. Perché scrivi proprio a loro: il dettaglio vero che hai trovato, detto in modo concreto («ho visto che <prodotto/repo/release>»). Niente lodi.
2. Cosa cerchi, in una riga: ruolo, a tempo indeterminato, nella modalità dei vincoli.
3. Il paragrafo fisso.
4. I limiti veri, in una frase.
5. Una domanda semplice: «assumete per questo tipo di ruolo? se sì, mi farebbe piacere un primo colloquio, anche breve». Poi la firma.

Oggetto corto e concreto, ad esempio «<ruolo>: candidatura spontanea». Niente «opportunità», niente punti esclamativi.

## Sollecito

Il modello di kit/07, uno solo, nella stessa conversazione. La novità vera la citi col suo link.

## Passaggio humanizer (obbligatorio)

1. Togli dal testo il paragrafo fisso e la firma, mettendo al loro posto un marcatore ⟦PF⟧ / ⟦FIRMA⟧. Humanizer non li vede.
2. Applica la skill `humanizer` in **modalità embedded** (restituisce solo il testo finale). Se è installata, invocala con il Skill tool; altrimenti leggi `<radice>/skill/humanizer/SKILL.md` (vedi «Dove lavora» in SKILL.md) e applicala tu. Come **campione di voce** usa il paragrafo fisso: l'ha approvato l'utente ed è scritto con la sua voce.
3. Humanizer è scritta in inglese, ma i suoi schemi valgono anche in italiano. Quelli che compaiono più spesso nelle candidature sono qui sotto. L'elenco delle frasi che `controlla_testo.py` segnala è uno solo: `BROCHURE`, dentro lo script. Se aggiungi una frase alla tabella, aggiungila anche lì.

| Schema humanizer | Come appare in italiano | Cosa fare |
|---|---|---|
| §1 non X ma Y | «non solo … ma anche», «non è X, è Y» | dire Y |
| §2, §13 chiusa enfatica, importanza gonfiata | «Sarebbe per me un'occasione unica», «un passo importante» | togliere |
| §3, §16 frasi da brochure | «la vostra realtà dinamica e innovativa», «a 360 gradi», «valore aggiunto», «sinergie» | dire cosa fa l'azienda |
| §6 terne forzate | «passione, competenza e dedizione» | tenere una cosa vera, con la prova |
| §8 trattini | «—», «–» | punto, virgola, due punti |
| §12 parole tipiche dell'AI | «fondamentale», «cruciale», «approfondire», «valorizzare», «proattivo», «entusiasta» | parola semplice o niente |
| §22 residui da chat | «Spero che questa mail vi trovi bene», «Resto a disposizione per qualsiasi cosa!» | togliere; una chiusa normale («Grazie, buona giornata») va bene |
| kit/07 | «Sono molto interessato alla vostra realtà», emoji, aggettivi | togliere |

4. Rimetti paragrafo fisso e firma al posto dei marcatori, senza modificarli.
5. Ricontrolla a mano, come chiede humanizer: nessun fatto, nome, numero, data o link perso o cambiato. Frasi corte. Lunghezza variata.

## Controllo finale

Salva il testo in un file temporaneo (nella scratchpad, non nella cartella di lavoro) e lancia:

```
python <skill>/scripts/controlla_testo.py /percorso/testo.txt --paragrafo Da_inviare/paragrafo_fisso.md --soglia <RAL_MINIMA> --min 150 --max 250
```

Per le mail a freddo usa `--min 120 --max 200`, per i solleciti nessun minimo. BLOCCA va corretto sempre. AVVISO si valuta: una parola segnalata che fa parte di un nome proprio o di una citazione può restare.

Prima di chiedere il sì controlla anche quello che lo script non vede:

- Ogni affermazione sull'azienda ha una fonte letta oggi.
- Il CV allegato è quello della famiglia di ruoli giusta.
- Le risposte di screening sono vere e coerenti con STATO.
- La domanda per «Chiarire prima» è nel testo, se l'annuncio la richiede.
