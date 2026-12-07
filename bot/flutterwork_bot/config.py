# -*- coding: utf-8 -*-
"""Configurazione: segreti da variabili d'ambiente o file /run/secrets, regole da config.json.

Nel repo ci sono solo config.example.json e .env.example: i segreti non passano mai da qui.
"""
import json
import os

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _segreto(nome, obbligatorio=True):
    """Legge un segreto: prima il file <NOME>_FILE (Docker secret), poi la variabile <NOME>."""
    f = os.environ.get(nome + "_FILE")
    if f and os.path.isfile(f):
        valore = open(f, encoding="utf-8").read().strip()
    else:
        valore = os.environ.get(nome, "").strip()
    if obbligatorio and not valore:
        raise SystemExit("Manca %s (vedi .env.example)." % nome)
    return valore


def _intero(nome, predefinito=None):
    v = os.environ.get(nome, "").strip()
    if not v:
        return predefinito
    try:
        return int(v)
    except ValueError:
        raise SystemExit("%s deve essere un numero (id Telegram), trovato: %r" % (nome, v))


class Config:
    def __init__(self, percorso_regole=None, percorso_testi=None):
        self.token = _segreto("BOT_TOKEN")
        # Chi comanda: l'id numerico Telegram di neo. Finché non è impostato, il bot
        # accetta /chi_sono in privato per scoprirlo, e nient'altro.
        self.owner_id = _intero("OWNER_ID")
        self.gruppo_id = _intero("GRUPPO_ID")
        self.regia_id = _intero("REGIA_ID")
        self.cartella_dati = os.environ.get("DATI_DIR", os.path.join(BASE, "dati"))
        os.makedirs(self.cartella_dati, exist_ok=True)
        pr = percorso_regole or os.environ.get("REGOLE_FILE") or self._primo_esistente("config.json", "config.example.json")
        pt = percorso_testi or os.environ.get("TESTI_FILE") or self._primo_esistente("testi.json")
        self.regole = json.load(open(pr, encoding="utf-8"))
        self.testi = json.load(open(pt, encoding="utf-8"))
        self.percorso_regole, self.percorso_testi = pr, pt

    @staticmethod
    def _primo_esistente(*nomi):
        for n in nomi:
            p = os.path.join(BASE, n)
            if os.path.isfile(p):
                return p
        raise SystemExit("Non trovo %s in %s" % (" né ".join(nomi), BASE))

    def ricarica(self):
        self.regole = json.load(open(self.percorso_regole, encoding="utf-8"))
        self.testi = json.load(open(self.percorso_testi, encoding="utf-8"))

    def r(self, *chiavi, predefinito=None):
        """Valore annidato delle regole: cfg.r('moderazione', 'flood', 'messaggi')."""
        x = self.regole
        for k in chiavi:
            if not isinstance(x, dict) or k not in x:
                return predefinito
            x = x[k]
        return x
