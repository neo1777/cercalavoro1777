# -*- coding: utf-8 -*-
"""Test senza rete: un finto Telegram registra le chiamate. Si lanciano con
python -m unittest discover -s tests   (dalla cartella bot/)"""
import json
import os
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from flutterwork_bot import logica  # noqa: E402
from flutterwork_bot.bot import Bot  # noqa: E402
from flutterwork_bot.db import Archivio  # noqa: E402

NEO, GRUPPO, REGIA, BOT_ID = 111, -1001234567890, -1009999, 999


class FintoTelegram:
    def __init__(self):
        self.me = {"id": BOT_ID, "username": "flutterWorkAssistenteBot", "is_bot": True}
        self.chiamate = []
        self.n = 5000

    def _ok(self, metodo, **par):
        self.chiamate.append((metodo, par))
        self.n += 1
        return {"message_id": self.n}

    def chiama(self, metodo, **par):
        return self._ok(metodo, **par)

    def invia(self, chat_id, testo, **kw):
        return self._ok("sendMessage", chat_id=chat_id, text=testo, **kw)

    def cancella(self, chat_id, message_id):
        self._ok("deleteMessage", chat_id=chat_id, message_id=message_id)
        return True

    def limita(self, chat_id, user_id, permessi, fino_a=None):
        return self._ok("restrictChatMember", chat_id=chat_id, user_id=user_id)

    def banna(self, chat_id, user_id, fino_a=None, revoca_messaggi=False):
        return self._ok("banChatMember", chat_id=chat_id, user_id=user_id)

    def sbanna(self, chat_id, user_id):
        return self._ok("unbanChatMember", chat_id=chat_id, user_id=user_id)

    def rispondi_pulsante(self, *a, **k):
        self._ok("answerCallbackQuery")

    def metodi(self):
        return [c[0] for c in self.chiamate]

    def testi(self, chat=None):
        return [p.get("text", "") for m, p in self.chiamate if m == "sendMessage" and (chat is None or p.get("chat_id") == chat)]


class FintaConfig:
    def __init__(self, cartella):
        import json
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.token = "x"
        self.owner_id, self.gruppo_id, self.regia_id = NEO, GRUPPO, REGIA
        self.cartella_dati = cartella
        self.regole = json.load(open(os.path.join(base, "config.example.json"), encoding="utf-8"))
        self.testi = json.load(open(os.path.join(base, "testi.json"), encoding="utf-8"))

    def r(self, *chiavi, predefinito=None):
        x = self.regole
        for k in chiavi:
            if not isinstance(x, dict) or k not in x:
                return predefinito
            x = x[k]
        return x

    def ricarica(self):
        pass


def msg(mid, uid, testo, chat=GRUPPO, **extra):
    m = {"message_id": mid, "date": int(time.time()), "chat": {"id": chat, "type": "supergroup"},
         "from": {"id": uid, "username": "u%d" % uid, "first_name": "U"}, "text": testo}
    m.update(extra)
    return {"update_id": mid, "message": m}


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.tg = FintoTelegram()
        self.bot = Bot(cfg=FintaConfig(self.dir), tg=self.tg, db=Archivio(self.dir))
        self.bot.in_lista_cas = lambda uid: False
        # utente già nel gruppo da tempo
        self.bot.db.aggiorna_utente(222, "@u222", "u222", entrato=int(time.time()) - 30 * 86400)


