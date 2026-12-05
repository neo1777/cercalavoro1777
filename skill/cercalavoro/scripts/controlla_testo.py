# -*- coding: utf-8 -*-
"""
controlla_testo.py — le regole dure del kit su un testo prima di mostrarlo per il sì.
Solo libreria standard.

  python controlla_testo.py TESTO.txt --paragrafo Da_inviare/paragrafo_fisso.md --soglia 32000 [--min 150 --max 250]
  python controlla_testo.py selftest

Blocca (esce 1): segnaposto, paragrafo fisso mancante o ritoccato, cifra sotto soglia vicino a
RAL/€/stipendio, trattini lunghi, emoji. Avvisa senza bloccare: lunghezza fuori misura, frasi
da brochure. Esce 0 se non c'è niente che blocca.
"""
import argparse, re, sys

SEGNAPOSTO = re.compile(r"\[[^\]]*\]|<[^>\n]+>|\bX{3,}\b|\bTODO\b|\{\{|\binserire\b", re.I)
EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿]")
SOLDI = re.compile(r"\b(RAL|€|euro|lord[oi]|retribuzion\w*|stipendi\w*|compens\w*|k€)", re.I)
CIFRA = re.compile(r"(\d{1,3}(?:[.\s']\d{3})+|\d{4,6})(?!\d)|\b(\d{2,3})\s*(k|mila)\b", re.I)
# L'unico elenco delle frasi da evitare (kit/07 e la tabella humanizer di references/scrittura.md).
BROCHURE = ["vostra realtà", "dinamic", "molto interessat", "appassionat", "a 360 gradi", "valore aggiunto",
            "mettermi in gioco", "sinergi", "fondamentale", "cruciale", "non solo", "in un panorama",
            "in continua evoluzione", "spero che questa mail", "colgo l'occasione", "entusias", "proattiv",
            "approfondire", "valorizzare", "occasione unica"]


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


def cifre(testo):
    """Le cifre scritte nel testo, in unità: 35.000, 35000, 35k e 35 mila valgono 35000."""
    return [int(re.sub(r"\D", "", m.group(1))) if m.group(1) else int(m.group(2)) * 1000
            for m in CIFRA.finditer(testo)]


def paragrafo_da_file(testo_md):
    righe = [re.sub(r"^>\s?", "", r) for r in testo_md.splitlines() if not r.lstrip().startswith("#")]
    return norm("\n".join(righe))


def cifre_sotto_soglia(testo, soglia):
    return [c for frase in re.split(r"(?<=[.!?;\n])\s+", testo) if SOLDI.search(frase)
            for c in cifre(frase) if 10000 <= c < soglia]


def controlla(testo, paragrafo=None, soglia=None, minimo=None, massimo=None):
    blocca, avvisa = [], []
    for m in SEGNAPOSTO.finditer(testo):
        blocca.append("segnaposto o nota nel testo: %r" % m.group(0))
    if paragrafo and paragrafo not in norm(testo):
        blocca.append("paragrafo fisso assente o modificato: va incollato parola per parola")
    if soglia:
        for c in cifre_sotto_soglia(testo, soglia):
            blocca.append("cifra sotto la soglia RAL (%d): non si scrive mai" % c)
    if re.search("[—–]", testo):
        blocca.append("trattino lungo (— o –): riscrivi la frase con punto, virgola o due punti")
    if EMOJI.search(testo):
        blocca.append("emoji nel testo")
    parole = len(re.findall(r"\w+", testo))
    if (minimo and parole < minimo) or (massimo and parole > massimo):
        avvisa.append("%d parole (misura attesa %s-%s)" % (parole, minimo or "?", massimo or "?"))
    basso = testo.lower()
    for b in BROCHURE:
        if b in basso and not (paragrafo and b in paragrafo.lower()):
            avvisa.append("frase da brochure o tipica dell'AI: %r" % b)
    return blocca, avvisa


def selftest():
    par = "Lavoro con l'AI ogni giorno: due fix inclusi nella release v1.2."
    buono = "Buongiorno,\nmi candido per il ruolo di sviluppatore.\n\n" + par + "\n\nLa RAL arriva ad almeno 32.000 €?\nGrazie,\nAnna"
    assert controlla(buono, par, 32000) == ([], []), controlla(buono, par, 32000)
    b, _ = controlla(buono.replace("v1.2", "v1.3"), par, 32000)
    assert any("paragrafo" in x for x in b)
    b, _ = controlla(buono + "\nChiedo una RAL di 28.000 euro.", par, 32000)
    assert any("28000" in x for x in b), b
    b, _ = controlla(buono + "\nMi basterebbero 30k lordi.", par, 32000)
    assert any("30000" in x for x in b), b
    assert controlla(buono + "\nHo gestito oltre 1.800 telefonate e 20.000 utenti.", par, 32000)[0] == []
    b, _ = controlla(buono + "\nCordiali saluti, [NOME] — XXX", par, 32000)
    assert len(b) == 3, b
    _, a = controlla(buono + "\nSono molto interessato alla vostra realtà.", par, 32000, 150, 250)
    assert len(a) == 3, a
    assert cifre("35-45k, 30 mila, 40.000") == [45000, 30000, 40000]
    assert paragrafo_da_file("# Paragrafo\n> " + par) == par
    return "ok"


def main(argv):
    if argv[:1] == ["selftest"]:
        print(selftest())
        return 0
    ap = argparse.ArgumentParser(description="Controlla un testo prima di chiedere il sì.")
    ap.add_argument("testo")
    ap.add_argument("--paragrafo")
    for n in ("--soglia", "--min", "--max"):
        ap.add_argument(n, type=int)
    a = ap.parse_args(argv)
    testo = open(a.testo, encoding="utf-8").read()
    par = paragrafo_da_file(open(a.paragrafo, encoding="utf-8").read()) if a.paragrafo else None
    blocca, avvisa = controlla(testo, par, a.soglia, a.min, a.max)
    for b in blocca:
        print("BLOCCA  " + b)
    for x in avvisa:
        print("AVVISO  " + x)
    print("ok" if not blocca else "da correggere prima di chiedere il sì")
    return 1 if blocca else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
