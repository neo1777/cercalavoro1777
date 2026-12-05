# CV su misura da LaTeX, leggibile dagli ATS

Vale quando STATO sez. 5 indica un repository LaTeX del CV. Altrimenti si usa il PDF in `CV/` della famiglia di ruoli giusta.

Il CV di default è quello dell'**ultimo commit** di quel repository. Nel repository del CV non si scrive mai: niente modifiche, commit o push. Si lavora su una copia.

## Il CV di default, una volta per commit

```
R=<repository di STATO>; H=$(git -C "$R" rev-parse --short HEAD)
B=CV/su_misura/_default_$H
[ -d "$B" ] || { mkdir -p "$B" && git -C "$R" archive HEAD | tar -x -C "$B" && (cd "$B" && <compilazione di STATO> && latexmk -c); }
python <skill>/scripts/controlla_cv.py "$B/<main>.pdf"
```

Se il controllo trova problemi del modello (testo non estraibile, mail o telefono non leggibili, parole spezzate, titoli di sezione non standard), proponi all'utente **una volta** come sistemare il suo repository, con le regole ATS qui sotto. La correzione la fa lui o la approva lui. Non si cambia il modello candidatura per candidatura.

## Per ogni candidatura

1. **Parole chiave**: da 5 a 15 termini presi dall'annuncio letto (titolo del ruolo, requisiti, stack), scritti come li scrive l'annuncio. Per una mail a freddo prendi lo stack che l'azienda dichiara sul suo sito; se non è chiaro, allega il CV di default.
2. **Confronto** con `controlla_cv.py "$B/<main>.pdf" --parole "…"`. Ogni parola finisce in uno di tre gruppi:
   - **c'è già**: va messa più in vista, con l'ortografia dell'annuncio;
   - **è vera ma manca nel CV** (la trovi in STATO sez. 5 o nei repository dell'utente): può entrare tra le competenze o nel profilo, ma solo se l'utente la conferma nel pacchetto;
   - **non è vera**: non entra. Va nella parte «i requisiti, onestamente» della candidatura (kit/07).
3. **Copia**: `D=CV/su_misura/<AAAA-MM-GG>_<Azienda>_<Ruolo>; mkdir -p "$D" && git -C "$R" archive HEAD | tar -x -C "$D"`.
4. **Modifiche ammesse**, solo queste:
   - il titolo sotto il nome diventa il ruolo dell'annuncio, solo se è un lavoro che l'utente fa davvero;
   - il profilo: 2-4 righe riscritte per mettere davanti quello che l'annuncio chiede. Passano da humanizer in modalità embedded, con le parole chiave bloccate;
   - le competenze: ordine, e nomi scritti come nell'annuncio. Sigla e forma estesa compaiono una volta sola, per esempio «GitLab CI (CI/CD)»;
   - i punti elenco: ordine dentro ogni esperienza. Quelli meno pertinenti si possono nascondere commentandoli con `%`; non se ne aggiungono;
   - la lingua: se l'annuncio è in inglese e il repository ha la versione inglese (STATO), si usa quella. Il CV non si traduce al volo.
5. **Vietato**:
   - esperienze, date, aziende, titoli di ruoli passati, numeri, certificazioni o livelli di lingua che il CV di default non ha;
   - parole chiave nascoste (testo bianco, corpo minuscolo);
   - cambiare impaginazione, modello o pacchetti.

   Nei termini presi dall'annuncio fai l'escape dei caratteri speciali di LaTeX: `C#` → `C\#`, `R&D` → `R\&D`, `%` → `\%`, `_` → `\_`.
6. **Compila** dentro `$D` col comando di STATO, poi `latexmk -c`. Chiama il PDF `<Nome>_<Cognome>_CV_<Ruolo>.pdf`, senza il nome dell'azienda: il file può essere inoltrato. Se la compilazione fallisce due volte, allega il CV di default e dillo nel pacchetto.
7. **Controlla**: `python <skill>/scripts/controlla_cv.py "$D/<pdf>" --base "$B/<main>.pdf" --parole "…" [--ammessi "…"]`.
   - BLOCCA: si corregge sempre. Un numero nuovo blocca. Se è vero e viene da STATO sez. 5, passalo con `--ammessi` e mostralo all'utente.
   - Parole mancanti: vanno bene se non sono vere. Riportale nel pacchetto.
8. **Nel pacchetto** di quella voce: il percorso del PDF; il diff delle sole righe cambiate (`git diff --no-index --word-diff "$B/<main>.tex" "$D/<main>.tex"`); le parole trovate e quelle mancanti. Il sì dell'utente vale anche per il CV. Se dopo il sì cambi il CV, rimostra il diff.
9. **Dopo l'invio**: in «Materiali inviati» del tracker va il percorso del PDF su misura. La cartella `$D` resta come prova di cosa è stato mandato; `CV/` è già nel `.gitignore` del repository.

## Regole ATS (per il modello di default)

- Una sola colonna. Niente `multicol`, `paracol`, `minipage` affiancate o tabelle per il contenuto: molti ATS le leggono nell'ordine sbagliato.
- Titoli di sezione standard: Esperienza, Formazione, Competenze (in inglese: Experience, Education, Skills).
- Nome, mail, telefono e link scritti come testo nel corpo della pagina. Non solo icone, non solo nell'intestazione o nel piè di pagina.
- PDF con testo vero e mappa Unicode: con pdflatex `\input{glyphtounicode}` e `\pdfgentounicode=1`; altrimenti xelatex o lualatex con fontspec.
- Niente sillabazione delle parole chiave: `\hyphenpenalty=10000`.
- Date in un solo formato, per esempio «2018-oggi» o «03/2018-oggi».
- Metadati del PDF compilati: `\hypersetup{pdftitle={CV <Nome Cognome>}, pdfauthor={<Nome Cognome>}}`.
- 1-2 pagine.
