"""The show poster: only Salesforce, with the token, can post; retries post once.

Each test runs a real in-process aiohttp server (aiohttp.test_utils), so it needs no
pytest plugin.
"""
import asyncio

import pytest
from aiohttp.test_utils import TestClient, TestServer
from slack_sdk.errors import SlackApiError

from show_poster import Poster, make_app

TOKEN = "t0ken-for-tests"


class FakeSlack:
    def __init__(self, fail: str | None = None):
        self.calls = []
        self.fail = fail

    async def chat_postMessage(self, **kwargs):
        if self.fail:
            raise SlackApiError("nope", {"ok": False, "error": self.fail})
        self.calls.append(kwargs)
        return {"ok": True, "ts": f"1.{len(self.calls)}", "channel": kwargs["channel"]}


def _auth(token=TOKEN):
    return {"Authorization": f"Bearer {token}"}


def against(slack, steps, token=TOKEN, channels=None):
    """Start the poster around a fake Slack, run steps(client), and close it."""

    async def go():
        client = TestClient(TestServer(make_app(Poster(slack, token, channels))))
        await client.start_server()
        try:
            await steps(client)
        finally:
            await client.close()

    asyncio.run(go())


def test_posts_the_exact_line_as_the_pit_crew():
    slack = FakeSlack()

    async def steps(client):
        resp = await client.post(
            "/show/post",
            json={"channel": "C1", "text": "Closed. Approved by Carl.", "thread_ts": "9.9"},
            headers=_auth(),
        )
        assert resp.status == 200
        body = await resp.json()
        assert body["ok"] and body["ts"] == "1.1" and body["duplicate"] is False

    against(slack, steps)
    sent = slack.calls[0]
    assert sent["text"] == "Closed. Approved by Carl."
    assert sent["thread_ts"] == "9.9"
    assert sent["username"] == "DemoJam Pit Crew"


def test_refuses_without_the_token():
    slack = FakeSlack()

    async def steps(client):
        for headers in ({}, _auth("wrong"), {"Authorization": TOKEN}):
            resp = await client.post("/show/post", json={"channel": "C1", "text": "hi"}, headers=headers)
            assert resp.status == 401

    against(slack, steps)
    assert slack.calls == []


def test_refuses_everything_when_no_token_is_configured():
    slack = FakeSlack()

    async def steps(client):
        resp = await client.post("/show/post", json={"channel": "C1", "text": "hi"}, headers=_auth(""))
        assert resp.status == 503

    against(slack, steps, token="")
    assert slack.calls == []


def test_a_retry_with_the_same_key_posts_once():
    slack = FakeSlack()

    async def steps(client):
        payload = {"channel": "C1", "text": "line", "post_key": "500x:Discount_Done"}
        first = await (await client.post("/show/post", json=payload, headers=_auth())).json()
        again = await (await client.post("/show/post", json=payload, headers=_auth())).json()
        assert again["duplicate"] is True and again["ts"] == first["ts"]

    against(slack, steps)
    assert len(slack.calls) == 1


def test_only_allowed_channels():
    slack = FakeSlack()

    async def steps(client):
        resp = await client.post("/show/post", json={"channel": "COTHER", "text": "hi"}, headers=_auth())
        assert resp.status == 403
        resp = await client.post("/show/post", json={"channel": "CSHOW", "text": "hi"}, headers=_auth())
        assert resp.status == 200

    against(slack, steps, channels={"CSHOW"})


@pytest.mark.parametrize(
    "payload", [{"channel": "C1"}, {"text": "hi"}, {"channel": "C1", "text": "x" * 3001}]
)
def test_bad_requests(payload):
    slack = FakeSlack()

    async def steps(client):
        resp = await client.post("/show/post", json=payload, headers=_auth())
        assert resp.status == 400

    against(slack, steps)
    assert slack.calls == []


def test_a_slack_error_is_reported_not_raised():
    async def steps(client):
        resp = await client.post("/show/post", json={"channel": "C1", "text": "hi"}, headers=_auth())
        assert resp.status == 502
        assert (await resp.json())["error"] == "channel_not_found"

    against(FakeSlack(fail="channel_not_found"), steps)