class TestLogica(unittest.TestCase):
    def test_prossimo_giro(self):
        import datetime as dt
        orari = ["11:45", "14:45", "23:15"]
        ora = dt.datetime(2026, 12, 10, 12, 0)
        self.assertEqual(logica.prossimo_giro(orari, ora), dt.datetime(2026, 12, 10, 14, 45))
        self.assertEqual(logica.quando_leggibile(logica.prossimo_giro(orari, ora), ora), "oggi alle 14:45")
        tardi = dt.datetime(2026, 12, 10, 23, 30)
        self.assertEqual(logica.quando_leggibile(logica.prossimo_giro(orari, tardi), tardi), "domani alle 11:45")
        self.assertIsNone(logica.prossimo_giro([], ora))

    def test_link_e_annunci(self):
        l = logica.estrai_link("vedi https://www.linkedin.com/jobs/view/123/ e www.acme.it/lavora-con-noi.")
        self.assertEqual(l, ["https://www.linkedin.com/jobs/view/123/", "www.acme.it/lavora-con-noi"])
        self.assertTrue(logica.sembra_annuncio(l[0], ["linkedin.com"], []))
        self.assertTrue(logica.sembra_annuncio(l[1], [], ["/lavora-con-noi"]))
        self.assertFalse(logica.sembra_annuncio("https://github.com/x", ["linkedin.com"], ["/jobs/"]))

    def test_somiglianza(self):
        a = "conviene la certificazione AWS per fare DevOps?"
        b = "Conviene fare la certificazione aws per devops"
        self.assertGreaterEqual(logica.somiglianza(a, b), 0.6)
        self.assertLess(logica.somiglianza(a, "come apro la partita iva forfettaria"), 0.2)

    def test_flood(self):
        f = logica.ContaFlood()
        t = 1000.0
        risultati = [f.registra(1, 6, 10, t + i) for i in range(7)]
        self.assertEqual(risultati, [False] * 6 + [True])
        self.assertFalse(f.registra(1, 6, 10, t + 100))

    def test_pezzi(self):
        pezzi = logica.a_pezzi(["x" * 1000] * 9, massimo=3800)
        self.assertTrue(all(len(p) <= 3800 for p in pezzi))
        self.assertEqual(sum(p.count("x") for p in pezzi), 9000)

    def test_comando_regia(self):
        self.assertEqual(logica.leggi_comando_regia("/rispondi 712\nciao\nriga"), ("/rispondi", "712", "ciao\nriga"))
        self.assertIsNone(logica.leggi_comando_regia("ciao"))

    def test_link_messaggio(self):
        self.assertEqual(logica.link_messaggio(GRUPPO, 5), "https://t.me/c/1234567890/5")


class TestModerazione(Base):
    def test_spam_cancellato_e_scala(self):
        self.bot.gestisci(msg(1, 222, "Guadagna 500 euro al giorno da casa, scrivimi in privato"))
        self.assertIn("deleteMessage", self.tg.metodi())
        self.bot.gestisci(msg(2, 222, "guadagni facili al giorno da casa"))
        self.assertIn("restrictChatMember", self.tg.metodi())
        self.bot.gestisci(msg(3, 222, "guadagnare 100 a settimana da casa"))
        self.assertTrue(any("Proposta di ban" in t for t in self.tg.testi(REGIA)))

    def test_nuovo_arrivato_senza_link(self):
        self.bot.db.aggiorna_utente(333, "@u333", "u333", entrato=int(time.time()))
        self.bot.gestisci(msg(10, 333, "guardate https://sito-strano.xyz"))
        self.assertIn("deleteMessage", self.tg.metodi())

    def test_flood(self):
        for i in range(7):
            self.bot.gestisci(msg(20 + i, 222, "msg %d" % i))
        self.assertIn("restrictChatMember", self.tg.metodi())

    def test_bot_aggiunto_da_altri_cacciato(self):
        up = msg(30, 222, "", new_chat_members=[{"id": 777, "is_bot": True, "username": "spam_bot"}])
        self.bot.gestisci(up)
        self.assertIn("banChatMember", self.tg.metodi())

    def test_captcha(self):
        up = msg(40, 444, "", new_chat_members=[{"id": 444, "is_bot": False, "first_name": "Nuovo"}])
        self.bot.gestisci(up)
        self.assertIn("444", self.bot.db.get("captcha"))
        # scrive prima del pulsante: cancellato
        self.bot.gestisci(msg(41, 444, "ciao"))
        self.assertEqual(self.tg.metodi().count("deleteMessage"), 1)
        # preme il pulsante giusto
        self.bot.gestisci({"update_id": 42, "callback_query": {"id": "c", "from": {"id": 444}, "data": "cap:444"}})
        self.assertNotIn("444", self.bot.db.get("captcha"))
        self.assertTrue(any("benvenuto" in t.lower() for t in self.tg.testi(GRUPPO)))

    def test_captcha_scaduto(self):
        self.bot.db.set("captcha", {"555": {"msg": 1, "scade": int(time.time()) - 1, "nome": "x"}})
        self.bot.compiti_periodici()
        self.assertIn("banChatMember", self.tg.metodi())
        self.assertEqual(self.bot.db.get("captcha"), {})

    def test_privato_ignorato(self):
        self.bot.gestisci({"update_id": 50, "message": {"message_id": 50, "chat": {"id": 222, "type": "private"},
                                                        "from": {"id": 222}, "text": "ciao bot"}})
        self.assertEqual(self.tg.chiamate, [])

    def test_chat_estranea_abbandonata(self):
        self.bot.gestisci(msg(60, 222, "ciao", chat=-100555))
        self.assertIn("leaveChat", self.tg.metodi())


