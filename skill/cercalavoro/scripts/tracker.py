# -*- coding: utf-8 -*-
"""
tracker.py — legge e scrive Tracker_candidature.xlsx con le regole di STATO sez. 3:
backup, copia di lavoro in una cartella temporanea, sha256 riletto prima di ricopiare,
mai data_only (le formule restano), riga nuova dopo l'ultima con Azienda piena, ID = massimo + 1,
valori ammessi letti dai menu a tendina del foglio. Serve openpyxl (pip install openpyxl). Stampa JSON.

  python tracker.py FILE find [--link URL] [--azienda A] [--ruolo R]
  python tracker.py FILE add FOGLIO '{"Azienda": "...", "Posizione": "...", ...}' [--forza]
  python tracker.py FILE update FOGLIO ID '{"Stato": "Inviata"}' --nota "fonte del cambio"
  python tracker.py FILE batch '[{"op": "add", "foglio": ..., "campi": {...}},
                                 {"op": "update", "foglio": ..., "id": N, "campi": {...}, "nota": "..."}]'
                                      # più scritture in un solo salvataggio: tutte o nessuna
  python tracker.py FILE due          # «Inviata» da almeno 10 giorni lavorativi: da sollecitare
  python tracker.py FILE riepilogo    # invii, risposte, contatti veri per canale
  python tracker.py FILE aziende [ANNUNCI_LETTI.xlsx] [--ruoli "ai,flutter"] [--soglia 32000] [--solo-remoto] [--max 30]
                                      # aziende dei 587 annunci di dati/ non ancora nel tracker
  python tracker.py radice            # dove sono kit/, strumenti/, dati/ (repository o zip)
  python tracker.py selftest

Le date si passano come AAAA-MM-GG. Esce 3 se un'altra sessione ha scritto il file nel
frattempo (rileggi e rifai), 2 se il file è aperto in Excel/LibreOffice, 1 per un errore di dati.
"""
import datetime as dt, hashlib, json, os, re, shutil, sys, tempfile, urllib.parse
import openpyxl
from controlla_testo import cifre

QUI = os.path.dirname(os.path.realpath(__file__))
CAMBI_DI_STATO = {"Stato", "Decisione"}  # ogni cambio va scritto nelle note con data e fonte
LINK = {"Candidature": "Link annuncio", "Annunci": "Link"}
DATA = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TRACCIAMENTO = re.compile(r"^(utm_.*|trk.*|refid|trackingid|ref|src|origin)$", re.I)


class Errore(Exception):
    def __init__(self, msg, codice=1):
        super().__init__(msg)
        self.codice = codice


def radice():
    """La cartella con kit/, strumenti/ e dati/: risorse/ dentro lo zip, o il repository."""
    for r in (os.path.join(QUI, "..", "risorse"), os.path.join(QUI, "..", "..", "..")):
        if os.path.exists(os.path.join(r, "kit", "00_LEGGIMI.md")):
            return os.path.realpath(r)
    raise Errore("non trovo kit/: indica dov'è il clone di cercalavoro1777")


