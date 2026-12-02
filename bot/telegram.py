"""Approval messages on the owner's phone through a free Telegram bot."""
import json
import os

import requests

API = "https://api.telegram.org/bot{token}/{method}"


def _call(method, data=None, files=None):
    token = os.environ["TELEGRAM_BOT_TOKEN"]
    r = requests.post(API.format(token=token, method=method), data=data, files=files, timeout=300)
    r.raise_for_status()
    return r.json()


def send_text(text, buttons=None):
    data = {"chat_id": os.environ["TELEGRAM_CHAT_ID"], "text": text, "parse_mode": "HTML"}
    if buttons:
        data["reply_markup"] = json.dumps({"inline_keyboard": buttons})
    return _call("sendMessage", data)


def send_video(path, caption=""):
    with open(path, "rb") as f:
        return _call("sendVideo", {"chat_id": os.environ["TELEGRAM_CHAT_ID"], "caption": caption[:1000], "supports_streaming": "true"},
                     {"video": f})


def send_photo(path, caption=""):
    with open(path, "rb") as f:
        return _call("sendPhoto", {"chat_id": os.environ["TELEGRAM_CHAT_ID"], "caption": caption[:1000]}, {"photo": f})


def get_updates(offset):
    return _call("getUpdates", {"offset": offset, "timeout": 0, "allowed_updates": json.dumps(["message", "callback_query"])})["result"]


def answer_callback(cb_id, text):
    try:
        _call("answerCallbackQuery", {"callback_query_id": cb_id, "text": text})
    except Exception:
        pass


def approval_buttons(batch):
    return [[{"text": "✅ Post karo", "callback_data": f"ok:{batch}"}, {"text": "🔁 Naya banao", "callback_data": f"redo:{batch}"}],
            [{"text": "❌ Cancel", "callback_data": f"no:{batch}"}]]