class TestControlloESessione(Base):
    def test_stop_di_neo_solo_risposte(self):
        self.bot.gestisci(msg(70, NEO, "/stop"))
        self.assertTrue(self.bot.in_silenzio())
        self.assertIn(("deleteMessage", 70), [(m, p.get("message_id")) for m, p in self.tg.chiamate])
        # la moderazione continua
        self.bot.gestisci(msg(71, 222, "guadagna 100 al giorno da casa"))
        self.assertIn("deleteMessage", self.tg.metodi())
        # una bozza non esce
        self.bot.gestisci(msg(72, NEO, "/scrivi\nciao a tutti", chat=REGIA))
        self.assertFalse(any(p.get("chat_id") == GRUPPO and p.get("text") == "ciao a tutti"
                             for m, p in self.tg.chiamate if m == "sendMessage"))

    def test_frasi_non_fermano_piu(self):
        # prima «bot» + «stop» in una frase fermava le risposte: ora solo il comando
        self.bot.gestisci(msg(73, NEO, "il bot si è fermato, come stop clicco ripristino"))
        self.bot.gestisci(msg(74, NEO, "bot zitto", chat=REGIA))
        self.assertFalse(self.bot.in_silenzio())

    def test_stop_solo_da_neo(self):
        self.bot.gestisci(msg(80, 222, "/stop"))
        self.bot.gestisci(msg(81, 222, "/stop", chat=REGIA))
        self.assertFalse(self.bot.in_silenzio())

    def test_ripresa(self):
        self.bot.gestisci(msg(90, NEO, "/stop", chat=REGIA))
        self.assertTrue(self.bot.in_silenzio())
        self.bot.gestisci(msg(91, NEO, "/riprendi"))
        self.assertFalse(self.bot.in_silenzio())

    def test_silenzio_scade_da_solo(self):
        self.bot.db.set("silenzio_fino", int(time.time()) - 1)
        self.bot.compiti_periodici()
        self.assertFalse(self.bot.in_silenzio())

    def test_richiesta_e_bozza_approvata(self):
        self.bot.gestisci(msg(100, 222, "bot, conviene la certificazione AWS per fare DevOps?"))
        self.assertEqual(len(self.bot.db.richieste_aperte()), 1)
        self.bot.gestisci(msg(101, NEO, "/digest", chat=REGIA))
        self.assertTrue(any("RICHIESTE AL BOT" in t for t in self.tg.testi(REGIA)))
        self.bot.gestisci(msg(102, NEO, "/rispondi 100\nAssociate: 150 $ (fonte AWS).", chat=REGIA))
        self.assertTrue(any(t.startswith("Bozza b1") for t in self.tg.testi(REGIA)))
        self.bot.gestisci({"update_id": 103, "callback_query": {"id": "c", "from": {"id": NEO}, "data": "pub:1"}})
        self.assertIn("Associate: 150 $ (fonte AWS).", self.tg.testi(GRUPPO))
        self.assertEqual(len(self.bot.db.richieste_aperte()), 0)
        # stessa domanda: rimando alla risposta già data
        self.bot.gestisci(msg(104, 222, "bot conviene fare la certificazione aws per devops"))
        self.assertTrue(any("già parlato" in t for t in self.tg.testi(GRUPPO)))

    def test_ricevuta_con_orario(self):
        self.bot.gestisci(msg(160, 222, "bot, quanto costa la certificazione AWS?"))
        ricevute = [t for t in self.tg.testi(GRUPPO) if t.startswith("Ricevuta")]
        self.assertEqual(len(ricevute), 1)
        self.assertTrue(" alle " in ricevute[0])
        # una seconda domanda subito dopo: niente seconda ricevuta
        self.bot.gestisci(msg(161, 222, "bot, e la Professional quanto costa invece?"))
        self.assertEqual(len([t for t in self.tg.testi(GRUPPO) if t.startswith("Ricevuta")]), 1)

    def test_niente_ricevuta_in_silenzio(self):
        self.bot.gestisci(msg(170, NEO, "/stop", chat=REGIA))
        self.bot.gestisci(msg(171, 222, "bot, una domanda sui contratti"))
        self.assertFalse(any(t.startswith("Ricevuta") for t in self.tg.testi(GRUPPO)))
        self.assertEqual(len(self.bot.db.richieste_aperte()), 1)

    def test_pulsante_bozza_solo_neo(self):
        self.bot.gestisci(msg(110, NEO, "/scrivi\ntesto", chat=REGIA))
        self.bot.gestisci({"update_id": 111, "callback_query": {"id": "c", "from": {"id": 222}, "data": "pub:1"}})
        self.assertNotIn("testo", self.tg.testi(GRUPPO))

    def test_pulsante_toglie_anteprima_e_scarta(self):
        self.bot.gestisci(msg(130, NEO, "/scrivi\nuno", chat=REGIA))
        self.bot.gestisci({"update_id": 131, "callback_query": {"id": "c", "from": {"id": NEO}, "data": "del:1",
                                                               "message": {"message_id": 999}}})
        self.assertIn(("deleteMessage", 999), [(m, p.get("message_id")) for m, p in self.tg.chiamate])
        self.bot.gestisci(msg(132, NEO, "/scrivi\ndue", chat=REGIA))
        self.bot.gestisci(msg(133, NEO, "/scrivi\ntre", chat=REGIA))
        self.bot.gestisci(msg(134, NEO, "/scarta b2", chat=REGIA))
        self.assertEqual([b["id"] for b in self.bot.db.bozze_in_attesa()], [3])
        self.bot.gestisci(msg(135, NEO, "/scarta tutte", chat=REGIA))
        self.assertEqual(self.bot.db.bozze_in_attesa(), [])

    def test_regia_ignora_altri(self):
        self.bot.gestisci(msg(120, 222, "/scrivi\nhack", chat=REGIA))
        self.assertEqual(self.bot.db.bozze_in_attesa(), [])

    def test_limite_richieste(self):
        for i in range(4):
            self.bot.gestisci(msg(130 + i, 222, "bot domanda numero %d diversa %s" % (i, "x" * i)))
        self.assertEqual(len(self.bot.db.richieste_aperte()), 3)

    def test_annunci_raccolti(self):
        self.bot.gestisci(msg(140, 222, "https://www.linkedin.com/jobs/view/1234567890/"))
        self.assertEqual(len([l for l in self.bot.db.link_dopo(0) if l["annuncio"]]), 1)

    def test_optout_fase2(self):
        self.bot.cfg.regole["optout"]["attivo"] = True
        self.bot.gestisci(msg(150, 222, "/nonleggermi"))
        self.bot.gestisci(msg(151, 222, "un mio pensiero privato"))
        self.bot.gestisci(msg(152, NEO, "/digest 149", chat=REGIA))
        riepilogo = "\n".join(self.tg.testi(REGIA))
        self.assertNotIn("pensiero privato", riepilogo)
        self.bot.gestisci(msg(153, 222, "https://www.linkedin.com/jobs/view/1/"))
        self.assertIn("deleteMessage", self.tg.metodi())


