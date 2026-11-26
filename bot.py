#!/usr/bin/env python3
"""Telegram Glance demo bot — Even Realities build week, Monday skeleton.

Polls Telegram getUpdates (long polling, no public webhook needed) and runs
the demo chain from the design doc:
  /start -> welcome + [开始演示] button
  tap 开始演示 -> 3 simulated glance messages (friend / work group / courier)
  Web App button opens the glasses-card page; quick replies there come back
  as web_app_data and the bot confirms them.

State (offset + per-chat demo cards) lives in state.json beside this file.
API calls go through the bot_api module beside this file, which reads
the bot token from the BOT_TOKEN environment variable. The token is never
printed or logged.
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
STATE_PATH = os.path.join(HERE, "state.json")
sys.path.insert(0, HERE)
from bot_api import call  # noqa: E402

WEBAPP_URL = "https://dengzy1998.github.io/tools-hub/glance/"

WELCOME = (
    "👓 <b>Telegram Glance</b> — 抬眼一瞥，看完所有消息\n\n"
    "把 Telegram 未读变成眼镜上的一瞥卡片：谁发的、说什么、急不急，"
    "一眼看完，还能顺手回一句。\n\n"
    "点「开始演示」，我会模拟发来三条新消息。"
)

# Demo messages: (sender, kind, text, chat_label)
DEMO_MESSAGES = [
    {"sender": "李然", "kind": "private",
     "text": "晚上七点老地方见，别迟到", "chat": "李然"},
    {"sender": "产品发布群", "kind": "group",
     "text": "明早 10 点评审会，方案终稿今晚 12 点前发我，急", "chat": "产品发布群"},
    {"sender": "快递通知", "kind": "channel",
     "text": "您的包裹已到丰巢，取件码 482913，今晚 22 点前取", "chat": "快递通知"},
]

URGENT_WORDS = ("急", "尽快", "截止", "会议", "取件码")
KIND_RANK = {"private": 1, "group": 2, "channel": 3}
QUICK_REPLIES = ["好的", "马上到", "晚点回"]


def is_urgent(msg):
    return any(w in msg["text"] for w in URGENT_WORDS)


def one_line(text, limit=24):
    first = text.split("。")[0]
    return first if len(first) <= limit else first[:limit] + "…"


def sort_cards(messages):
    return sorted(messages,
                  key=lambda m: (0 if is_urgent(m) else 1, KIND_RANK[m["kind"]]))


def card_text(msg):
    dot = "🔴" if is_urgent(msg) else "⚪"
    return f"{dot} <b>{msg['sender']}</b>\n{one_line(msg['text'])}"


def demo_keyboard():
    return {"inline_keyboard": [
        [{"text": "👓 打开眼镜预览", "web_app": {"url": WEBAPP_URL}}],
        [{"text": "▶️ 开始演示", "callback_data": "demo_start"}],
    ]}


def start_keyboard():
    return {"inline_keyboard": [
        [{"text": "▶️ 开始演示", "callback_data": "demo_start"}],
        [{"text": "👓 打开眼镜预览", "web_app": {"url": WEBAPP_URL}}],
    ]}


def load_state():
    empty_state = {"offset": 0, "chats": {}}
    try:
        with open(STATE_PATH) as f:
            state = json.load(f)
    except FileNotFoundError:
        return empty_state
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        print(f"state load error: {exc}; starting with empty state", flush=True)
        return empty_state

    if (not isinstance(state, dict)
            or type(state.get("offset")) is not int
            or state["offset"] < 0
            or not isinstance(state.get("chats"), dict)):
        print("state load error: invalid structure; starting with empty state",
              flush=True)
        return empty_state
    return state


def save_state(state):
    tmp_path = STATE_PATH + ".tmp"
    with open(tmp_path, "w") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp_path, STATE_PATH)


def send_demo(chat_id, state):
    cards = sort_cards(DEMO_MESSAGES)
    urgent = [m for m in cards if is_urgent(m)]
    normal = [m for m in cards if not is_urgent(m)]
    lines = ["📬 <b>新消息 · 一瞥</b>\n"]
    for msg in urgent:
        lines.append(card_text(msg))
    if normal:
        lines.append(f"\n还有 {len(normal)} 条普通消息")
    call("sendMessage", {
        "chat_id": chat_id,
        "text": "\n".join(lines),
        "parse_mode": "HTML",
        "reply_markup": {"inline_keyboard": [
            [{"text": "👓 在眼镜上查看", "web_app": {"url": WEBAPP_URL}}]]},
    })
    state["chats"][str(chat_id)] = {
        "cards": [{"sender": m["sender"], "text": m["text"],
                   "urgent": is_urgent(m), "handled": False} for m in cards],
    }
    save_state(state)


def handle_update(update, state):
    msg = update.get("message") or {}
    cb = update.get("callback_query")
    if cb:
        chat_id = cb["message"]["chat"]["id"]
        try:
            call("answerCallbackQuery", {"callback_query_id": cb["id"]})
        except Exception as exc:
            # A failed callback acknowledgement must not suppress the action.
            print(f"callback acknowledgement error: {exc}", flush=True)
        if cb.get("data") == "demo_start":
            send_demo(chat_id, state)
        return
    text = msg.get("text", "")
    chat_id = msg.get("chat", {}).get("id")
    if not chat_id:
        return
    if text.startswith("/start"):
        call("sendMessage", {"chat_id": chat_id, "text": WELCOME,
                             "parse_mode": "HTML",
                             "reply_markup": start_keyboard()})
        return
    data = msg.get("web_app_data")
    if data:
        try:
            payload = json.loads(data.get("data", "{}"))
        except json.JSONDecodeError:
            payload = {}
        sender = payload.get("sender", "")
        reply = payload.get("reply", "")
        chat_state = state["chats"].get(str(chat_id), {})
        for card in chat_state.get("cards", []):
            if card["sender"] == sender:
                card["handled"] = True
        save_state(state)
        remaining = [c for c in chat_state.get("cards", []) if not c["handled"]]
        if reply == "稍后":
            confirm = f"已把「{sender}」稍后处理。"
        else:
            confirm = f"已回复「{reply}」给 {sender}。"
        if not remaining:
            confirm += "\n\n✅ 全部处理完，已清空。"
        call("sendMessage", {"chat_id": chat_id, "text": confirm})
        return


def main():
    while True:
        try:
            call("deleteWebhook", {"drop_pending_updates": False})
            break
        except Exception as exc:
            print(f"startup error: {exc}; retrying in 5s", flush=True)
            time.sleep(5)

    state = load_state()
    print(f"Telegram Glance bot polling (offset {state['offset']})", flush=True)
    while True:
        try:
            updates = call("getUpdates", {"offset": state["offset"], "timeout": 30},
                           max_time=60)
            if not isinstance(updates, list):
                raise RuntimeError("Telegram getUpdates returned a non-list result")
        except Exception as exc:  # network hiccup: wait and retry
            print(f"poll error: {exc}", flush=True)
            time.sleep(5)
            continue
        for update in updates:
            if (not isinstance(update, dict)
                    or type(update.get("update_id")) is not int):
                print("poll error: malformed update; retrying", flush=True)
                time.sleep(5)
                break
            try:
                handle_update(update, state)
            except Exception as exc:
                print(f"handle error: {exc}; retrying update", flush=True)
                time.sleep(5)
                break

            previous_offset = state["offset"]
            state["offset"] = update["update_id"] + 1
            try:
                save_state(state)
            except Exception as exc:
                state["offset"] = previous_offset
                print(f"state save error: {exc}; retrying update", flush=True)
                time.sleep(5)
                break


if __name__ == "__main__":
    main()
