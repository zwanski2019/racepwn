"""Deliberately racy single-use coupon endpoint for trying racepwn locally.

POST /redeem   applies the coupon once (check-then-act, no lock)
GET  /reset    marks the coupon unused again
"""
import asyncio
import os
import random

WINDOW = float(os.environ.get("RACE_WINDOW", "0.0005"))  # seconds between check and write
JITTER = float(os.environ.get("AUTH_JITTER", "0.003"))  # per-request session lookup time
state = {"used": False}


async def lookup_session():
    await asyncio.sleep(random.uniform(0, JITTER))  # simulated session/auth lookup
    return True


async def app(scope, receive, send):
    if scope["type"] != "http":
        return
    while True:
        msg = await receive()
        if not msg.get("more_body"):
            break
    if scope["path"] == "/reset":
        state["used"] = False
        code, out = 200, b'{"ok":true,"msg":"reset"}'
    elif await lookup_session() and not state["used"]:
        await asyncio.sleep(WINDOW)  # simulated database round trip
        state["used"] = True
        code, out = 200, b'{"ok":true,"msg":"coupon applied: -50%"}'
    else:
        code, out = 409, b'{"ok":false,"msg":"coupon already used"}'
    await send({"type": "http.response.start", "status": code,
                "headers": [(b"content-type", b"application/json")]})
    await send({"type": "http.response.body", "body": out})
