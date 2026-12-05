# -*- coding: utf-8 -*-
"""
impacchetta.py — crea cercalavoro.zip: la skill con dentro kit, strumenti, dati, guida e humanizer,
da caricare in Claude desktop (Impostazioni → Capacità → Skill) o da estrarre in ~/.claude/skills/.
Solo libreria standard. Prende solo i file che git conosce o non ignora: niente STATO.md, tracker, CV.

  python skill/impacchetta.py [destinazione.zip]
"""
import fnmatch, json, os, subprocess, sys, zipfile

RADICE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RISORSE = ("kit/", "strumenti/", "dati/", "guida/guida.md", "esperimenti/", "skill/humanizer/")


def main(dest="cercalavoro.zip"):
    os.chdir(RADICE)
    # Si prendono solo i file che git conosce o non ignora: è questo che tiene fuori STATO.md, tracker e CV.
    # Senza git (per esempio il repository scaricato come ZIP da GitHub) non si indovina: ci si ferma.
    try:
        file = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard"],
                              capture_output=True, text=True, check=True).stdout.splitlines()
    except (OSError, subprocess.CalledProcessError):
        sys.exit("impacchetta.py ha bisogno di git e di un clone del repository (git clone "
                 "https://github.com/neo1777/cercalavoro1777): senza, non sa quali file sono tuoi "
                 "e quali del kit, e non rischia di mettere nello zip il tuo STATO, il tracker o i CV.")
    vietati = json.load(open(".dati-personali.json", encoding="utf-8"))["file_vietati"]
    voci = []
    for f in sorted(file):
        if not os.path.isfile(f) or any(fnmatch.fnmatch(os.path.basename(f), v) for v in vietati):
            continue
        if f.startswith("skill/cercalavoro/"):
            voci.append((f, "cercalavoro/" + f[len("skill/cercalavoro/"):]))
        elif f.startswith(RISORSE):
            voci.append((f, "cercalavoro/risorse/" + f))
    assert any(a == "cercalavoro/SKILL.md" for _, a in voci), "manca skill/cercalavoro/SKILL.md"
    assert any(a.endswith("risorse/kit/00_LEGGIMI.md") for _, a in voci), "manca il kit"
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        for f, a in voci:
            z.write(f, a)
    print("%s: %d file" % (os.path.abspath(dest), len(voci)))


if __name__ == "__main__":
    main(os.path.abspath(sys.argv[1])) if len(sys.argv) > 1 else main()
