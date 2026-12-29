# -*- coding: utf-8 -*-
"""Ponte a file fra il bot e la sessione Claude: niente browser, niente token, niente API.

Il bot e la sessione condividono la cartella DATI_DIR/ponte:

  stato.json      lo scrive il bot a ogni ciclo: è vivo? c'è qualcosa da fare?
  riepilogo.txt   lo stesso testo di /digest, senza spostare il cursore
  entrata/*.json  li scrive la sessione: le azioni che propone
  fatti/          file eseguiti, con accanto l'esito
  errori/         file rifiutati, con accanto il motivo

Regole: dal ponte non si pubblica mai niente nel gruppo. Ogni testo diventa una bozza in
regia e la pubblica neo con il pulsante, anche se l'approvazione è disattivata. Un file si
controlla tutto prima di eseguirlo: se una sola azione non va, non se ne esegue nessuna.
"""
import datetime
import json
import os
import time

MAX_BYTE = 64 * 1024
MAX_AZIONI = 12
MAX_TESTO = 3500   # Telegram si ferma a 4096: resta posto per l'intestazione dell'anteprima
MAX_NOTA = 1000
CAMPI = {
    "rispondi": {"a": int, "testo": str},
    "scrivi": {"testo": str},
    "chiudi": {"richiesta": int},
    "nota": {"testo": str},
    "letto": {"cursore": int},
}


class NonValido(Exception):
    pass


def scrivi_intero(percorso, testo):
    """Chi legge vede il file vecchio o quello nuovo, mai uno a metà."""
    provvisorio = percorso + ".tmp"
    with open(provvisorio, "w", encoding="utf-8", newline="\n") as f:
        f.write(testo)
    os.replace(provvisorio, percorso)


