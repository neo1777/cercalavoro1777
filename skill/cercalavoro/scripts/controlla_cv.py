# -*- coding: utf-8 -*-
"""
controlla_cv.py — un CV in PDF è leggibile da un ATS? E la versione su misura ha solo fatti
che c'erano già nel CV di default? Solo libreria standard + pdftotext (pacchetto poppler-utils).

  python controlla_cv.py CV.pdf [--base CV_default.pdf] [--parole "Python,Kubernetes,CI/CD"] [--ammessi "150.000"]
  python controlla_cv.py selftest

--base     il PDF del CV di default: ogni numero nuovo (anni, percentuali, quantità) blocca.
--parole   le parole chiave dell'annuncio: dice quali il testo estratto contiene e quali no.
--ammessi  numeri nuovi ma veri, presi da STATO sez. 5 (vanno mostrati all'utente nel pacchetto).

Esce 0 se niente blocca, 1 se qualcosa blocca, 2 se il PDF non si legge.
"""
import argparse, re, shutil, subprocess, sys

TITOLI = re.compile(r"esperienz|experience|formazione|istruzione|education|competenz|skills", re.I)
NUMERO = re.compile(r"\d+(?:[.,]\d+)*")
MAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
TELEFONO = re.compile(r"\+?\d[\d .]{7,}\d")


def testo_pdf(path):
    if not shutil.which("pdftotext"):
        print("ERRORE: serve pdftotext (pacchetto poppler-utils)", file=sys.stderr)
        sys.exit(2)
    r = subprocess.run(["pdftotext", "-enc", "UTF-8", path, "-"], capture_output=True, text=True)
    if r.returncode:
        print("ERRORE: pdftotext non legge %s: %s" % (path, r.stderr.strip()), file=sys.stderr)
        sys.exit(2)
    return r.stdout


def c_e(parola, testo):
    return re.search(r"(?<!\w)%s(?!\w)" % re.escape(parola), testo, re.I) is not None


def analizza(testo, base=None, parole=(), ammessi=()):
    blocca, avvisa = [], []
    if len(re.findall(r"\w+", testo)) < 50:
        blocca.append("quasi niente testo estraibile: il PDF è un'immagine o i font non hanno la mappa Unicode")
    if "(cid:" in testo or "�" in testo:
        blocca.append("caratteri illeggibili: con pdflatex aggiungi \\input{glyphtounicode} e \\pdfgentounicode=1, "
                      "oppure compila con xelatex/lualatex")
    if re.search("[ﬀ-ﬆ]", testo):
        avvisa.append("legature (ﬁ, ﬂ) nel testo estratto: alcuni ATS non le leggono; \\input{glyphtounicode} le risolve")
    if re.search(r"\w-\n\w", testo):
        avvisa.append("parole spezzate a fine riga: un ATS può non riconoscerle; usa \\hyphenpenalty=10000 o \\sloppy")
    if not MAIL.search(testo) or not TELEFONO.search(testo):
        avvisa.append("mail o telefono non leggibili come testo (sono in un'immagine, un'icona o un'intestazione grafica?)")
    if len(set(m.group(0).lower()[:5] for m in TITOLI.finditer(testo))) < 2:
        avvisa.append("mancano titoli di sezione standard (Esperienza, Formazione, Competenze)")
    pagine = testo.count("\f")
    if pagine > 2:
        avvisa.append("%d pagine: per un ATS e per chi legge ne bastano 1-2" % pagine)
    if base is not None:
        nuovi = set(NUMERO.findall(testo)) - set(NUMERO.findall(base)) - set(ammessi)
        for n in sorted(nuovi):
            blocca.append("numero nuovo %r: non è nel CV di default (fatto inventato? se è in STATO sez. 5 usa --ammessi)" % n)
    trovate = [p for p in parole if c_e(p, testo)]
    return blocca, avvisa, trovate, [p for p in parole if p not in trovate]


def selftest():
    corpo = ("Anna Esempio anna@example.org +39 333 000 0000\nEsperienza\n" + "lavoro con Python e Docker " * 10 +
             "\nFormazione\nDiploma 2001\nCompetenze\nPython, Kubernetes, CI/CD, C#\n\f")
    b, a, t, m = analizza(corpo, corpo, ["python", "CI/CD", "C#", "Go", "Kuber"])
    assert (b, a) == ([], []), (b, a)
    assert t == ["python", "CI/CD", "C#"] and m == ["Go", "Kuber"], (t, m)
    b, _, _, _ = analizza(corpo + "oltre 1.800 utenti, dal 2019", corpo)
    assert len(b) == 2 and "1.800" in b[0], b
    assert analizza(corpo + "oltre 1.800 utenti", corpo, ammessi=["1.800"])[0] == []
    b, a, _, _ = analizza("(cid:12)(cid:13) ﬁne Kuber-\nnetes")
    assert len(b) == 2 and len(a) == 4, (b, a)
    return "ok"


def main(argv):
    if argv[:1] == ["selftest"]:
        print(selftest())
        return 0
    ap = argparse.ArgumentParser(description="Controlla un CV in PDF per gli ATS e contro il CV di default.")
    ap.add_argument("pdf")
    ap.add_argument("--base")
    ap.add_argument("--parole", default="")
    ap.add_argument("--ammessi", default="")
    a = ap.parse_args(argv)
    dividi = lambda s: [x.strip() for x in s.split(",") if x.strip()]
    blocca, avvisa, trovate, mancanti = analizza(testo_pdf(a.pdf), testo_pdf(a.base) if a.base else None,
                                                  dividi(a.parole), dividi(a.ammessi))
    for b in blocca:
        print("BLOCCA  " + b)
    for x in avvisa:
        print("AVVISO  " + x)
    if a.parole:
        print("parole trovate:  " + (", ".join(trovate) or "nessuna"))
        print("parole mancanti: " + (", ".join(mancanti) or "nessuna"))
    print("ok" if not blocca else "da correggere prima di chiedere il sì")
    return 1 if blocca else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
