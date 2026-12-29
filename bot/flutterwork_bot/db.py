# -*- coding: utf-8 -*-
"""Archivio SQLite: messaggi, utenti, stato, bozze, richieste al bot, link, registro azioni.

Il file del database sta in DATI_DIR e non va mai nel repo.
"""
import json
import os
import sqlite3
import time

SCHEMA = """
CREATE TABLE IF NOT EXISTS messaggi (
  chat_id INTEGER, msg_id INTEGER, uid INTEGER, nome TEXT, quando INTEGER,
  testo TEXT, risponde_a INTEGER, tipo TEXT, inoltrato INTEGER DEFAULT 0,
  modificato INTEGER DEFAULT 0, cancellato_dal_bot INTEGER DEFAULT 0,
  PRIMARY KEY (chat_id, msg_id)
);
CREATE TABLE IF NOT EXISTS utenti (
  uid INTEGER PRIMARY KEY, nome TEXT, username TEXT, entrato INTEGER,
  verificato INTEGER DEFAULT 0, avvisi INTEGER DEFAULT 0, optout INTEGER DEFAULT 0,
  fidato INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS stato (chiave TEXT PRIMARY KEY, valore TEXT);
CREATE TABLE IF NOT EXISTS bozze (
  id INTEGER PRIMARY KEY AUTOINCREMENT, testo TEXT, risponde_a INTEGER,
  stato TEXT DEFAULT 'attesa', creata INTEGER, pubblicata_msg INTEGER, regia_msg INTEGER
);
CREATE TABLE IF NOT EXISTS richieste (
  msg_id INTEGER PRIMARY KEY, uid INTEGER, nome TEXT, quando INTEGER, testo TEXT,
  stato TEXT DEFAULT 'nuova', risposta_msg INTEGER, uguale_a INTEGER
);
CREATE TABLE IF NOT EXISTS link (
  msg_id INTEGER, url TEXT, dominio TEXT, annuncio INTEGER, esito TEXT, quando INTEGER,
  PRIMARY KEY (msg_id, url)
);
CREATE TABLE IF NOT EXISTS azioni (
  id INTEGER PRIMARY KEY AUTOINCREMENT, quando INTEGER, tipo TEXT, uid INTEGER, dettaglio TEXT
);
"""