class TestAvvisoFoglio(Base):
    TESTA = "Data\tPostato da\tAzienda\tRuolo\tModalità\tRAL\tContratto\tLink\tStato\tNote\tVerificato il"

    def tsv(self, n):
        return "\n".join([self.TESTA] + ["01/12/2026\tricerca\tAzienda%d\tRuolo %d\tRemote\t\t\thttps://x/%d\tvisto aperto\t\t" % (i, i, i)
                                         for i in range(n)])

    def setUp(self):
        super().setUp()
        self.bot.cfg.regole["fogli"]["avviso"]["attivo"] = True
        self.righe = 10
        self.bot.scarica_foglio = lambda url: self.tsv(self.righe)

    def giro(self, quando):
        self.bot.ultimo_avviso.clear()  # niente attese tra un tentativo e l'altro nel test
        self.bot.avviso_foglio(ora=quando)

    def test_logica_settimana(self):
        import datetime as dt
        from flutterwork_bot import logica
        lun = dt.datetime(2026, 12, 14, 9, 30)
        self.assertTrue(logica.avviso_dovuto(lun, "lun", "09:00", None))
        self.assertFalse(logica.avviso_dovuto(lun, "lun", "09:00", "2026-12-14"))
        self.assertFalse(logica.avviso_dovuto(dt.datetime(2026, 12, 14, 8, 0), "lun", "09:00", "2026-12-07"))
        self.assertTrue(logica.avviso_dovuto(dt.datetime(2026, 12, 15, 8, 0), "lun", "09:00", "2026-12-07"))
        self.assertFalse(logica.avviso_dovuto(dt.datetime(2026, 12, 17, 9, 0), "lun", "09:00", "2026-12-07"))

    def test_prima_volta_memorizza_poi_avvisa(self):
        import datetime as dt
        self.giro(dt.datetime(2026, 12, 10, 18, 0))          # attivazione: memorizza, niente nel gruppo
        self.assertFalse(any("Foglio annunci" in t for t in self.tg.testi(GRUPPO)))
        self.righe = 14
        self.giro(dt.datetime(2026, 12, 13, 9, 30))          # domenica: non è il momento
        self.assertFalse(any("Foglio annunci" in t for t in self.tg.testi(GRUPPO)))
        self.giro(dt.datetime(2026, 12, 14, 9, 5))           # lunedì: 4 nuovi
        avvisi = [t for t in self.tg.testi(GRUPPO) if t.startswith("Foglio annunci")]
        self.assertEqual(len(avvisi), 1)
        self.assertIn("4 annunci nuovi dal 10/12, 14 in tutto", avvisi[0])
        self.assertIn("Azienda13: Ruolo 13", avvisi[0])
        self.giro(dt.datetime(2026, 12, 14, 12, 0))          # stessa settimana: niente secondo avviso
        self.assertEqual(len([t for t in self.tg.testi(GRUPPO) if t.startswith("Foglio annunci")]), 1)

    def test_sotto_il_minimo_si_accumula(self):
        import datetime as dt
        self.giro(dt.datetime(2026, 12, 10, 18, 0))
        self.righe = 12                                       # 2 nuovi: sotto il minimo di 3
        self.giro(dt.datetime(2026, 12, 14, 9, 5))
        self.assertFalse(any(t.startswith("Foglio annunci") for t in self.tg.testi(GRUPPO)))
        self.righe = 13                                       # la settimana dopo sono 3 in tutto
        self.giro(dt.datetime(2026, 12, 21, 9, 5))
        self.assertTrue(any("3 annunci nuovi dal 10/12" in t for t in self.tg.testi(GRUPPO)))

    def test_niente_avviso_in_silenzio_e_spento(self):
        import datetime as dt
        self.giro(dt.datetime(2026, 12, 10, 18, 0))
        self.righe = 20
        self.bot.gestisci(msg(180, NEO, "/stop", chat=REGIA))
        self.bot.db.set("silenzio_fino", int(time.time()) + 3600)
        self.giro(dt.datetime(2026, 12, 14, 9, 5))
        self.assertFalse(any(t.startswith("Foglio annunci") for t in self.tg.testi(GRUPPO)))
        self.bot.db.set("silenzio_fino", 0)
        self.bot.cfg.regole["fogli"]["avviso"]["attivo"] = False
        self.giro(dt.datetime(2026, 12, 14, 10, 0))
        self.assertFalse(any(t.startswith("Foglio annunci") for t in self.tg.testi(GRUPPO)))


