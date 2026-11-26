#!/usr/bin/env python3
"""Minimal Telegram Bot API helper for Telegram Glance.

Reads the bot token from the BOT_TOKEN environment variable and exposes a
single call(method, payload) function used by bot.py. The token is never
printed or logged.
"""
import json
import os
import urllib.request

TOKEN = os.environ.get("BOT_TOKEN", "")
API = "https://api.telegram.org/bot%s/%s"


def call(method, payload=None, max_time=60):
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN environment variable is not set")
    data = None
    headers = {}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(API % (TOKEN, method), data=data,
                                 headers=headers)
    with urllib.request.urlopen(req, timeout=max_time) as resp:
        return json.loads(resp.read().decode("utf-8"))
