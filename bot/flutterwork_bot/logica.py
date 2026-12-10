# -*- coding: utf-8 -*-
"""Regole pure, senza rete né Telegram: si provano con i test in tests/."""
import datetime
import re
import time
import unicodedata
import urllib.parse
from collections import defaultdict, deque

# ---------------- link ----------------
URL_RE = re.compile(r"(?i)\b((?:https?://|www\.)[^\s<>\"']+|(?:t\.me|telegram\.me)/[^\s<>\"']+)")


def estrai_link(testo, entita=None, pulsanti=None):
    out = []
    b = (testo or "").encode("utf-16-le")
    for e in entita or []:
        if e.get("type") == "url":
            out.append(b[e["offset"] * 2:(e["offset"] + e["length"]) * 2].decode("utf-16-le"))
        elif e.get("type") == "text_link":
            out.append(e["url"])
    for x in URL_RE.findall(testo or ""):
        if x not in out:
            out.append(x)
    for riga in pulsanti or []:
        for bt in riga:
            if bt.get("url"):
                out.append(bt["url"])
    return [o.rstrip(").,;!?»") for o in out]


def host_di(url):
    u = url if re.match(r"(?i)https?://", url) else "https://" + url
    return (urllib.parse.urlsplit(u).hostname or "").lower().strip(".")


def dominio_registrabile(host):
    parti = host.lower().strip(".").split(".")
    if len(parti) >= 3 and parti[-2] in ("co", "com", "org", "net", "gov", "ac", "edu"):
        return ".".join(parti[-3:])
    return ".".join(parti[-2:])


def in_elenco(host, elenco):
    host = (host or "").lower().strip(".")
    return any(host == d or host.endswith("." + d) for d in elenco)


def sembra_annuncio(url, domini_annunci, parole_percorso):
    """Vero se il link porta a un annuncio di lavoro (portale noto o percorso tipo /jobs/, /careers/)."""
    host = host_di(url)
    if in_elenco(host, domini_annunci):
        return True
    percorso = urllib.parse.urlsplit(url if "://" in url else "https://" + url).path.lower()
    return any(p in percorso for p in parole_percorso)


# ---------------- testo ----------------
def normalizza(testo):
    t = unicodedata.normalize("NFKD", (testo or "").lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9 ]+", " ", t)


def parole(testo):
    return set(w for w in normalizza(testo).split() if len(w) > 2)


def prossimo_giro(orari, ora):
    """Il prossimo orario di giro della sessione dopo «ora» (datetime locale).

    orari: lista di "HH:MM" (config: giri.orari). Restituisce un datetime o None."""
    candidati = []
    for giorni in (0, 1):
        giorno = (ora + datetime.timedelta(days=giorni)).date()
        for o in orari or []:
            try:
                h, m = (int(x) for x in o.split(":"))
            except ValueError:
                continue
            quando = datetime.datetime.combine(giorno, datetime.time(h, m))
            if quando > ora:
                candidati.append(quando)
    return min(candidati) if candidati else None


def quando_leggibile(giro, ora):
    """«oggi alle 14:45» oppure «domani alle 11:45»."""
    giorno = "oggi" if giro.date() == ora.date() else "domani"
    return "%s alle %s" % (giorno, giro.strftime("%H:%M"))


def somiglianza(a, b):
    """Jaccard sulle parole: 1 = stesse parole."""
    pa, pb = parole(a), parole(b)
    if not pa or not pb:
        return 0.0
    return len(pa & pb) / len(pa | pb)


def corrisponde_spam(testo, schemi):
    t = normalizza(testo)
    for s in schemi:
        if re.search(s, t):
            return s
    return None


# ---------------- flood ----------------
class ContaFlood:
    def __init__(self):
        self._t = defaultdict(deque)

    def registra(self, uid, quanti, secondi, adesso=None):
        """Registra un messaggio; vero se l'utente ha superato `quanti` messaggi in `secondi`."""
        adesso = adesso or time.time()
        d = self._t[uid]
        d.append(adesso)
        while d and adesso - d[0] > secondi:
            d.popleft()
        return len(d) > quanti


