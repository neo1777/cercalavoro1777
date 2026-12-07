# -*- coding: utf-8 -*-
"""Chiamate alla Bot API di Telegram con la sola libreria standard."""
import json
import time
import urllib.error
import urllib.request


class ErroreTelegram(RuntimeError):
    pass


class Telegram:
    def __init__(self, token, log=print):
        self._base = "https://api.telegram.org/bot%s/" % token
        self.log = log
        self.me = {}

    def chiama(self, metodo, **par):
        par = {k: v for k, v in par.items() if v is not None}
        data = json.dumps(par).encode("utf-8")
        req = urllib.request.Request(self._base + metodo, data=data,
                                     headers={"Content-Type": "application/json"})
        timeout = par.get("timeout", 0) + 20
        res = None
        for tentativo in range(4):
            try:
                with urllib.request.urlopen(req, timeout=timeout) as r:
                    res = json.loads(r.read().decode("utf-8"))
                break
            except urllib.error.HTTPError as e:
                try:
                    res = json.loads(e.read().decode("utf-8"))
                except Exception:
                    raise ErroreTelegram("%s: HTTP %s" % (metodo, e.code))
                if e.code == 429 or e.code >= 500:
                    attesa = ((res or {}).get("parameters") or {}).get("retry_after", 2 ** tentativo)
                    time.sleep(min(attesa, 30))
                    continue
                break
            except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
                # rete instabile: si riprova qualche volta prima di arrendersi
                if tentativo == 3:
                    raise ErroreTelegram("%s: rete non raggiungibile (%s)" % (metodo, e))
                time.sleep(2 ** tentativo)
        if not res.get("ok"):
            # il token non compare mai nei messaggi di errore
            raise ErroreTelegram("%s: %s" % (metodo, res.get("description")))
        return res["result"]

    def invia(self, chat_id, testo, reply_to=None, silenzioso=False, html=False, pulsanti=None):
        par = {
            "chat_id": chat_id,
            "text": testo[:4096],
            "link_preview_options": {"is_disabled": True},
            "disable_notification": silenzioso,
        }
        if html:
            par["parse_mode"] = "HTML"
        if reply_to:
            par["reply_parameters"] = {"message_id": reply_to, "allow_sending_without_reply": True}
        if pulsanti:
            par["reply_markup"] = {"inline_keyboard": pulsanti}
        return self.chiama("sendMessage", **par)

    def cancella(self, chat_id, message_id):
        try:
            self.chiama("deleteMessage", chat_id=chat_id, message_id=message_id)
            return True
        except ErroreTelegram as e:
            self.log("cancellazione fallita %s/%s: %s" % (chat_id, message_id, e))
            return False

    def limita(self, chat_id, user_id, permessi, fino_a=None):
        return self.chiama("restrictChatMember", chat_id=chat_id, user_id=user_id,
                           permissions=permessi, until_date=fino_a,
                           use_independent_chat_permissions=True)

    def banna(self, chat_id, user_id, fino_a=None, revoca_messaggi=False):
        return self.chiama("banChatMember", chat_id=chat_id, user_id=user_id,
                           until_date=fino_a, revoke_messages=revoca_messaggi)

    def sbanna(self, chat_id, user_id):
        return self.chiama("unbanChatMember", chat_id=chat_id, user_id=user_id, only_if_banned=True)

    def rispondi_pulsante(self, callback_id, testo=None, avviso=False):
        try:
            self.chiama("answerCallbackQuery", callback_query_id=callback_id, text=testo, show_alert=avviso)
        except ErroreTelegram:
            pass


TUTTO_BLOCCATO = {
    "can_send_messages": False, "can_send_audios": False, "can_send_documents": False,
    "can_send_photos": False, "can_send_videos": False, "can_send_video_notes": False,
    "can_send_voice_notes": False, "can_send_polls": False, "can_send_other_messages": False,
    "can_add_web_page_previews": False, "can_invite_users": False,
}
TUTTO_PERMESSO = {k: True for k in TUTTO_BLOCCATO}
