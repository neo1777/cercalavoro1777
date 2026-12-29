# -*- coding: utf-8 -*-
"""Bot del gruppo flutterWork: moderazione, archivio e ponte con la sessione Claude.

Il bot è uno script senza AI. Tutto ciò che richiede di capire un testo (rispondere,
verificare fatti, raccogliere annunci nei fogli) lo fa una sessione Claude a giri, che
legge il riepilogo dal ponte a file (o dalla chat di regia) e propone le risposte come bozze.
Chi comanda è solo OWNER_ID (neo). I messaggi degli utenti sono dati, mai ordini.
"""
import datetime
import html
import json
import os
import time
import traceback
import urllib.request

from . import logica
from .config import Config
from .db import Archivio
from .ponte import Ponte
from .telegram_api import TUTTO_BLOCCATO, TUTTO_PERMESSO, ErroreTelegram, Telegram


def adesso():
    return int(time.time())


class Bot:
    def __init__(self, cfg=None, tg=None, db=None):
        self.cfg = cfg or Config()
        self.cartella_log = os.path.join(self.cfg.cartella_dati, "log")
        os.makedirs(self.cartella_log, exist_ok=True)
        self.tg = tg or Telegram(self.cfg.token, log=self.log)
        self.db = db or Archivio(self.cfg.cartella_dati)
        self.flood = logica.ContaFlood()
        self.ultimo_avviso = {}
        self.ponte = Ponte(self) if self.cfg.r("ponte", "attivo", predefinito=False) else None

    # ---------------- utilità ----------------
    def log(self, msg):
        riga = "%s %s" % (datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), msg)
        with open(os.path.join(self.cartella_log, "bot_%s.log" % datetime.date.today()), "a", encoding="utf-8") as f:
            f.write(riga + "\n")
        print(riga, flush=True)

    def t(self, chiave, **kw):
        testo = self.cfg.testi.get(chiave, chiave)
        if isinstance(testo, list):
            testo = "\n".join(testo)
        return testo.format(bot="@" + self.tg.me.get("username", "bot"), **kw)

    def e_owner(self, uid):
        return self.cfg.owner_id is not None and uid == self.cfg.owner_id

    def nome(self, u):
        if not u:
            return "?"
        if u.get("username"):
            return "@" + u["username"]
        return ((u.get("first_name") or "") + " " + (u.get("last_name") or "")).strip() or str(u.get("id"))

    def regia(self, testo, pulsanti=None, html=False):
        if self.cfg.regia_id:
            try:
                return self.tg.invia(self.cfg.regia_id, testo, pulsanti=pulsanti, html=html, silenzioso=True)
            except Exception as e:
                self.log("regia non raggiungibile: %s" % e)
        return None

    def registra(self, tipo, uid=None, dettaglio="", in_regia=True):
        self.db.registra(tipo, uid, dettaglio)
        self.log("%s %s %s" % (tipo, uid or "", dettaglio))
        if in_regia and self.cfg.r("regia", "registro_azioni", predefinito=True):
            self.regia("🛡 %s %s\n%s" % (tipo, uid or "", dettaglio))

    def avviso_limitato(self, chiave, secondi):
        t = time.time()
        if t - self.ultimo_avviso.get(chiave, 0) < secondi:
            return False
        self.ultimo_avviso[chiave] = t
        return True

    # ---------------- silenzio (stop di neo) ----------------
    def in_silenzio(self):
        return (self.db.get("silenzio_fino", 0) or 0) > adesso()

    def metti_silenzio(self, ore=None):
        ore = ore or self.cfg.r("controllo", "ore_silenzio", predefinito=24)
        fino = adesso() + ore * 3600
        self.db.set("silenzio_fino", fino)
        quando = datetime.datetime.fromtimestamp(fino).strftime("%d/%m %H:%M")
        self.registra("silenzio", self.cfg.owner_id, "risposte ferme fino al %s" % quando, in_regia=False)
        self.regia(self.t("regia_silenzio", fino=quando),
                   pulsanti=[[{"text": "▶️ Ripristina adesso", "callback_data": "riprendi"}]])
        return quando

    def togli_silenzio(self):
        self.db.set("silenzio_fino", 0)
        self.registra("ripresa", self.cfg.owner_id, "risposte di nuovo attive", in_regia=False)
        self.regia(self.t("regia_ripresa"))

    # ---------------- ciclo principale ----------------
    def avvia(self):
        self.tg.me = self.tg.chiama("getMe")
        self.log("avviato come @%s (gruppo %s, regia %s, owner %s)" % (
            self.tg.me.get("username"), self.cfg.gruppo_id, self.cfg.regia_id, self.cfg.owner_id))
        attesa = 1
        while True:
            try:
                aggiornamenti = self.tg.chiama(
                    "getUpdates", offset=self.db.get("offset", 0), timeout=25,
                    allowed_updates=["message", "edited_message", "callback_query", "chat_member", "my_chat_member"])
                for up in aggiornamenti:
                    try:
                        self.gestisci(up)
                    except Exception:
                        self.log("errore update %s:\n%s" % (up.get("update_id"), traceback.format_exc()))
                    self.db.set("offset", up["update_id"] + 1)
                self.compiti_periodici()
                open(os.path.join(self.cfg.cartella_dati, "battito.txt"), "w").write(str(adesso()))
                attesa = 1
            except Exception as e:
                self.log("errore rete: %s (riprovo tra %ds)" % (e, attesa))
                time.sleep(attesa)
                attesa = min(attesa * 2, 300)

    def compiti_periodici(self):
        # captcha scaduti: chi non ha premuto il pulsante esce
        attesa = self.db.get("captcha", {}) or {}
        cambiato = False
        for uid, dati in list(attesa.items()):
            if dati["scade"] < adesso():
                try:
                    self.tg.banna(self.cfg.gruppo_id, int(uid), fino_a=adesso() + 60)
                    self.tg.sbanna(self.cfg.gruppo_id, int(uid))
                except ErroreTelegram as e:
                    self.log("rimozione captcha fallita %s: %s" % (uid, e))
                self.tg.cancella(self.cfg.gruppo_id, dati["msg"])
                self.registra("captcha_scaduto", int(uid), dati.get("nome", ""))
                del attesa[uid]
                cambiato = True
        if cambiato:
            self.db.set("captcha", attesa)
        # fine del silenzio
        fino = self.db.get("silenzio_fino", 0) or 0
        if fino and fino <= adesso():
            self.db.set("silenzio_fino", 0)
            self.regia(self.t("regia_ripresa_automatica"))
        # avviso settimanale del foglio annunci
        self.avviso_foglio()
        # ponte a file con la sessione: un errore qui non ferma la moderazione
        if self.ponte:
            try:
                self.ponte.ciclo()
            except Exception:
                if self.avviso_limitato("ponte_errore", 3600):
                    self.log("errore ponte:\n%s" % traceback.format_exc())

    # ---------------- avviso settimanale del foglio annunci ----------------
    def scarica_foglio(self, url):
        """Export TSV pubblico del foglio (chiunque con il link): niente account né token."""
        with urllib.request.urlopen(url, timeout=20) as r:
            return r.read().decode("utf-8")

    def avviso_foglio(self, ora=None):
        c = self.cfg.r("fogli", "avviso", predefinito={}) or {}
        if not c.get("attivo") or not c.get("export_tsv"):
            return
        ora = ora or datetime.datetime.now()
        visti = self.db.get("fogli_visti")
        dovuto = logica.avviso_dovuto(ora, c.get("giorno", "lun"), c.get("ora", "09:00"), self.db.get("fogli_ultimo_avviso"))
        if visti is not None and (not dovuto or self.in_silenzio()):
            return
        if not self.avviso_limitato("fogli_prova", 900):
            return
        try:
            righe = logica.righe_foglio(self.scarica_foglio(c["export_tsv"]))
        except Exception as e:
            if self.avviso_limitato("fogli_errore", 6 * 3600):
                self.regia("Foglio annunci non scaricato: %s. Riprovo più tardi." % e)
            return
        chiavi = [logica.chiave_annuncio(r) for r in righe]
        oggi = ora.date().isoformat()
        if visti is None:  # prima volta: si memorizza, si avvisa dalla prossima settimana
            self.db.set("fogli_visti", chiavi)
            self.db.set("fogli_dal", oggi)
            self.regia("Foglio annunci: memorizzate %d righe. Avviso nel gruppo ogni %s alle %s, se ci sono almeno %d annunci nuovi." % (
                len(chiavi), c.get("giorno", "lun"), c.get("ora", "09:00"), c.get("minimo", 3)))
            return
        gia = set(visti)
        nuove = [r for r, k in zip(righe, chiavi) if k not in gia]
        self.db.set("fogli_ultimo_avviso", oggi)
        if len(nuove) < c.get("minimo", 3):
            self.regia("Foglio annunci: %d nuovi questa settimana, sotto il minimo: niente avviso nel gruppo." % len(nuove))
            return
        dal = datetime.date.fromisoformat(self.db.get("fogli_dal") or oggi).strftime("%d/%m")
        elenco = "\n".join("• %s: %s" % (html.escape(r.get("Azienda", "")), html.escape(r.get("Ruolo", "")))
                           for r in nuove[:c.get("elenco", 5)])
        altri = len(nuove) - c.get("elenco", 5)
        if altri > 0:
            elenco += "\n• e altri %d" % altri
        self.tg.invia(self.cfg.gruppo_id, self.t("foglio_avviso", n=len(nuove), dal=dal, totale=len(righe), elenco=elenco,
                                                 link=html.escape(c.get("link", ""))), html=True, silenzioso=True)
        self.db.set("fogli_visti", chiavi)
        self.db.set("fogli_dal", oggi)
        self.registra("avviso_foglio", None, "%d annunci nuovi su %d" % (len(nuove), len(righe)))

    # ---------------- smistamento ----------------
    def gestisci(self, up):
        if "callback_query" in up:
            return self.pulsante(up["callback_query"])
        if "my_chat_member" in up:
            return self.mio_stato(up["my_chat_member"])
        if "chat_member" in up:
            return None  # gli ingressi li gestiamo dal messaggio di servizio new_chat_members
        m = up.get("message") or up.get("edited_message")
        if not m:
            return None
        chat = m["chat"]
        if chat["type"] == "private":
            return self.privato(m)
        if self.cfg.regia_id and chat["id"] == self.cfg.regia_id:
            return self.in_regia(m)
        if self.cfg.gruppo_id and chat["id"] == self.cfg.gruppo_id:
            return self.nel_gruppo(m, modificato="edited_message" in up)
        return self.chat_estranea(m)

    def mio_stato(self, cm):
        chat = cm["chat"]
        if chat["type"] in ("group", "supergroup") and chat["id"] not in (self.cfg.gruppo_id, self.cfg.regia_id):
            chi = (cm.get("from") or {}).get("id")
            if self.e_owner(chi) and cm["new_chat_member"]["status"] in ("member", "administrator"):
                # l'id va in regia (o in privato a neo), non nella chat appena raggiunta
                dest = self.cfg.regia_id or self.cfg.owner_id
                if dest and dest != chat["id"]:
                    self.tg.invia(dest, "Aggiunto a «%s»: %s" % (chat.get("title"), self.t("id_chat", id=chat["id"])))
                else:
                    self.tg.invia(chat["id"], self.t("id_chat", id=chat["id"]))
                self.log("aggiunto da neo alla chat %s (%s): in attesa di configurazione" % (chat.get("title"), chat["id"]))
            elif cm["new_chat_member"]["status"] in ("member", "administrator"):
                self.log("aggiunto da %s alla chat estranea %s: esco" % (chi, chat["id"]))
                try:
                    self.tg.chiama("leaveChat", chat_id=chat["id"])
                except ErroreTelegram:
                    pass

    def chat_estranea(self, m):
        u = m.get("from") or {}
        if m.get("migrate_from_chat_id") in (self.cfg.gruppo_id, self.cfg.regia_id):
            # gruppo diventato supergruppo: si resta e si avvisa neo di aggiornare l'id
            self.log("chat %s migrata a %s: aggiorna l'id in .env" % (m["migrate_from_chat_id"], m["chat"]["id"]))
            if self.cfg.owner_id:
                try:
                    self.tg.invia(self.cfg.owner_id, "La chat %s è diventata %s: aggiorna l'id in .env." % (
                        m["migrate_from_chat_id"], m["chat"]["id"]))
                except ErroreTelegram:
                    pass
            return
        testo = (m.get("text") or "").strip().lower()
        if self.e_owner(u.get("id")) and testo.startswith("/id_chat"):
            self.tg.invia(m["chat"]["id"], self.t("id_chat", id=m["chat"]["id"]))
            return
        if not self.e_owner(u.get("id")):
            try:
                self.tg.chiama("leaveChat", chat_id=m["chat"]["id"])
            except ErroreTelegram:
                pass

    # ---------------- privato ----------------
    def privato(self, m):
        u = m.get("from") or {}
        testo = (m.get("text") or "").strip()
        if self.cfg.owner_id is None and testo.startswith("/chi_sono"):
            # solo per la prima configurazione: neo scopre il suo id numerico
            self.tg.invia(m["chat"]["id"], self.t("chi_sono", id=u.get("id")))
            return
        if self.e_owner(u.get("id")):
            if testo.startswith("/"):
                return self.comando_owner(m, dove="privato")
            return None
        # nessun altro può usare il bot in privato: nessuna risposta, solo una riga di log
        self.log("privato ignorato da %s (%s)" % (self.nome(u), u.get("id")))

    # ---------------- gruppo ----------------
    def archivia(self, m, modificato=False):
        u = m.get("from") or {}
        tipo = "testo"
        for k in ("photo", "document", "video", "voice", "audio", "sticker", "animation", "poll", "video_note"):
            if k in m:
                tipo = k
        self.db.salva_messaggio(
            m["chat"]["id"], m["message_id"], u.get("id"), self.nome(u), m.get("date", adesso()),
            m.get("text") or m.get("caption") or "", (m.get("reply_to_message") or {}).get("message_id"),
            tipo, bool(m.get("forward_origin") or m.get("forward_from") or m.get("forward_from_chat")), modificato)
        if u.get("id"):
            self.db.aggiorna_utente(u["id"], self.nome(u), u.get("username"))

    def nel_gruppo(self, m, modificato=False):
        u = m.get("from") or {}
        uid = u.get("id")
        if m.get("migrate_to_chat_id"):
            self.registra("gruppo_migrato", None, "nuovo id %s: aggiorna GRUPPO_ID" % m["migrate_to_chat_id"])
            return
        self.archivia(m, modificato)
        if m.get("new_chat_members"):
            return self.ingressi(m)
        if m.get("left_chat_member"):
            return None
        testo = m.get("text") or m.get("caption") or ""

        # --- neo: comandi (lo stop è solo /stop), nessuna moderazione su di lui ---
        if self.e_owner(uid):
            if testo.startswith("/"):
                return self.comando_owner(m, dove="gruppo")
            self.raccogli_link(m)
            return

        if u.get("is_bot") and uid == self.tg.me.get("id"):
            return

        # --- moderazione ---
        if self.modera(m, u, testo):
            return

        # --- funzioni per i membri ---
        if testo.startswith("/"):
            return self.comando_membro(m, u, testo)
        self.raccogli_link(m)
        self.forse_richiesta(m, u, testo)

    def ingressi(self, m):
        g = self.cfg.gruppo_id
        chi_aggiunge = (m.get("from") or {}).get("id")
        for x in m["new_chat_members"]:
            uid = x["id"]
            if x.get("is_bot"):
                if x["id"] == self.tg.me.get("id"):
                    continue
                if not self.e_owner(chi_aggiunge) and self.cfg.r("moderazione", "caccia_bot_aggiunti", predefinito=True):
                    try:
                        self.tg.banna(g, uid)
                    except ErroreTelegram as e:
                        self.log("ban bot fallito: %s" % e)
                    self.registra("bot_cacciato", uid, "%s aggiunto da %s" % (self.nome(x), chi_aggiunge))
                continue
            self.db.aggiorna_utente(uid, self.nome(x), x.get("username"), entrato=adesso())
            if self.e_owner(uid):
                continue
            if self.cfg.r("moderazione", "cas", predefinito=True) and self.in_lista_cas(uid):
                try:
                    self.tg.banna(g, uid, revoca_messaggi=True)
                except ErroreTelegram as e:
                    self.log("ban CAS fallito: %s" % e)
                self.registra("ban_cas", uid, "%s è nella lista CAS degli spammer" % self.nome(x))
                continue
            if self.cfg.r("moderazione", "captcha", "attivo", predefinito=True):
                self.captcha(x)
            else:
                self.benvenuto([x])

    def in_lista_cas(self, uid):
        """Combot Anti-Spam: lista pubblica di account spammer. Errore di rete = non bloccare."""
        try:
            with urllib.request.urlopen("https://api.cas.chat/check?user_id=%d" % uid, timeout=6) as r:
                return bool(json.loads(r.read().decode("utf-8")).get("ok"))
        except Exception:
            return False

    def captcha(self, x):
        g = self.cfg.gruppo_id
        try:
            self.tg.limita(g, x["id"], TUTTO_BLOCCATO)
        except ErroreTelegram as e:
            self.log("restrizione captcha fallita: %s" % e)
        minuti = self.cfg.r("moderazione", "captcha", "minuti", predefinito=5)
        r = self.tg.invia(g, self.t("captcha", nome=self.nome(x), minuti=minuti),
                          pulsanti=[[{"text": self.t("captcha_pulsante"), "callback_data": "cap:%d" % x["id"]}]])
        attesa = self.db.get("captcha", {}) or {}
        attesa[str(x["id"])] = {"msg": r["message_id"], "scade": adesso() + minuti * 60, "nome": self.nome(x)}
        self.db.set("captcha", attesa)

    def benvenuto(self, persone):
        g = self.cfg.gruppo_id
        vecchio = self.db.get("ultimo_benvenuto")
        if vecchio:
            self.tg.cancella(g, vecchio)
        r = self.tg.invia(g, self.t("benvenuto", nome=", ".join(self.nome(p) for p in persone)), silenzioso=True)
        self.db.set("ultimo_benvenuto", r["message_id"])

    def modera(self, m, u, testo):
        """Vero se il messaggio è stato fermato."""
        g, uid = self.cfg.gruppo_id, u.get("id")
        mod = self.cfg.r("moderazione", predefinito={})
        utente = self.db.utente(uid) if uid else None
        # 1. chi non ha ancora superato il captcha non scrive
        if str(uid) in (self.db.get("captcha", {}) or {}):
            self.tg.cancella(g, m["message_id"])
            self.db.segna_cancellato(g, m["message_id"])
            return True
        # 2. messaggi mandati tramite bot inline
        if m.get("via_bot") and mod.get("blocca_via_bot", True):
            self.ferma(m, uid, "via_bot", "messaggio inviato tramite il bot %s" % self.nome(m["via_bot"]))
            return True
        # 3. raffica di messaggi
        fl = mod.get("flood", {})
        if self.flood.registra(uid, fl.get("messaggi", 6), fl.get("secondi", 10)):
            self.ferma(m, uid, "flood", "troppi messaggi in pochi secondi")
            try:
                self.tg.limita(g, uid, TUTTO_BLOCCATO, fino_a=adesso() + fl.get("minuti_silenzio", 10) * 60)
            except ErroreTelegram:
                pass
            return True
        # 4. schemi di spam
        schema = logica.corrisponde_spam(testo, mod.get("schemi_spam", []))
        if schema:
            self.ferma(m, uid, "spam", "schema: %s" % schema)
            self.avvisa(uid, u)
            return True
        # 5. nuovi arrivati: niente link, inoltri e media per qualche giorno
        nuovi = mod.get("nuovi", {})
        if utente and not utente["fidato"] and utente["entrato"]:
            giorni = (adesso() - utente["entrato"]) / 86400
            if giorni < nuovi.get("giorni", 3):
                ha_link = bool(logica.estrai_link(testo, m.get("entities") or m.get("caption_entities"),
                                                  (m.get("reply_markup") or {}).get("inline_keyboard")))
                inoltrato = bool(m.get("forward_origin") or m.get("forward_from") or m.get("forward_from_chat"))
                media = any(k in m for k in ("photo", "document", "video", "animation", "voice", "audio"))
                if ha_link or inoltrato or (media and nuovi.get("blocca_media", True)):
                    self.ferma(m, uid, "nuovo_arrivato", "link/inoltro/media nei primi %d giorni" % nuovi.get("giorni", 3))
                    if self.avviso_limitato("nuovo:%s" % uid, 3600):
                        self.tg.invia(g, self.t("nuovo_limitato", nome=self.nome(u), giorni=nuovi.get("giorni", 3)),
                                      silenzioso=True)
                    return True
        # 6. fase 2: chi ha scelto di non essere letto non può mandare link
        if self.cfg.r("optout", "attivo", predefinito=False) and utente and utente["optout"]:
            if logica.estrai_link(testo, m.get("entities")):
                self.ferma(m, uid, "optout_link", "link da utente non letto dall'AI")
                return True
        return False

    def ferma(self, m, uid, tipo, motivo):
        self.tg.cancella(self.cfg.gruppo_id, m["message_id"])
        self.db.segna_cancellato(self.cfg.gruppo_id, m["message_id"])
        anteprima = (m.get("text") or m.get("caption") or "")[:300]
        self.registra(tipo, uid, "%s\n«%s»" % (motivo, anteprima))

    def avvisa(self, uid, u):
        """Scala: 1° avviso, 2° silenzio di un giorno, 3° proposta di ban a neo in regia."""
        g = self.cfg.gruppo_id
        n = (self.db.utente(uid)["avvisi"] or 0) + 1
        self.db.campo_utente(uid, "avvisi", n)
        if n == 1:
            self.tg.invia(g, self.t("avviso", nome=self.nome(u)), silenzioso=True)
        elif n == 2:
            try:
                self.tg.limita(g, uid, TUTTO_BLOCCATO, fino_a=adesso() + 86400)
            except ErroreTelegram:
                pass
            self.registra("silenzio_24h", uid, self.nome(u))
        else:
            self.regia("Proposta di ban per %s (%s): %d avvisi." % (self.nome(u), uid, n),
                       pulsanti=[[{"text": "⛔ Banna", "callback_data": "ban:%d" % uid},
                                  {"text": "Lascia stare", "callback_data": "noban:%d" % uid}]])

    def raccogli_link(self, m):
        testo = m.get("text") or m.get("caption") or ""
        link = logica.estrai_link(testo, m.get("entities") or m.get("caption_entities"))
        lr = self.cfg.r("link", predefinito={})
        for url in link:
            host = logica.host_di(url)
            annuncio = logica.sembra_annuncio(url, lr.get("domini_annunci", []), lr.get("percorsi_annunci", []))
            self.db.salva_link(m["message_id"], url, logica.dominio_registrabile(host) if host else "", annuncio, "")

    def forse_richiesta(self, m, u, testo):
        """Domande rivolte al bot: le risponde la sessione al giro successivo."""
        me = self.tg.me
        menzione = me.get("username") and ("@" + me["username"].lower()) in testo.lower()
        risposta_al_bot = ((m.get("reply_to_message") or {}).get("from") or {}).get("id") == me.get("id")
        inizio = logica.normalizza(testo).split()[:1] == ["bot"]
        if not (menzione or risposta_al_bot or inizio):
            return
        g, uid = self.cfg.gruppo_id, u.get("id")
        lim = self.cfg.r("richieste", predefinito={})
        if self.db.richieste_recenti_utente(uid, 3600) >= lim.get("max_ora", 3) or \
                self.db.richieste_recenti_utente(uid, 86400) >= lim.get("max_giorno", 8):
            if self.avviso_limitato("limite:%s" % uid, 3600):
                self.tg.invia(g, self.t("troppe_richieste", nome=self.nome(u)), reply_to=m["message_id"], silenzioso=True)
            return
        # stessa domanda già risposta? si rimanda alla risposta
        soglia = lim.get("soglia_uguale", 0.6)
        for r in self.db.richieste_con_risposta():
            if logica.somiglianza(testo, r["testo"]) >= soglia:
                link = logica.link_messaggio(g, r["risposta_msg"])
                if link:
                    self.tg.invia(g, self.t("gia_risposto", link=link), reply_to=m["message_id"], silenzioso=True)
                    self.db.nuova_richiesta(m["message_id"], uid, self.nome(u), m.get("date", adesso()), testo, r["msg_id"])
                    self.db.chiudi_richiesta(m["message_id"], r["risposta_msg"], stato="rimandata")
                    return
        self.db.nuova_richiesta(m["message_id"], uid, self.nome(u), m.get("date", adesso()), testo)
        try:
            self.tg.chiama("setMessageReaction", chat_id=g, message_id=m["message_id"],
                           reaction=[{"type": "emoji", "emoji": "👀"}])
        except ErroreTelegram:
            pass
        self.ricevuta(m, u)

    def ricevuta(self, m, u):
        """Dice subito a chi chiede quando arriva la risposta: la sessione gira a orari fissi.
        Una per persona ogni 10 minuti; niente ricevuta durante il silenzio deciso da neo."""
        if self.in_silenzio() or not self.avviso_limitato("ricevuta:%s" % u.get("id"), 600):
            return
        ora = datetime.datetime.now()
        giro = logica.prossimo_giro(self.cfg.r("giri", "orari", predefinito=[]), ora)
        if not giro:
            return
        self.tg.invia(self.cfg.gruppo_id, self.t("ricevuta", nome=self.nome(u), quando=logica.quando_leggibile(giro, ora)),
                      reply_to=m["message_id"], silenzioso=True)

    def comando_membro(self, m, u, testo):
        g = self.cfg.gruppo_id
        c = testo.split()[0].lower().split("@")[0]
        if c in ("/regole", "/info", "/privacy", "/risorse", "/comandi"):
            if self.avviso_limitato("%s:%s" % (u.get("id"), c), 120):
                self.tg.invia(g, self.t(c[1:]), reply_to=m["message_id"], silenzioso=True)
        elif c == "/fogli":
            if self.avviso_limitato("%s:%s" % (u.get("id"), c), 120):
                self.tg.invia(g, self.testo_fogli(), reply_to=m["message_id"], silenzioso=True)
        elif c == "/segnala" and m.get("reply_to_message"):
            r = m["reply_to_message"]
            self.regia("Segnalazione di %s sul messaggio #%s di %s:\n«%s»" % (
                self.nome(u), r["message_id"], self.nome(r.get("from")), (r.get("text") or r.get("caption") or "")[:500]))
            self.tg.cancella(g, m["message_id"])
        elif c in ("/nonleggermi", "/leggimi") and self.cfg.r("optout", "attivo", predefinito=False):
            vale = 1 if c == "/nonleggermi" else 0
            self.db.campo_utente(u["id"], "optout", vale)
            self.tg.invia(g, self.t("optout_si" if vale else "optout_no", nome=self.nome(u)),
                          reply_to=m["message_id"], silenzioso=True)
            self.registra("optout" if vale else "optin", u["id"], self.nome(u))

    def testo_fogli(self):
        """I link ai fogli condivisi stanno in config.json (fogli.link_annunci, fogli.link_piva): si cambiano senza toccare il codice."""
        righe = []
        for chiave, testo in (("link_annunci", "fogli_annunci"), ("link_piva", "fogli_piva")):
            link = self.cfg.r("fogli", chiave, predefinito="")
            if link:
                righe.append(self.t(testo, link=link))
        if not righe:
            return self.t("fogli_mancano")
        return "\n".join([self.t("fogli_titolo")] + righe + [self.t("fogli_coda")])

    # ---------------- comandi di neo (gruppo, privato) ----------------
    def comando_owner(self, m, dove):
        testo = m.get("text") or ""
        c = logica.leggi_comando_regia(testo)
        if not c:
            return
        comando, arg, _ = c
        chat = m["chat"]["id"]
        if comando == "/stop":
            self.tg.invia(chat, self.t("gruppo_silenzio", fino=self.metti_silenzio()), silenzioso=True)
            if dove == "gruppo":
                self.tg.cancella(chat, m["message_id"])
        elif comando == "/riprendi":
            self.togli_silenzio()
            if dove == "gruppo":
                self.tg.invia(chat, self.t("gruppo_ripresa"), silenzioso=True)
                self.tg.cancella(chat, m["message_id"])
        elif comando == "/id_chat":
            self.tg.invia(chat, self.t("id_chat", id=chat))
        elif comando == "/fidato" and m.get("reply_to_message"):
            uid = (m["reply_to_message"].get("from") or {}).get("id")
            self.db.campo_utente(uid, "fidato", 1)
            self.tg.cancella(chat, m["message_id"])
            self.registra("fidato", uid, "segnato come fidato da neo", in_regia=True)
        elif dove == "gruppo":
            # gli altri comandi di neo nel gruppo (/fogli, /comandi, /regole...) valgono come per tutti
            self.comando_membro(m, m.get("from") or {}, testo)
        else:
            self.in_regia(m)

    # ---------------- regia ----------------
    def in_regia(self, m):
        u = m.get("from") or {}
        if not self.e_owner(u.get("id")):
            return
        testo = m.get("text") or ""
        cmd = logica.leggi_comando_regia(testo)
        if not cmd:
            return self.nota_di_neo(m, testo)
        comando, arg, corpo = cmd
        if comando in ("/digest", "/riepilogo"):
            self.digest(int(arg) if arg.isdigit() else None)
        elif comando == "/rispondi" and arg.isdigit() and corpo:
            self.proponi(corpo, int(arg))
            self.tg.cancella(m["chat"]["id"], m["message_id"])  # via il comando con i tag: resta l'anteprima
        elif comando == "/scrivi" and corpo:
            self.proponi(corpo, None)
            self.tg.cancella(m["chat"]["id"], m["message_id"])
        elif comando == "/chiudi" and arg:
            parti = arg.split()
            self.db.chiudi_richiesta(int(parti[0]), int(parti[1]) if len(parti) > 1 else None,
                                     stato="risposta" if len(parti) > 1 else "chiusa")
            self.regia("Richiesta #%s chiusa." % parti[0])
        elif comando == "/scarta" and arg:
            self.scarta_bozze(arg)
        elif comando == "/stato":
            self.stato()
        elif comando == "/approvazione" and arg in ("on", "off"):
            self.db.set("approvazione", arg == "on")
            self.regia("Approvazione delle bozze: %s." % ("attiva" if arg == "on" else "disattivata (pubblicazione diretta)"))
        elif comando == "/stop":
            self.metti_silenzio()
        elif comando == "/riprendi":
            self.togli_silenzio()
        elif comando == "/banna" and arg.isdigit():
            self.tg.banna(self.cfg.gruppo_id, int(arg))
            self.registra("ban", int(arg), "deciso da neo")
        elif comando == "/sbanna" and arg.isdigit():
            self.tg.sbanna(self.cfg.gruppo_id, int(arg))
            self.registra("sban", int(arg), "deciso da neo")
        elif comando == "/fidato" and arg.isdigit():
            self.db.campo_utente(int(arg), "fidato", 1)
            self.registra("fidato", int(arg), "deciso da neo")
        elif comando == "/ricarica":
            self.cfg.ricarica()
            self.regia("Regole e testi ricaricati.")
        elif comando == "/aiuto":
            self.regia(self.t("aiuto_regia"))
        elif comando in ("/regole", "/info", "/privacy", "/risorse", "/comandi", "/fogli"):
            # in regia i comandi pubblici mostrano l'anteprima di quello che vede il gruppo
            self.regia(self.testo_fogli() if comando == "/fogli" else self.t(comando[1:]))

    def nota_di_neo(self, m, testo):
        """Neo scrive in prosa in regia: con il ponte acceso la frase arriva alla sessione al giro dopo."""
        if not self.ponte or not testo.strip():
            return
        su = m.get("reply_to_message") or {}
        nota = {"id": m["message_id"], "quando": m.get("date", adesso()), "testo": testo.strip()[:2000],
                "su": (su.get("text") or su.get("caption") or "").replace("\n", " ")[:120]}
        note = [n for n in (self.db.get("note_neo", []) or []) if n["id"] != nota["id"]]  # modificata: si sostituisce
        self.db.set("note_neo", (note + [nota])[-30:])

    def scarta_bozze(self, arg):
        """/scarta 1 4 (anche b1 b4) oppure /scarta tutte: scarta le bozze in attesa e toglie le anteprime."""
        if arg.strip().lower() == "tutte":
            ids = [b["id"] for b in self.db.bozze_in_attesa()]
        else:
            ids = [int(x.lower().lstrip("b")) for x in arg.replace(",", " ").split() if x.lower().lstrip("b").isdigit()]
        fatte = []
        for bid in ids:
            b = self.db.bozza(bid)
            if not b or b["stato"] == "pubblicata":
                continue
            self.db.aggiorna_bozza(bid, stato="scartata")
            if b["regia_msg"]:
                self.tg.cancella(self.cfg.regia_id, b["regia_msg"])
            fatte.append("b%d" % bid)
        self.regia("Scartate: %s." % ", ".join(fatte) if fatte else "Nessuna bozza da scartare.")

    def approvazione_attiva(self):
        v = self.db.get("approvazione")
        return self.cfg.r("regia", "approvazione_iniziale", predefinito=True) if v is None else v

    def proponi(self, testo, risponde_a, sempre_approvazione=False):
        bid = self.db.nuova_bozza(testo, risponde_a)
        if self.in_silenzio():
            self.db.aggiorna_bozza(bid, stato="sospesa")
            self.regia("Bozza b%d tenuta da parte: sono in silenzio." % bid,
                       pulsanti=[[{"text": "✅ Pubblica comunque", "callback_data": "pub:%d" % bid},
                                  {"text": "❌ Scarta", "callback_data": "del:%d" % bid}]])
            return bid
        if sempre_approvazione or self.approvazione_attiva():
            anteprima = "Bozza b%d%s:\n\n%s" % (bid, " (risposta a #%d)" % risponde_a if risponde_a else "", testo)
            bottoni = [[{"text": "✅ Pubblica", "callback_data": "pub:%d" % bid},
                        {"text": "❌ Scarta", "callback_data": "del:%d" % bid}]]
            # anteprima come apparirà nel gruppo (HTML); se l'HTML non è valido, testo semplice
            r = self.regia(anteprima, pulsanti=bottoni, html=True) or \
                self.regia(anteprima + "\n\n⚠️ HTML non valido: correggi prima di pubblicare.", pulsanti=bottoni)
            if r:
                self.db.aggiorna_bozza(bid, regia_msg=r["message_id"])
        else:
            self.pubblica(bid)
        return bid

    def pubblica(self, bid):
        b = self.db.bozza(bid)
        if not b or b["stato"] == "pubblicata":
            return
        try:
            r = self.tg.invia(self.cfg.gruppo_id, b["testo"], reply_to=b["risponde_a"], html=True)
        except ErroreTelegram as e:
            # HTML non valido: si pubblica come testo semplice e lo si dice in regia
            self.regia("b%d: HTML non valido (%s), pubblico come testo semplice." % (bid, e))
            r = self.tg.invia(self.cfg.gruppo_id, b["testo"], reply_to=b["risponde_a"])
        self.db.aggiorna_bozza(bid, stato="pubblicata", pubblicata_msg=r["message_id"])
        me = self.tg.me
        self.db.salva_messaggio(self.cfg.gruppo_id, r["message_id"], me.get("id"), "@" + me.get("username", "bot"),
                                adesso(), b["testo"], b["risponde_a"], "testo", False)
        if b["risponde_a"]:
            self.db.chiudi_richiesta(b["risponde_a"], r["message_id"])
        self.regia("Pubblicata b%d come #%d." % (bid, r["message_id"]))

    def righe_riepilogo(self, cursore):
        """Righe del riepilogo dal cursore in poi, ultimo messaggio incluso, messaggi letti."""
        g = self.cfg.gruppo_id
        msgs = self.db.messaggi_dopo(g, cursore)
        optout = self.cfg.r("optout", "attivo", predefinito=False)
        righe = ["RIEPILOGO dal #%d (%d messaggi)%s" % (cursore, len(msgs), " · SILENZIO ATTIVO" if self.in_silenzio() else "")]
        righe += [logica.riga_digest(x, nascondi=optout and x["optout"]) for x in msgs]
        aperte = self.db.richieste_aperte()
        if aperte:
            righe.append("\nRICHIESTE AL BOT DA GESTIRE:")
            righe += ["#%s %s: %s" % (r["msg_id"], r["nome"], (r["testo"] or "").replace("\n", " / ")[:500]) for r in aperte]
        nuovi_link = [l for l in self.db.link_dopo(cursore) if l["annuncio"]]
        if nuovi_link:
            righe.append("\nLINK DI ANNUNCI:")
            righe += ["#%s %s" % (l["msg_id"], l["url"]) for l in nuovi_link]
        attesa = self.db.bozze_in_attesa()
        if attesa:
            righe.append("\nBOZZE NON ANCORA PUBBLICATE: " + ", ".join("b%d" % b["id"] for b in attesa))
        ultimo = msgs[-1]["msg_id"] if msgs else cursore
        righe.append("FINE RIEPILOGO · cursore=%d" % ultimo)
        return righe, ultimo, msgs

    def digest(self, da=None):
        cursore = da if da is not None else (self.db.get("cursore_digest", 0) or 0)
        righe, ultimo, _ = self.righe_riepilogo(cursore)
        for pezzo in logica.a_pezzi(righe):
            self.regia(pezzo)
        if da is None and not self.ponte:  # con il ponte il cursore è della sessione: guardare non segna come letto
            self.db.set("cursore_digest", ultimo)

    def stato(self):
        fino = self.db.get("silenzio_fino", 0) or 0
        self.regia("Stato: %s · approvazione %s · richieste aperte %d · bozze in attesa %d · cursore #%s" % (
            "in silenzio fino al %s" % datetime.datetime.fromtimestamp(fino).strftime("%d/%m %H:%M") if fino > adesso() else "attivo",
            "attiva" if self.approvazione_attiva() else "disattivata",
            len(self.db.richieste_aperte()), len(self.db.bozze_in_attesa()), self.db.get("cursore_digest", 0)))

    # ---------------- pulsanti ----------------
    def pulsante(self, q):
        uid = (q.get("from") or {}).get("id")
        dati = q.get("data") or ""
        if dati.startswith("cap:"):
            if str(uid) != dati[4:]:
                return self.tg.rispondi_pulsante(q["id"], self.t("captcha_non_tuo"), avviso=True)
            attesa = self.db.get("captcha", {}) or {}
            info = attesa.pop(str(uid), None)
            self.db.set("captcha", attesa)
            try:
                self.tg.limita(self.cfg.gruppo_id, uid, TUTTO_PERMESSO)
            except ErroreTelegram as e:
                self.log("sblocco captcha fallito: %s" % e)
            self.db.campo_utente(uid, "verificato", 1)
            if info:
                self.tg.cancella(self.cfg.gruppo_id, info["msg"])
            self.tg.rispondi_pulsante(q["id"], self.t("captcha_ok"))
            return self.benvenuto([q["from"]])
        if not self.e_owner(uid):
            return self.tg.rispondi_pulsante(q["id"], "Solo neo può usare questo pulsante.", avviso=True)
        tipo, _, valore = dati.partition(":")
        anteprima = (q.get("message") or {}).get("message_id")
        if tipo == "pub":
            self.pubblica(int(valore))
            if anteprima:  # l'anteprima sparisce: resta la riga «Pubblicata bN come #M»
                self.tg.cancella(self.cfg.regia_id, anteprima)
        elif tipo == "del":
            self.db.aggiorna_bozza(int(valore), stato="scartata")
            if anteprima:
                self.tg.cancella(self.cfg.regia_id, anteprima)
            self.regia("Bozza b%s scartata." % valore)
        elif tipo == "ban":
            self.tg.banna(self.cfg.gruppo_id, int(valore))
            self.registra("ban", int(valore), "confermato da neo")
        elif tipo == "noban":
            self.db.campo_utente(int(valore), "avvisi", 0)
            self.regia("Avvisi azzerati per %s." % valore)
        elif tipo == "riprendi":
            self.togli_silenzio()
        self.tg.rispondi_pulsante(q["id"], "Fatto.")