# ---------------- regia ----------------
def leggi_comando_regia(testo):
    """Comandi della sessione o di neo nella chat di regia.

    /rispondi 712            (riga nuova) testo  -> bozza in risposta al messaggio 712
    /scrivi                  (riga nuova) testo  -> bozza come messaggio nuovo
    Restituisce (comando, argomento, corpo) oppure None.
    """
    if not testo or not testo.startswith("/"):
        return None
    prima, _, corpo = testo.partition("\n")
    parti = prima.split(maxsplit=1)
    comando = parti[0].lower().split("@")[0]
    argomento = parti[1].strip() if len(parti) > 1 else ""
    return comando, argomento, corpo.strip()


def a_pezzi(righe, massimo=3800):
    """Divide le righe del riepilogo in messaggi sotto il limite di Telegram."""
    pezzi, cur = [], ""
    for r in righe:
        if len(r) > massimo:
            r = r[:massimo - 1] + "…"
        if len(cur) + len(r) + 1 > massimo:
            pezzi.append(cur)
            cur = ""
        cur += r + "\n"
    if cur:
        pezzi.append(cur)
    return pezzi


def riga_digest(m, nascondi=False):
    quando = time.strftime("%d/%m %H:%M", time.localtime(m["quando"]))
    rif = " ↩%s" % m["risponde_a"] if m["risponde_a"] else ""
    extra = []
    if m["tipo"] and m["tipo"] != "testo":
        extra.append(m["tipo"])
    if m["inoltrato"]:
        extra.append("inoltrato")
    if m["modificato"]:
        extra.append("modificato")
    if m["cancellato_dal_bot"]:
        extra.append("cancellato dal bot")
    ex = " [%s]" % ", ".join(extra) if extra else ""
    testo = "(non leggibile: l'utente ha scelto di non essere letto)" if nascondi else (m["testo"] or "").replace("\n", " / ")
    return "#%s %s %s%s%s: %s" % (m["msg_id"], quando, m["nome"], rif, ex, testo)


def link_messaggio(chat_id, msg_id):
    """Link pubblico a un messaggio di un supergruppo: t.me/c/<id senza -100>/<msg>."""
    s = str(chat_id)
    if s.startswith("-100"):
        return "https://t.me/c/%s/%s" % (s[4:], msg_id)
    return None


# ---------------- avviso settimanale del foglio annunci ----------------
GIORNI = ["lun", "mar", "mer", "gio", "ven", "sab", "dom"]


def righe_foglio(tsv):
    """Righe del TSV esportato da Google Sheets come dizionari (intestazione = chiavi)."""
    linee = [l for l in (tsv or "").replace("\r", "").split("\n") if l.strip()]
    if not linee:
        return []
    testa = [c.strip() for c in linee[0].split("\t")]
    return [dict(zip(testa, l.split("\t"))) for l in linee[1:]]


def chiave_annuncio(r):
    """Un annuncio è lo stesso se coincidono link, azienda e ruolo (lo stesso link può valere per più ruoli)."""
    return "|".join(normalizza(r.get(k, "")) for k in ("Link", "Azienda", "Ruolo"))


def avviso_dovuto(ora, giorno, orario, ultimo):
    """True se è il momento dell'avviso settimanale: dal giorno e dall'orario fissati in poi,
    una volta per settimana. ora: datetime locale; giorno: "lun".."dom"; orario: "HH:MM";
    ultimo: data ISO (AAAA-MM-GG) dell'ultimo avviso, o None."""
    try:
        g = GIORNI.index(giorno)
        h, m = (int(x) for x in orario.split(":"))
    except (ValueError, AttributeError):
        return False
    inizio = (ora - datetime.timedelta(days=(ora.weekday() - g) % 7)).replace(hour=h, minute=m, second=0, microsecond=0)
    if inizio > ora:
        inizio -= datetime.timedelta(days=7)
    if ora - inizio > datetime.timedelta(days=1):
        return False  # fuori dalla finestra di un giorno: si aspetta la prossima settimana
    return ultimo is None or ultimo < inizio.date().isoformat()