class TestFogli(Base):
    def test_comando_fogli(self):
        self.bot.gestisci(msg(190, 222, "/fogli"))
        t = [x for x in self.tg.testi(GRUPPO) if x.startswith("Fogli condivisi")]
        self.assertEqual(len(t), 1)
        self.assertIn("13NoTLV9Q4f_sBdMgPlt2Q696PRB_l3mgjLRLcj92_-o", t[0])
        self.assertIn("1F7qhaMhLa0i7sNlqmPU87ccSeRdrVFyJzs1HH2CdPto", t[0])
        self.assertIn("Per comparire nel foglio scrivi qui «bot,»", t[0])
        self.bot.gestisci(msg(191, 222, "/fogli"))  # subito dopo: niente doppione
        self.assertEqual(len([x for x in self.tg.testi(GRUPPO) if x.startswith("Fogli condivisi")]), 1)

    def test_fogli_non_configurati(self):
        self.bot.cfg.regole["fogli"]["link_annunci"] = ""
        self.bot.cfg.regole["fogli"]["link_piva"] = ""
        self.bot.gestisci(msg(192, 222, "/fogli"))
        self.assertTrue(any("non sono ancora configurati" in x for x in self.tg.testi(GRUPPO)))

    def test_benvenuto_cita_fogli(self):
        self.assertIn("/fogli", self.bot.t("benvenuto", nome="X"))
        self.assertIn("/fogli", self.bot.t("comandi"))