def sha(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def intestazioni(ws):
    return {c.value: c.column for c in ws[1] if c.value}


def righe(ws):
    h = intestazioni(ws)
    for r in range(2, ws.max_row + 1):
        if ws.cell(r, h["Azienda"]).value not in (None, ""):
            yield r, {k: ws.cell(r, c).value for k, c in h.items()}


def elenchi(ws):
    """Valori ammessi per colonna, dai menu a tendina del foglio: l'unica fonte è il modello del kit."""
    nomi = {c: k for k, c in intestazioni(ws).items()}
    out = {}
    for dv in ws.data_validations.dataValidation:
        if dv.type == "list" and (dv.formula1 or "").startswith('"'):
            for rng in dv.sqref.ranges:
                if rng.min_col in nomi:
                    out[nomi[rng.min_col]] = dv.formula1.strip('"').split(",")
    return out


def giorno(v):
    if isinstance(v, dt.datetime):
        return v.date()
    return v if isinstance(v, dt.date) else None


def basso(s):
    return re.sub(r"\s+", " ", str(s or "")).strip().lower()


def norm_link(u):
    if not u:
        return ""
    p = urllib.parse.urlsplit(str(u).strip())
    q = [(k, v) for k, v in urllib.parse.parse_qsl(p.query) if not TRACCIAMENTO.match(k)]
    return urllib.parse.urlunsplit((p.scheme.lower(), p.netloc.lower(), p.path.rstrip("/"),
                                    urllib.parse.urlencode(q), ""))


def prepara(ws, foglio, campi):
    h, liste, out = intestazioni(ws), elenchi(ws), {}
    for k, v in campi.items():
        if k not in h:
            raise Errore("colonna sconosciuta in %s: %r. Colonne: %s" % (foglio, k, ", ".join(h)))
        if k in liste and v not in liste[k]:
            raise Errore("%s non ammesso: %r. Ammessi: %s" % (k, v, ", ".join(liste[k])))
        out[k] = dt.date.fromisoformat(v) if isinstance(v, str) and DATA.match(v) else v
    return h, out


def metti(cella, v):
    if isinstance(cella.value, str) and cella.value.startswith("="):
        raise Errore("la colonna della cella %s è una formula: non si scrive" % cella.coordinate)
    cella.value = v
    if isinstance(v, dt.date):
        cella.number_format = "DD/MM/YYYY"


def find(wb, link=None, azienda=None, ruolo=None, fogli=tuple(LINK)):
    link, azienda, ruolo = norm_link(link), basso(azienda), basso(ruolo)
    trovati = []
    for foglio in fogli:
        for r, v in righe(wb[foglio]):
            stesso_link = link and norm_link(v.get(LINK[foglio])) == link
            stessa_coppia = azienda and basso(v["Azienda"]) == azienda and (not ruolo or basso(v.get("Posizione")) == ruolo)
            if stesso_link or stessa_coppia:
                trovati.append({"foglio": foglio, "riga": r, "ID": v.get("ID"), "Azienda": v["Azienda"],
                                "Posizione": v.get("Posizione"), "Stato/Decisione": v.get("Stato", v.get("Decisione")),
                                "Note": v.get("Note")})
    return trovati


def add(wb, foglio, campi, forza=False):
    ws = wb[foglio]
    h, campi = prepara(ws, foglio, campi)
    if foglio in LINK and not forza:  # in Colloqui la stessa azienda torna a ogni fase: niente controllo
        doppi = find(wb, campi.get(LINK[foglio]), campi.get("Azienda"), campi.get("Posizione"), (foglio,))
        if doppi:
            raise Errore("già presente in %s (righe %s): usa update, o --forza se è davvero un'altra cosa"
                         % (foglio, [d["riga"] for d in doppi]))
    esistenti = list(righe(ws))
    r = (esistenti[-1][0] if esistenti else 1) + 1
    if "ID" in h and "ID" not in campi:
        campi["ID"] = int(max([v["ID"] for _, v in esistenti if isinstance(v.get("ID"), (int, float))], default=0)) + 1
    for k, v in campi.items():
        metti(ws.cell(r, h[k]), v)
    return {"foglio": foglio, "riga": r, "ID": campi.get("ID")}


def update(wb, foglio, id_, campi, nota=None):
    ws = wb[foglio]
    h, campi = prepara(ws, foglio, campi)
    if CAMBI_DI_STATO & set(campi) and not nota:
        raise Errore("un cambio di stato vuole --nota con la fonte (es. «mail del recruiter»)")
    riga = next(((r, v) for r, v in righe(ws) if v.get("ID") == id_), None)
    if not riga:
        raise Errore("ID %s non trovato in %s" % (id_, foglio))
    r, v = riga
    if nota:
        campi["Note"] = ("%s\n%s: %s" % (v.get("Note") or "", dt.date.today().strftime("%d/%m/%Y"), nota)).strip()
    for k, val in campi.items():
        metti(ws.cell(r, h[k]), val)
    return {"foglio": foglio, "riga": r, "ID": id_, "scritto": sorted(campi)}


def batch(wb, operazioni, forza=False):
    return [add(wb, o["foglio"], o["campi"], forza) if o["op"] == "add"
            else update(wb, o["foglio"], o["id"], o["campi"], o.get("nota")) for o in operazioni]


def piu_giorni_lavorativi(d, n):
    while n:
        d += dt.timedelta(days=1)
        n -= d.weekday() < 5
    return d


def due(wb, oggi=None):
    oggi = oggi or dt.date.today()
    out = []
    for r, v in righe(wb["Candidature"]):
        inviata = giorno(v.get("Data invio"))
        if v.get("Stato") == "Inviata" and inviata and piu_giorni_lavorativi(inviata, 10) <= oggi:
            out.append({"ID": v.get("ID"), "Azienda": v["Azienda"], "Posizione": v.get("Posizione"),
                        "Data invio": inviata.isoformat(), "Canale": v.get("Canale"),
                        "Contatto": v.get("Contatto"), "Note": v.get("Note")})
    return out


def riepilogo(wb):
    # Risposte e contatti veri come li definisce la guida: un colloquio o un'offerta contano come contatto.
    contatto = {"In contatto", "Colloquio", "Offerta"}
    risposta = contatto | {"Rifiutata"}
    tab = {}
    for _, v in righe(wb["Candidature"]):
        if v.get("Stato") in (None, "", "Da mandare"):
            continue
        t = tab.setdefault(v.get("Canale") or "(senza canale)", {"invii": 0, "risposte": 0, "contatti_veri": 0})
        t["invii"] += 1
        t["risposte"] += v["Stato"] in risposta
        t["contatti_veri"] += v["Stato"] in contatto
    for t in tab.values():
        t["risposte_%"] = round(100 * t["risposte"] / t["invii"])
        t["contatti_%"] = round(100 * t["contatti_veri"] / t["invii"])
    return tab


def nome_azienda(s):
    s = re.sub(r"[.,']", "", basso(s))
    return re.sub(r"\s+(srl|spa|srls|sas|snc|italia|italy|group|sb)$", "", s).strip()


def ral_massima(testo):
    """La cifra annua più alta scritta, o None se non c'è (n/d, mensile, «competitive»)."""
    t = basso(testo)
    if "mese" in t or "mensil" in t:
        return None
    return max([c for c in cifre(t) if c >= 10000], default=None)


def remoto(testo):
    t = basso(testo)
    return bool(re.search(r"remot|remote|anywhere", t)) and not re.search(r"ibrid|hybrid|in sede|on.?site", t)


def colonna(v, inizio):
    """Il valore della colonna la cui intestazione comincia con `inizio` (le intestazioni di dati/ sono lunghe)."""
    return next((x for k, x in v.items() if k.startswith(inizio)), None)


def aziende(wb, path_annunci=None, ruoli=None, soglia=None, solo_remoto=False, massimo=30):
    """Aziende che hanno pubblicato annunci nel campo cercato e non sono ancora nel tracker.
    Sono dati vecchi: ogni proposta va riverificata sul sito dell'azienda prima di entrare nella lista."""
    path_annunci = path_annunci or os.path.join(radice(), "dati", "annunci_letti_2026.xlsx")
    gia = {nome_azienda(v["Azienda"]) for f in LINK for _, v in righe(wb[f])}
    parole = [p.strip().lower() for p in (ruoli or "").split(",") if p.strip()]
    gruppi = {}
    for _, v in righe(openpyxl.load_workbook(path_annunci)["Annunci"]):
        chiave, ruolo = nome_azienda(v["Azienda"]), basso(colonna(v, "Ruolo"))
        if chiave in gia or (parole and not any(re.search(r"\b%s\b" % re.escape(p), ruolo) for p in parole)):
            continue
        if solo_remoto and not remoto(colonna(v, "Modalità")):
            continue
        ral = colonna(v, "RAL")
        top = ral_massima(ral)
        if soglia and top is not None and top < soglia:
            continue  # come in kit/06: si esclude solo se il massimo scritto è sotto soglia
        g = gruppi.setdefault(chiave, {"Azienda": v["Azienda"], "annunci": 0, "ruoli": [], "ultimo_visto": "",
                                       "RAL lette": [], "link": ""})
        g["annunci"] += 1
        if colonna(v, "Ruolo") not in g["ruoli"]:
            g["ruoli"].append(colonna(v, "Ruolo"))
        if top:
            g["RAL lette"].append(ral)
        visto = str(colonna(v, "Visto"))
        if visto >= g["ultimo_visto"]:
            g["ultimo_visto"], g["link"] = visto, colonna(v, "Link")
    out = sorted(gruppi.values(), key=lambda g: (g["annunci"], g["ultimo_visto"]), reverse=True)
    for g in out:
        g["ruoli"], g["RAL lette"] = g["ruoli"][:3], g["RAL lette"][:3]
    return out[:massimo]


def leggi(path):
    return openpyxl.load_workbook(path)  # mai data_only=True: si perderebbero le formule


def scrivi(path, modifica):
    cartella, nome = os.path.split(os.path.abspath(path))
    if any(os.path.exists(os.path.join(cartella, n)) for n in (".~lock.%s#" % nome, "~$" + nome)):
        raise Errore("il tracker è aperto in Excel o LibreOffice: chiudilo e riprova", 2)
    prima = sha(path)
    backup = os.path.join(cartella, "Backup_tracker")
    os.makedirs(backup, exist_ok=True)
    base, est = os.path.splitext(nome)
    shutil.copy2(path, os.path.join(backup, "%s_%s%s" % (base, dt.datetime.now().strftime("%Y%m%d-%H%M%S-%f"), est)))
    temp = tempfile.mkdtemp(prefix="tracker_")
    try:  # la copia di lavoro è un tracker con dati personali: non resta in /tmp, comunque vada
        copia = os.path.join(temp, nome)
        shutil.copy2(path, copia)
        wb = leggi(copia)
        esito = modifica(wb)
        wb.save(copia)
        if sha(path) != prima:
            raise Errore("un'altra sessione ha scritto il tracker nel frattempo: rileggi e rifai il lavoro", 3)
        shutil.copy2(copia, path)
        if sha(path) != sha(copia):
            raise Errore("la copia sul disco non coincide: ripristina l'ultimo file in Backup_tracker/", 3)
        return esito
    finally:
        shutil.rmtree(temp, ignore_errors=True)


def selftest():
    cart = tempfile.mkdtemp(prefix="tracker_test_")
    p = os.path.join(cart, "Tracker_candidature.xlsx")
    shutil.copy(os.path.join(radice(), "kit", "02_Tracker_modello.xlsx"), p)  # il modello vero del kit

    def fallisce(f, codice=1):
        try:
            f()
        except Errore as e:
            assert e.codice == codice, (e, codice)
            return
        raise AssertionError("doveva fallire")

    assert "Inbound" in elenchi(leggi(p)["Candidature"])["Canale"], "menu a tendina non letti"
    a = scrivi(p, lambda wb: add(wb, "Candidature", {"Azienda": "Alfa", "Posizione": "Dev", "Stato": "Inviata",
                                                    "Canale": "Mail a freddo", "Data invio": "2026-11-02",
                                                    "Link annuncio": "https://x.example/j/1?utm_source=a"}))
    assert a == {"foglio": "Candidature", "riga": 2, "ID": 1}, a
    b = scrivi(p, lambda wb: add(wb, "Candidature", {"Azienda": "Beta", "Posizione": "Ops", "Stato": "Rifiutata",
                                                    "Canale": "Portale", "Data invio": "2026-11-20"}))
    assert b["riga"] == 3 and b["ID"] == 2, b
    assert leggi(p)["Candidature"].cell(2, 10).value.startswith("="), "formula persa"
    assert find(leggi(p), link="https://x.example/j/1/")[0]["ID"] == 1, "link con tracciamento non riconosciuto"
    assert find(leggi(p), azienda=" alfa ")[0]["ID"] == 1
    fallisce(lambda: scrivi(p, lambda wb: add(wb, "Candidature", {"Azienda": "Alfa", "Posizione": "dev"})))
    fallisce(lambda: scrivi(p, lambda wb: add(wb, "Candidature", {"Azienda": "Gamma", "Stato": "Boh"})))
    fallisce(lambda: scrivi(p, lambda wb: add(wb, "Candidature", {"Azienda": "Gamma", "Giorni": 3, "ID": 9})))
    fallisce(lambda: scrivi(p, lambda wb: update(wb, "Candidature", 1, {"Stato": "In contatto"})))
    assert [d["ID"] for d in due(leggi(p), dt.date(2026, 11, 16))] == [1]  # 02/11 + 10 lavorativi = 16/11
    assert due(leggi(p), dt.date(2026, 11, 13)) == []
    scrivi(p, lambda wb: update(wb, "Candidature", 1, {"Stato": "In contatto"}, "risposta del recruiter"))
    assert "risposta del recruiter" in leggi(p)["Candidature"].cell(2, 17).value
    rie = riepilogo(leggi(p))
    assert rie["Mail a freddo"]["contatti_veri"] == 1 and rie["Portale"]["risposte"] == 1, rie
    for _ in range(2):  # una seconda fase di colloquio con la stessa azienda non è un doppione
        scrivi(p, lambda wb: add(wb, "Colloqui", {"Data": "2026-11-25", "Azienda": "Alfa", "Fase": "HR"}))
    r = scrivi(p, lambda wb: batch(wb, [
        {"op": "add", "foglio": "Annunci", "campi": {"Azienda": "Delta", "Posizione": "AI", "Decisione": "Candidarsi"}},
        {"op": "update", "foglio": "Annunci", "id": 1, "campi": {"Decisione": "Candidata"}, "nota": "inviata"}]))
    assert r[0]["ID"] == 1 and r[1]["scritto"] == ["Decisione", "Note"], r
    prima = sha(p)
    fallisce(lambda: scrivi(p, lambda wb: batch(wb, [  # tutte o nessuna
        {"op": "add", "foglio": "Annunci", "campi": {"Azienda": "Eta"}},
        {"op": "update", "foglio": "Annunci", "id": 99, "campi": {}}])))
    assert sha(p) == prima, "batch fallito ha scritto lo stesso"

    assert ral_massima("35-45k") == 45000 and ral_massima("Corpo: 25.000-40.000 | Campo: nessuna") == 40000
    assert ral_massima("1.600-4.500 al mese") is None and ral_massima("n/d") is None
    assert remoto("Corpo: full remote | Campo: Remote") and not remoto("Campo: ibrido Milano")
    assert nome_azienda("M.C. Engineering Srl") == nome_azienda("MC Engineering") == "mc engineering"
    pa = os.path.join(cart, "annunci_letti.xlsx")
    al = openpyxl.Workbook()
    al.active.title = "Annunci"
    for riga in (["Visto il", "Azienda", "Ruolo", "Modalità (come letta)", "RAL (come letta)", "Fonte", "Link"],
                 ["2026-08-01", "Alfa Srl", "AI Engineer", "Full remote", "n/d", "LinkedIn", "l1"],      # già nel tracker
                 ["2026-08-02", "Theta", "AI Engineer", "Corpo: remoto", "25.000-30.000", "Indeed", "l2"],  # sotto soglia
                 ["2026-08-03", "Epsilon", "Flutter Dev", "Campo: ibrido Milano", "n/d", "Indeed", "l3"],  # non remoto
                 ["2026-08-04", "Zeta", "Retail Specialist", "Remote", "n/d", "Indeed", "l4"],        # "ai" solo dentro una parola
                 ["2026-08-05", "Eta S.p.A.", "AI Engineer", "Remote", "35-45k", "LinkedIn", "l5"],
                 ["2026-09-05", "Eta SpA", "Gen AI Dev", "Full remote", "n/d", "LinkedIn", "l6"]):
        al.active.append(riga)
    al.save(pa)
    az = aziende(leggi(p), pa, "ai,flutter", 32000, True)
    assert [(g["Azienda"], g["annunci"], g["link"]) for g in az] == [("Eta S.p.A.", 2, "l6")], az
    assert aziende(leggi(p), None, "flutter", massimo=1), "dati/ del repository non trovato"
    fallisce(lambda: scrivi(p, lambda wb: open(p, "ab").write(b"x")), 3)  # un'altra sessione scrive in mezzo
    assert len(os.listdir(os.path.join(cart, "Backup_tracker"))) >= 8
    shutil.rmtree(cart)
    return "ok"


def main(argv):
    if argv[:1] == ["selftest"]:
        return selftest()
    if argv[:1] == ["radice"]:
        return radice()
    if len(argv) < 2:
        raise Errore(__doc__)
    path, cmd, resto = argv[0], argv[1], argv[2:]
    opz = {}
    for nome in ("--link", "--azienda", "--ruolo", "--nota", "--ruoli", "--soglia", "--max"):
        if nome in resto:
            i = resto.index(nome)
            opz[nome[2:]] = resto[i + 1]
            del resto[i:i + 2]
    forza, solo_remoto = "--forza" in resto, "--solo-remoto" in resto
    resto = [a for a in resto if a not in ("--forza", "--solo-remoto")]
    if cmd == "aziende":
        return aziende(leggi(path), resto[0] if resto else None, opz.get("ruoli"), int(opz.get("soglia", 0)),
                       solo_remoto, int(opz.get("max", 30)))
    if cmd == "find":
        return find(leggi(path), opz.get("link"), opz.get("azienda"), opz.get("ruolo"))
    if cmd == "due":
        return due(leggi(path))
    if cmd == "riepilogo":
        return riepilogo(leggi(path))
    if cmd == "add":
        return scrivi(path, lambda wb: add(wb, resto[0], json.loads(resto[1]), forza))
    if cmd == "update":
        return scrivi(path, lambda wb: update(wb, resto[0], int(resto[1]), json.loads(resto[2]), opz.get("nota")))
    if cmd == "batch":
        return scrivi(path, lambda wb: batch(wb, json.loads(resto[0]), forza))
    raise Errore("comando sconosciuto: %s\n%s" % (cmd, __doc__))


if __name__ == "__main__":
    try:
        print(json.dumps(main(sys.argv[1:]), ensure_ascii=False, indent=1, default=str))
    except Errore as e:
        print("ERRORE: %s" % e, file=sys.stderr)
        sys.exit(e.codice)
