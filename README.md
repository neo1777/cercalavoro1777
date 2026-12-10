# cercalavoro1777

Un metodo, dei file modello e qualche strumento per cercare lavoro con un assistente AI (Claude, ma si adatta ad altri). Lo usi tu, sul tuo PC, con il tuo abbonamento, quando vuoi.

Nasce dalla ricerca di lavoro di [neo1777](https://github.com/neo1777) (agosto-novembre 2026) e dal gruppo Telegram flutterWork, dove è stato proposto di farne un progetto aperto da migliorare insieme.

## Cosa c'è

| Cartella | Contenuto |
| --- | --- |
| [`guida/`](guida/) | La guida: setup, routine, flusso di una candidatura, numeri veri, errori fatti, cosa fare nelle prime settimane dopo aver perso il lavoro. In Markdown e PDF. |
| [`kit/`](kit/) | I file modello da copiare e adattare: memoria (`STATO`), tracker Excel, prompt delle routine, paragrafo fisso, prompt per farsi intervistare. Circa un'ora per metterli in piedi. |
| [`strumenti/`](strumenti/) | `verifica_link.py`: controlla un link (annuncio, modulo, sito) prima di aprirlo o condividerlo. Solo Python standard. |
| [`dati/`](dati/) | `annunci_letti_2026.xlsx`: 587 annunci letti tra luglio e novembre 2026 (azienda, ruolo, modalità e RAL come scritte, fonte, link). Molti saranno chiusi: è un punto di partenza, non una lista aggiornata. |
| [`skill/`](skill/) | La skill `cercalavoro` per Claude Code: il metodo in forma eseguibile (candidature, mail a freddo, esiti, tracker), con [humanizer](https://github.com/blader/humanizer) sui testi. Nessun invio senza il tuo sì. |
| [`bot/`](bot/) | Il bot del gruppo flutterWork: moderazione senza AI e ponte con una sessione di Claude che risponde con le fonti. Tutto il funzionamento, privacy compresa, è spiegato nel suo README. |
| [`esperimenti/`](esperimenti/) | Il racconto del bot provato nel gruppo e spento lo stesso giorno: cosa è andato storto e cosa ne è nato. |

## Come si parte

1. Leggi la [guida](guida/guida.md) (15 minuti).
2. Copia la cartella `kit/` sul tuo PC e segui `kit/00_LEGGIMI.md`.
3. Apri il tuo assistente AI su quella cartella e chiedigli: «Leggi STATO e il tracker, poi fammi le domande che ti servono per completare i vincoli e il paragrafo fisso».

Se non sai in che ambito cercare, parti da [`kit/08_Prompt_intervista.md`](kit/08_Prompt_intervista.md).
Prima di un colloquio o di un'offerta, la [`kit/09_Scheda_azienda.md`](kit/09_Scheda_azienda.md) aiuta a capire com'è l'azienda con dati pubblici.

## Principi

- **Decidi tu.** L'assistente cerca, filtra, scrive e registra; nessun invio parte senza il tuo sì.
- **Solo fatti veri.** Nelle candidature niente esperienze dedotte o numeri non verificati.
- **Numeri prima delle opinioni.** Un registro con i canali (portali, mail a freddo, contatti) dice cosa funziona davvero.
- **Privacy.** I tuoi file restano sul tuo PC: questo progetto non raccoglie niente e non manda niente a chi lo mantiene. Alcune cose però escono, ed è giusto saperlo: ciò che dai al tuo assistente AI va al servizio che lo fornisce, con le sue regole; `verifica_link.py` contatta i siti che controlla e, per i domini non noti, chiede da quanto esistono a un servizio pubblico ([dettagli](SECURITY.md#che-cosa-lo-strumento-contatta)); e se usi la skill `cercalavoro`, le mail e i moduli che l'assistente manda dal tuo browser, sempre e solo dopo il tuo sì. L'eccezione è il [bot del gruppo flutterWork](bot/): se scrivi nel gruppo, i tuoi messaggi finiscono nell'archivio sul PC di neo1777, e una sessione di Claude ne legge il riepilogo ([privacy del bot](bot/README.md#privacy)). Non copiare nei tuoi testi i link e i risultati di altri (compresi quelli negli esempi).

## Contribuire

Sono benvenuti: correzioni, prompt migliori, numeri da altri percorsi, strumenti piccoli e verificabili. Vedi [CONTRIBUTING.md](CONTRIBUTING.md).

## Licenza

[MIT](LICENSE): usa, copia, modifica, anche per altri. Nessuna garanzia: è un aiuto, non una consulenza.