class TestComandiNeoNelGruppo(Base):
    def test_neo_riceve_i_comandi_pubblici(self):
        self.bot.gestisci(msg(195, NEO, "/fogli"))
        self.assertTrue(any(x.startswith("Fogli condivisi") for x in self.tg.testi(GRUPPO)))
        self.bot.gestisci(msg(196, NEO, "/comandi"))
        self.assertTrue(any(x.startswith("Comandi:") for x in self.tg.testi(GRUPPO)))

    def test_stop_di_neo_resta_suo(self):
        self.bot.gestisci(msg(197, NEO, "/stop"))
        self.assertTrue(self.bot.in_silenzio())


class TestAnteprimaInRegia(Base):
    def test_comandi_pubblici_in_regia(self):
        self.bot.gestisci(msg(200, NEO, "/comandi@flutterWorkAssistenteBot", chat=REGIA))
        self.bot.gestisci(msg(201, NEO, "/fogli", chat=REGIA))
        self.bot.gestisci(msg(202, NEO, "/regole", chat=REGIA))
        t = self.tg.testi(REGIA)
        self.assertTrue(any(x.startswith("Comandi:") for x in t))
        self.assertTrue(any(x.startswith("Fogli condivisi") for x in t))
        self.assertTrue(any(x.startswith("Regole di flutterWork") for x in t))
        self.assertFalse(self.tg.testi(GRUPPO))  # nel gruppo non arriva niente

    def test_altri_in_regia_ignorati(self):
        self.bot.gestisci(msg(203, 222, "/comandi", chat=REGIA))
        self.assertFalse(self.tg.testi(REGIA))