class Ponte:
    def __init__(self, bot):
        self.bot = bot
        self.base = os.path.join(bot.cfg.cartella_dati, "ponte")
        self.entrata, self.fatti, self.errori = (os.path.join(self.base, x) for x in ("entrata", "fatti", "errori"))
        for c in (self.entrata, self.fatti, self.errori):
            os.makedirs(c, exist_ok=True)
        self.ultimo_riepilogo = None

    def ciclo(self):
        self.leggi_entrata()
        self.scrivi_uscita()

    # ---------------- dal bot alla sessione ----------------
    def scrivi_uscita(self):
        b = self.bot
        cursore = b.db.get("cursore_digest", 0) or 0
        righe, ultimo, msgs = b.righe_riepilogo(cursore)
        nuovi = sum(1 for m in msgs if m["uid"] != b.tg.me.get("id"))  # i messaggi del bot non sono lavoro da fare
        note = b.db.get("note_neo", []) or []
        if note:
            righe[-1:-1] = ["\nNOTE DI NEO IN REGIA:"] + [
                "n%d %s%s" % (n["id"], ("(su «%s») " % n["su"]) if n.get("su") else "", n["testo"].replace("\n", " / "))
                for n in note]
        testo = "\n".join(righe) + "\n"
        if testo != self.ultimo_riepilogo:
            scrivi_intero(os.path.join(self.base, "riepilogo.txt"), testo)
            self.ultimo_riepilogo = testo
        aperte = len(b.db.richieste_aperte())
        adesso = int(time.time())
        scrivi_intero(os.path.join(self.base, "stato.json"), json.dumps({
            "aggiornato": adesso,
            "aggiornato_leggibile": datetime.datetime.fromtimestamp(adesso).strftime("%d/%m/%Y %H:%M:%S"),
            "da_fare": bool(nuovi or aperte or note),
            "messaggi_nuovi": nuovi,
            "richieste_aperte": aperte,
            "note_neo": len(note),
            "ultima_nota": max([n["id"] for n in note], default=0),
            "bozze_in_attesa": len(b.db.bozze_in_attesa()),
            "in_silenzio": b.in_silenzio(),
            "cursore": cursore,
            "cursore_nuovo": ultimo,
        }, ensure_ascii=False, indent=1) + "\n")

    # ---------------- dalla sessione al bot ----------------
    def leggi_entrata(self):
        for nome in sorted(os.listdir(self.entrata)):
            percorso = os.path.join(self.entrata, nome)
            if not nome.endswith(".json") or nome.startswith(".") or os.path.islink(percorso) or not os.path.isfile(percorso):
                continue
            if 0 <= time.time() - os.path.getmtime(percorso) < 2:
                continue  # forse è ancora in scrittura: al prossimo ciclo
            self.esegui_file(percorso, nome)

    def esegui_file(self, percorso, nome):
        marca = datetime.datetime.now().strftime("%Y%m%d-%H%M%S_") + nome
        try:
            azioni = self.controlla(percorso)
        except NonValido as e:
            os.replace(percorso, os.path.join(self.errori, marca))
            scrivi_intero(os.path.join(self.errori, marca + ".esito"), "%s\n" % e)
            self.bot.log("ponte: %s rifiutato: %s" % (nome, e))
            self.bot.regia("Ponte: file della sessione rifiutato (%s). Non ho eseguito niente." % e)
            return
        # si sposta PRIMA di eseguire: se il bot cade a metà, al riavvio non ripete le bozze
        os.replace(percorso, os.path.join(self.fatti, marca))
        esiti = []
        for a in azioni:
            try:
                esiti.append(self.esegui(a))
            except Exception as e:  # rete o Telegram: le altre azioni vanno avanti
                esiti.append("%s: ERRORE %s" % (a["tipo"], e))
                self.bot.log("ponte: %s in errore: %s" % (a["tipo"], e))
        scrivi_intero(os.path.join(self.fatti, marca + ".esito"), "\n".join(esiti) + "\n")
        self.bot.log("ponte: %s eseguito (%s)" % (nome, "; ".join(esiti)))

    def controlla(self, percorso):
        if os.path.getsize(percorso) > MAX_BYTE:
            raise NonValido("file troppo grande")
        try:
            with open(percorso, encoding="utf-8-sig") as f:
                dati = json.load(f)
        except (ValueError, UnicodeDecodeError):
            raise NonValido("JSON non leggibile")
        azioni = dati.get("azioni") if isinstance(dati, dict) else None
        if not isinstance(azioni, list) or not azioni:
            raise NonValido("manca l'elenco «azioni»")
        if len(azioni) > MAX_AZIONI:
            raise NonValido("più di %d azioni" % MAX_AZIONI)
        aperte = {r["msg_id"] for r in self.bot.db.richieste_aperte()}
        for i, a in enumerate(azioni, 1):
            tipo = a.get("tipo") if isinstance(a, dict) else None
            if not isinstance(tipo, str) or tipo not in CAMPI:
                raise NonValido("azione %d: tipo non ammesso" % i)
            for campo, classe in CAMPI[tipo].items():
                v = a.get(campo)
                if not isinstance(v, classe) or isinstance(v, bool):
                    raise NonValido("azione %d (%s): campo «%s» mancante o sbagliato" % (i, tipo, campo))
            if "testo" in CAMPI[tipo]:
                massimo = MAX_NOTA if tipo == "nota" else MAX_TESTO
                if not a["testo"].strip() or len(a["testo"]) > massimo:
                    raise NonValido("azione %d (%s): testo vuoto o oltre %d caratteri" % (i, tipo, massimo))
            if tipo == "rispondi" and not self.bot.db.messaggio(self.bot.cfg.gruppo_id, a["a"]):
                raise NonValido("azione %d: il messaggio #%d non è in archivio" % (i, a["a"]))
            if tipo == "chiudi" and a["richiesta"] not in aperte:
                raise NonValido("azione %d: la richiesta #%d non è aperta" % (i, a["richiesta"]))
            if tipo == "letto":
                attuale = self.bot.db.get("cursore_digest", 0) or 0
                if not attuale <= a["cursore"] <= max(attuale, self.bot.db.ultimo_messaggio(self.bot.cfg.gruppo_id)):
                    raise NonValido("azione %d: cursore %d fuori dai messaggi archiviati" % (i, a["cursore"]))
                if not isinstance(a.get("nota", 0), int):
                    raise NonValido("azione %d: «nota» deve essere un numero" % i)
        return azioni

    def esegui(self, a):
        b, tipo = self.bot, a["tipo"]
        if tipo in ("rispondi", "scrivi"):
            bid = b.proponi(a["testo"].strip(), a.get("a") if tipo == "rispondi" else None, sempre_approvazione=True)
            return "%s: bozza b%d" % (tipo, bid)
        if tipo == "chiudi":
            b.db.chiudi_richiesta(a["richiesta"], None, stato="chiusa")
            return "chiudi: #%d" % a["richiesta"]
        if tipo == "nota":
            b.regia(a["testo"].strip())
            return "nota: in regia"
        b.db.set("cursore_digest", a["cursore"])
        fino = a.get("nota", 0)
        b.db.set("note_neo", [n for n in (b.db.get("note_neo", []) or []) if n["id"] > fino])
        return "letto: cursore %d" % a["cursore"]
