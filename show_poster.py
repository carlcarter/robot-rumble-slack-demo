"""
The DemoJam show's poster: Salesforce posts the Pit Crew's exact script lines into
Slack through this bot, so the room sees them (Agentforce replies in Slack can be
"Only visible to you") and one bot owns the whole thread, from sign 1 to the Slack
Code finale.

    POST /show/post
    Authorization: Bearer <SHOW_POST_TOKEN>
    {"channel": "C123", "text": "...", "thread_ts": "1.2" (optional),
     "as": "DemoJam Pit Crew" (optional), "icon_url": "https://..." (optional),
     "post_key": "500xx:Discount_Done" (optional, for retries)}
    -> 200 {"ok": true, "ts": "1712.000100", "channel": "C123", "duplicate": false}

Rules, because this is the one inbound door into the bot:
  * No SHOW_POST_TOKEN set: the endpoint refuses everything (503). It never runs open.
  * A wrong or missing bearer token: 401, compared in constant time.
  * Only channels in SHOW_POST_CHANNELS (comma-separated ids) are allowed, when set.
  * text is capped at 3,000 characters; the bot never posts anything it wasn't sent.
  * post_key makes a retry safe: the same key within the hour returns the first ts
    and posts nothing.
Run it as its own process (Procfile `web: python show_poster.py`), next to the
Socket Mode worker. It only needs SLACK_BOT_TOKEN and SHOW_POST_TOKEN.
"""
from __future__ import annotations

import hmac
import json
import logging
import os
import time
from typing import Any

from aiohttp import web
from slack_sdk.errors import SlackApiError
from slack_sdk.web.async_client import AsyncWebClient

logger = logging.getLogger("show-poster")

MAX_TEXT = 3000
KEY_TTL_S = 3600
DEFAULT_AS = "DemoJam Pit Crew"


class Poster:
    """The endpoint's state: the Slack client, the token and the retry memory."""

    def __init__(self, client: AsyncWebClient, token: str | None, channels: set[str] | None,
                 default_icon: str | None = None, clock=time.monotonic):
        self.client = client
        self.token = (token or "").strip()
        self.channels = channels or None
        self.default_icon = default_icon
        self.clock = clock
        self._seen: dict[str, tuple[float, dict[str, Any]]] = {}

    def _authorised(self, request: web.Request) -> bool:
        got = request.headers.get("Authorization", "")
        if not got.startswith("Bearer "):
            return False
        return hmac.compare_digest(got[len("Bearer "):].strip().encode(), self.token.encode())

    def _remembered(self, key: str | None) -> dict[str, Any] | None:
        if not key:
            return None
        now = self.clock()
        for k in [k for k, (at, _) in self._seen.items() if now - at > KEY_TTL_S]:
            self._seen.pop(k, None)
        hit = self._seen.get(key)
        return hit[1] if hit else None

    async def handle(self, request: web.Request) -> web.Response:
        if not self.token:
            return web.json_response({"ok": False, "error": "not_configured"}, status=503)
        if not self._authorised(request):
            return web.json_response({"ok": False, "error": "unauthorised"}, status=401)
        try:
            body = await request.json()
        except (json.JSONDecodeError, ValueError):
            return web.json_response({"ok": False, "error": "bad_json"}, status=400)
        if not isinstance(body, dict):
            return web.json_response({"ok": False, "error": "bad_json"}, status=400)

        channel = str(body.get("channel") or "").strip()
        text = str(body.get("text") or "")
        if not channel or not text.strip():
            return web.json_response({"ok": False, "error": "channel_and_text_required"}, status=400)
        if len(text) > MAX_TEXT:
            return web.json_response({"ok": False, "error": "text_too_long"}, status=400)
        if self.channels is not None and channel not in self.channels:
            return web.json_response({"ok": False, "error": "channel_not_allowed"}, status=403)

        key = str(body.get("post_key") or "").strip() or None
        seen = self._remembered(key)
        if seen is not None:
            return web.json_response({**seen, "duplicate": True})

        kwargs: dict[str, Any] = {
            "channel": channel,
            "text": text,
            "username": str(body.get("as") or DEFAULT_AS)[:80],
        }
        thread_ts = str(body.get("thread_ts") or "").strip()
        if thread_ts:
            kwargs["thread_ts"] = thread_ts
        icon = str(body.get("icon_url") or self.default_icon or "").strip()
        if icon.startswith("https://"):
            kwargs["icon_url"] = icon
        else:
            kwargs["icon_emoji"] = ":robot_face:"
        try:
            resp = await self.client.chat_postMessage(**kwargs)
        except SlackApiError as e:
            err = e.response.get("error") if e.response is not None else str(e)
            logger.warning("show post to %s failed: %s", channel, err)
            return web.json_response({"ok": False, "error": err}, status=502)
        out = {"ok": True, "ts": resp.get("ts"), "channel": resp.get("channel", channel), "duplicate": False}
        if key:
            self._seen[key] = (self.clock(), {k: v for k, v in out.items() if k != "duplicate"})
        logger.info("show post to %s%s: %s", channel, f" (thread {thread_ts})" if thread_ts else "", text[:60])
        return web.json_response(out)


async def health(_: web.Request) -> web.Response:
    return web.json_response({"ok": True})


def make_app(poster: Poster) -> web.Application:
    app = web.Application(client_max_size=64 * 1024)
    app.router.add_post("/show/post", poster.handle)
    app.router.add_get("/health", health)
    return app


def _channels_from_env() -> set[str] | None:
    raw = os.environ.get("SHOW_POST_CHANNELS", "")
    ids = {c.strip() for c in raw.split(",") if c.strip()}
    return ids or None


if __name__ == "__main__":
    from dotenv import load_dotenv

    load_dotenv(dotenv_path=".env", override=False)
    logging.basicConfig(level=getattr(logging, os.environ.get("LOG_LEVEL", "INFO").upper(), logging.INFO))
    poster = Poster(
        AsyncWebClient(
            base_url=os.environ.get("SLACK_API_URL", "https://slack.com/api"),
            token=os.environ.get("SLACK_BOT_TOKEN"),
        ),
        os.environ.get("SHOW_POST_TOKEN"),
        _channels_from_env(),
        os.environ.get("SHOW_POST_ICON_URL"),
    )
    if not poster.token:
        logger.warning("SHOW_POST_TOKEN is not set: /show/post will refuse every request")
    web.run_app(make_app(poster), port=int(os.environ.get("PORT", "8080")))