class TestPonte(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.tg = FintoTelegram()
        cfg = FintaConfig(self.dir)
        cfg.regole["ponte"] = {"attivo": True}
        cfg.regole["fogli"]["avviso"]["attivo"] = False
        self.bot = Bot(cfg=cfg, tg=self.tg, db=Archivio(self.dir))
        self.bot.db.aggiorna_utente(222, "@u222", "u222", entrato=int(time.time()) - 30 * 86400)
        self.base = os.path.join(self.dir, "ponte")

    def stato(self):
        self.bot.compiti_periodici()
        with open(os.path.join(self.base, "stato.json"), encoding="utf-8") as f:
            return json.load(f)

    def riepilogo(self):
        with open(os.path.join(self.base, "riepilogo.txt"), encoding="utf-8") as f:
            return f.read()

    def manda(self, contenuto, nome="giro.json", eta=10):
        p = os.path.join(self.base, "entrata", nome)
        with open(p, "w", encoding="utf-8") as f:
            f.write(contenuto if isinstance(contenuto, str) else json.dumps({"azioni": contenuto}))
        t = time.time() - eta
        os.utime(p, (t, t))
        self.bot.compiti_periodici()

    def conta(self, cartella):
        return len([x for x in os.listdir(os.path.join(self.base, cartella)) if not x.endswith(".esito")])

    def test_spento_se_non_configurato(self):
        d = tempfile.mkdtemp()
        b = Bot(cfg=FintaConfig(d), tg=self.tg, db=Archivio(d))
        b.compiti_periodici()
        self.assertFalse(os.path.exists(os.path.join(d, "ponte")))

    def test_stato_e_riepilogo_senza_spostare_il_cursore(self):
        self.assertFalse(self.stato()["da_fare"])
        self.bot.gestisci(msg(300, 222, "qualcuno conosce Acme?"))
        s = self.stato()
        self.assertTrue(s["da_fare"])
        self.assertEqual((s["messaggi_nuovi"], s["cursore"], s["cursore_nuovo"]), (1, 0, 300))
        self.assertIn("qualcuno conosce Acme?", self.riepilogo())
        self.assertTrue(self.riepilogo().rstrip().endswith("cursore=300"))
        self.assertFalse(self.tg.testi(REGIA))  # la regia resta pulita

    def test_giro_completo(self):
        self.bot.gestisci(msg(301, 222, "bot, che cos'è il CCNL?"))
        self.manda([{"tipo": "rispondi", "a": 301, "testo": "È il <b>contratto</b> nazionale."},
                    {"tipo": "nota", "testo": "Giro 14:45: 1 messaggio, 1 bozza"},
                    {"tipo": "letto", "cursore": 301}])
        self.assertTrue(any(x.startswith("Bozza b1 (risposta a #301)") for x in self.tg.testi(REGIA)))
        self.assertTrue(any(x.startswith("Giro 14:45") for x in self.tg.testi(REGIA)))
        self.assertFalse(any("contratto" in x for x in self.tg.testi(GRUPPO)))
        s = self.stato()
        self.assertEqual((s["cursore"], s["messaggi_nuovi"], s["bozze_in_attesa"]), (301, 0, 1))
        self.assertEqual((self.conta("entrata"), self.conta("fatti"), self.conta("errori")), (0, 1, 0))
        # neo pubblica: la richiesta si chiude e il messaggio del bot non conta come lavoro da fare
        self.bot.pulsante({"id": "1", "from": {"id": NEO}, "data": "pub:1", "message": {"message_id": 1}})
        self.assertFalse(self.stato()["da_fare"])

    def test_mai_pubblicazione_diretta(self):
        self.bot.db.set("approvazione", False)
        self.manda([{"tipo": "scrivi", "testo": "ciao a tutti"}])
        self.assertFalse(self.tg.testi(GRUPPO))
        self.assertEqual(self.bot.db.bozza(1)["stato"], "attesa")

    def test_durante_il_silenzio_la_bozza_resta_da_parte(self):
        self.bot.metti_silenzio()
        self.manda([{"tipo": "scrivi", "testo": "ciao"}])
        self.assertEqual(self.bot.db.bozza(1)["stato"], "sospesa")
        self.assertTrue(self.stato()["in_silenzio"])

    def test_tutto_o_niente(self):
        self.manda([{"tipo": "scrivi", "testo": "buona"}, {"tipo": "banna", "id": 222}])
        self.assertIsNone(self.bot.db.bozza(1))
        self.assertEqual((self.conta("fatti"), self.conta("errori")), (0, 1))

    def test_file_rifiutati(self):
        casi = ["non è json", "[]", '{"azioni": []}', '{"azioni": [{"tipo": ["scrivi"]}]}',
                [{"tipo": "scrivi", "testo": "  "}], [{"tipo": "scrivi", "testo": "x" * 3501}],
                [{"tipo": "rispondi", "a": 9999, "testo": "x"}], [{"tipo": "rispondi", "a": True, "testo": "x"}],
                [{"tipo": "chiudi", "richiesta": 9999}], [{"tipo": "letto", "cursore": 9999}],
                [{"tipo": "scrivi", "testo": "x"}] * 13, " " * 70000]
        for i, c in enumerate(casi):
            self.manda(c, "f%d.json" % i)
            self.assertEqual(self.conta("errori"), i + 1, c)
        self.assertIsNone(self.bot.db.bozza(1))
        self.assertFalse(self.tg.testi(GRUPPO))

    def test_file_appena_scritto_e_file_estranei(self):
        self.manda([{"tipo": "scrivi", "testo": "x"}], eta=0)
        self.manda([{"tipo": "scrivi", "testo": "x"}], nome="giro.json.tmp")
        self.assertIsNone(self.bot.db.bozza(1))
        self.assertEqual(self.conta("entrata"), 2)

    def test_note_di_neo(self):
        self.bot.gestisci(msg(400, NEO, "su questo tema non intervenire", chat=REGIA))
        self.bot.gestisci(msg(401, 222, "nota di un altro", chat=REGIA))
        s = self.stato()
        self.assertEqual((s["note_neo"], s["ultima_nota"], s["da_fare"]), (1, 400, True))
        self.assertIn("n400 su questo tema non intervenire", self.riepilogo())
        self.assertNotIn("nota di un altro", self.riepilogo())
        self.manda([{"tipo": "letto", "cursore": 0, "nota": 400}])
        self.assertFalse(self.stato()["da_fare"])

    def test_digest_di_neo_non_toglie_messaggi_alla_sessione(self):
        self.bot.gestisci(msg(410, 222, "un dubbio sul contratto"))
        self.bot.gestisci(msg(411, NEO, "/digest", chat=REGIA))
        self.assertTrue(any("un dubbio sul contratto" in x for x in self.tg.testi(REGIA)))
        self.assertEqual(self.stato()["messaggi_nuovi"], 1)

    def test_errore_del_ponte_non_ferma_il_bot(self):
        def rotto():
            raise OSError("disco")
        self.bot.ponte.ciclo = rotto
        self.bot.compiti_periodici()


if __name__ == "__main__":
    unittest.main()
