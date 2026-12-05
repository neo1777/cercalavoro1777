# Skill per Claude

| Cartella | Cosa |
| --- | --- |
| [`cercalavoro/`](cercalavoro/) | Il metodo della guida e del kit come skill: cerca e filtra annunci, propone aziende per le mail a freddo (anche dai 587 annunci di `dati/`), prepara candidature e mail, le passa da humanizer, le manda dopo il tuo sì, registra nel tracker, segue esiti e solleciti. Script: `tracker.py` (scrive il tracker con le regole di STATO sez. 3, serve `openpyxl`), `controlla_testo.py` (segnaposto, paragrafo fisso, cifre sotto soglia; solo libreria standard) e `controlla_cv.py` (CV in PDF leggibile dagli ATS, nessun numero nuovo rispetto al CV di default; serve `pdftotext`). Se il tuo CV è in LaTeX, ne fa una versione su misura per annuncio con piccoli aggiustamenti. |
| [`humanizer/`](humanizer/) | Copia invariata di [blader/humanizer](https://github.com/blader/humanizer) (licenza MIT, commit `a32f244`): toglie dai testi gli schemi tipici della scrittura AI. `cercalavoro` la usa su ogni testo prima di chiederti il sì. |
| [`impacchetta.py`](impacchetta.py) | Crea `cercalavoro.zip`: la skill con dentro kit, strumenti, dati, guida e humanizer, pronta da installare. |

## Installazione

Prima crea lo zip, dalla cartella del repository: `python skill/impacchetta.py`. Prende solo i file pubblici del repository: STATO, tracker, CV e PDF restano fuori.

**Claude desktop / Cowork (senza terminale).** Impostazioni → Capacità → Skill → carica `cercalavoro.zip`. Poi apri Cowork sulla tua cartella di lavoro e scrivi «usa cercalavoro: setup».

**Claude Code, qualunque sistema.** Estrai lo zip in `~/.claude/skills/` (su Windows `%USERPROFILE%\.claude\skills\`). Su Linux o macOS, se vuoi che la skill segua gli aggiornamenti del repository, al posto dello zip puoi collegare le cartelle:

```
ln -s "$PWD/skill/cercalavoro" ~/.claude/skills/cercalavoro
ln -s "$PWD/skill/humanizer" ~/.claude/skills/humanizer
```

Serve `openpyxl` (`pip install openpyxl`; in Cowork di solito c'è già). Apri Claude Code nella tua cartella di lavoro, fuori da questo repository, e scrivi `/cercalavoro setup` la prima volta e `/cercalavoro` per il giro del giorno. Per Gmail, LinkedIn e i moduli serve l'estensione Claude in Chrome.

Le regole sono quelle del kit: nessun invio senza il tuo sì, solo fatti veri, nessuna cifra sotto la tua soglia. Per provare gli script: `python skill/cercalavoro/scripts/tracker.py selftest` e `python skill/cercalavoro/scripts/controlla_testo.py selftest`.
