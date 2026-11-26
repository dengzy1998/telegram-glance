"""Mocked end-to-end test for Telegram Glance bot.py (no Telegram calls).

Stubs bot_api.call before importing bot, then drives handle_update through
the full demo chain: /start -> demo_start -> 3 web_app_data quick replies.
"""
import json
import sys
import types

import os
BUILD = os.path.dirname(os.path.abspath(__file__))

calls = []


def fake_call(method, payload=None, max_time=60):
    calls.append((method, payload))
    return {"ok": True}


stub = types.ModuleType("bot_api")
stub.call = fake_call
sys.modules["bot_api"] = stub
sys.path.insert(0, BUILD)

import bot  # noqa: E402

state = {"offset": 0, "chats": {}}
CHAT = 123456789


def msg_update(text, update_id=1):
    return {"update_id": update_id,
            "message": {"message_id": update_id, "chat": {"id": CHAT}, "text": text}}


def cb_update(data, update_id=2):
    return {"update_id": update_id,
            "callback_query": {"id": "cb1", "data": data,
                               "message": {"chat": {"id": CHAT}}}}


def wad_update(sender, reply, update_id=3):
    return {"update_id": update_id,
            "message": {"message_id": update_id, "chat": {"id": CHAT}, "text": "",
                        "web_app_data": {"data": json.dumps(
                            {"sender": sender, "reply": reply})}}}


# 1. one_line keeps the first 24 chars incl. the urgent clause (old code
#    split on ，and dropped everything after "明早 10 点评审会")
line = bot.one_line("明早 10 点评审会，方案终稿今晚 12 点前发我，急")
assert line == "明早 10 点评审会，方案终稿今晚 12 点前发…", line

# 2. sort: urgent first, then private < group < channel
ordered = [m["sender"] for m in bot.sort_cards(bot.DEMO_MESSAGES)]
assert ordered == ["产品发布群", "快递通知", "李然"], ordered

# 3. /start
bot.handle_update(msg_update("/start"), state)
assert calls[-1][0] == "sendMessage" and "Telegram Glance" in calls[-1][1]["text"]

# 4. demo_start: urgent cards listed, normal folded into the count only
bot.handle_update(cb_update("demo_start"), state)
demo_text = calls[-1][1]["text"]
assert "产品发布群" in demo_text and "快递通知" in demo_text, demo_text
assert "还有 1 条普通消息" in demo_text, demo_text
assert "李然" not in demo_text, demo_text  # folded, not listed
cards = state["chats"][str(CHAT)]["cards"]
assert [c["sender"] for c in cards] == ["产品发布群", "快递通知", "李然"]

# 5. three quick replies -> confirmations, last one adds 已清空
bot.handle_update(wad_update("产品发布群", "好的"), state)
assert "已回复「好的」给 产品发布群" in calls[-1][1]["text"]
bot.handle_update(wad_update("快递通知", "马上到"), state)
assert "已回复「马上到」给 快递通知" in calls[-1][1]["text"]
bot.handle_update(wad_update("李然", "稍后"), state)
assert "已把「李然」稍后处理" in calls[-1][1]["text"], calls[-1][1]["text"]
assert "已清空" in calls[-1][1]["text"], calls[-1][1]["text"]
assert all(c["handled"] for c in state["chats"][str(CHAT)]["cards"])

print("ALL GLANCE E2E CHECKS PASSED")
print(f"recorded API calls: {len(calls)}")