class Archivio:
    def __init__(self, cartella):
        self.percorso = os.path.join(cartella, "flutterwork.sqlite3")
        self.con = sqlite3.connect(self.percorso, check_same_thread=False)
        self.con.row_factory = sqlite3.Row
        self.con.executescript(SCHEMA)
        self.con.commit()

    # ---- stato chiave/valore ----
    def get(self, chiave, predefinito=None):
        r = self.con.execute("SELECT valore FROM stato WHERE chiave=?", (chiave,)).fetchone()
        return json.loads(r["valore"]) if r else predefinito

    def set(self, chiave, valore):
        self.con.execute("INSERT OR REPLACE INTO stato VALUES (?,?)", (chiave, json.dumps(valore)))
        self.con.commit()

    # ---- messaggi ----
    def salva_messaggio(self, chat_id, msg_id, uid, nome, quando, testo, risponde_a, tipo, inoltrato, modificato=False):
        self.con.execute(
            "INSERT OR REPLACE INTO messaggi (chat_id,msg_id,uid,nome,quando,testo,risponde_a,tipo,inoltrato,modificato)"
            " VALUES (?,?,?,?,?,?,?,?,?,?)",
            (chat_id, msg_id, uid, nome, quando, testo, risponde_a, tipo, int(bool(inoltrato)), int(bool(modificato))))
        self.con.commit()

    def segna_cancellato(self, chat_id, msg_id):
        self.con.execute("UPDATE messaggi SET cancellato_dal_bot=1 WHERE chat_id=? AND msg_id=?", (chat_id, msg_id))
        self.con.commit()

    def messaggi_dopo(self, chat_id, msg_id, limite=400):
        return self.con.execute(
            "SELECT m.*, COALESCE(u.optout,0) AS optout FROM messaggi m LEFT JOIN utenti u ON u.uid=m.uid"
            " WHERE m.chat_id=? AND m.msg_id>? ORDER BY m.msg_id LIMIT ?", (chat_id, msg_id, limite)).fetchall()

    def messaggio(self, chat_id, msg_id):
        return self.con.execute("SELECT * FROM messaggi WHERE chat_id=? AND msg_id=?", (chat_id, msg_id)).fetchone()

    def ultimo_messaggio(self, chat_id):
        return self.con.execute("SELECT COALESCE(MAX(msg_id),0) AS n FROM messaggi WHERE chat_id=?", (chat_id,)).fetchone()["n"]

    # ---- utenti ----
    def utente(self, uid):
        return self.con.execute("SELECT * FROM utenti WHERE uid=?", (uid,)).fetchone()

    def aggiorna_utente(self, uid, nome=None, username=None, entrato=None):
        u = self.utente(uid)
        if u is None:
            self.con.execute("INSERT INTO utenti (uid,nome,username,entrato) VALUES (?,?,?,?)",
                             (uid, nome, username, entrato))
        else:
            self.con.execute("UPDATE utenti SET nome=COALESCE(?,nome), username=COALESCE(?,username),"
                             " entrato=COALESCE(entrato,?) WHERE uid=?", (nome, username, entrato, uid))
        self.con.commit()

    def campo_utente(self, uid, campo, valore):
        assert campo in ("verificato", "avvisi", "optout", "fidato", "entrato")
        self.aggiorna_utente(uid)
        self.con.execute("UPDATE utenti SET %s=? WHERE uid=?" % campo, (valore, uid))
        self.con.commit()

    # ---- bozze della sessione ----
    def nuova_bozza(self, testo, risponde_a):
        c = self.con.execute("INSERT INTO bozze (testo,risponde_a,creata) VALUES (?,?,?)",
                             (testo, risponde_a, int(time.time())))
        self.con.commit()
        return c.lastrowid

    def bozza(self, bid):
        return self.con.execute("SELECT * FROM bozze WHERE id=?", (bid,)).fetchone()

    def aggiorna_bozza(self, bid, **campi):
        for k, v in campi.items():
            assert k in ("stato", "pubblicata_msg", "regia_msg")
            self.con.execute("UPDATE bozze SET %s=? WHERE id=?" % k, (v, bid))
        self.con.commit()

    def bozze_in_attesa(self):
        return self.con.execute("SELECT * FROM bozze WHERE stato IN ('attesa','sospesa') ORDER BY id").fetchall()

    # ---- richieste al bot ----
    def nuova_richiesta(self, msg_id, uid, nome, quando, testo, uguale_a=None):
        self.con.execute("INSERT OR IGNORE INTO richieste (msg_id,uid,nome,quando,testo,uguale_a) VALUES (?,?,?,?,?,?)",
                         (msg_id, uid, nome, quando, testo, uguale_a))
        self.con.commit()

    def richieste_aperte(self):
        return self.con.execute("SELECT * FROM richieste WHERE stato='nuova' ORDER BY msg_id").fetchall()

    def richieste_con_risposta(self):
        return self.con.execute("SELECT * FROM richieste WHERE risposta_msg IS NOT NULL").fetchall()

    def richieste_recenti_utente(self, uid, secondi):
        return self.con.execute("SELECT COUNT(*) AS n FROM richieste WHERE uid=? AND quando>=?",
                                (uid, int(time.time()) - secondi)).fetchone()["n"]

    def chiudi_richiesta(self, msg_id, risposta_msg=None, stato="risposta"):
        self.con.execute("UPDATE richieste SET stato=?, risposta_msg=COALESCE(?,risposta_msg) WHERE msg_id=?",
                         (stato, risposta_msg, msg_id))
        self.con.commit()

    # ---- link ----
    def salva_link(self, msg_id, url, dominio, annuncio, esito):
        self.con.execute("INSERT OR REPLACE INTO link VALUES (?,?,?,?,?,?)",
                         (msg_id, url, dominio, int(bool(annuncio)), esito, int(time.time())))
        self.con.commit()

    def link_dopo(self, msg_id):
        return self.con.execute("SELECT * FROM link WHERE msg_id>? ORDER BY msg_id", (msg_id,)).fetchall()

    # ---- registro azioni ----
    def registra(self, tipo, uid=None, dettaglio=""):
        self.con.execute("INSERT INTO azioni (quando,tipo,uid,dettaglio) VALUES (?,?,?,?)",
                         (int(time.time()), tipo, uid, dettaglio[:2000]))
        self.con.commit()
