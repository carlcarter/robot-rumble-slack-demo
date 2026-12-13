# Robot Rumble Slack Code demo: setup

How the coding agent ("Claude AI") is built and hosted. **For event day, use [RUNBOOK.md](RUNBOOK.md)** — this file is for rebuilding from scratch or changing the setup.

## How it fits together

- **The bot** is this repo: a Python Slack app (Bolt, Socket Mode). It connects out to Slack, so it needs no public URL.
- **The stories:** `scenarios/robot_red_card.py` (the red card: diffs, replay results, the team's lines, the agent's replies; both diffs are real changes to the robot's `line_follower.py` with passing tests) and `scenarios/se_renewal_export.py` (sign 3 of the DemoJam Premiere, 17 Dec 2026: the Excel export, a failed security scan, the patch).
- **Scripted mode** (`SCRIPTED_ONLY=1`) is how the events run. Every reply is pre-written, so the bot needs only its two Slack tokens. No Claude login, no Slack CLI.
- **Hosting:** Heroku app `cc-slack-code-channel`, in the `se-uki-internal` Private Space (internal-only: nothing outside can reach it). The `worker` dyno is the bot. The Procfile also declares `web` (the show poster, `show_poster.py`), which stays at 0 because Salesforce can't reach it there.
- **Channels:** any channel the bot is invited to. A presenter @mentions it at the top level with a trigger, and that story runs in that channel. The trigger picks the story per channel, so both stories can run at once in different channels.

## Already done (Slack Demo 37377)

| | |
|---|---|
| Slack app | **Claude AI**, app ID `A0CAH8SFUF9`, bot user `U0CAX2W8FPG`, created from `manifest.json` |
| Slack Code | Enabled for the app (code channels work) |
| Tokens | Bot token (`xoxb-`) and app-level token (`xapp-`, scope `connections:write`) in `tokens.json` on Carl's Mac and in Heroku config vars |
| Heroku | `cc-slack-code-channel`, git remote `heroku`, deploys branch `robot-rumble`. Release v11 (`0962eed`) since 6 Dec 2026; rollback in RUNBOOK |

Two other bots in the workspace are **not** this one: "Claude AI (local)" (`A0CB2R432LU`, made by `slack run`; safe to delete) and "Claude" (`A0BL32EUK0D`, an older app). Only invite **Claude AI**.

---

## Rebuilding from scratch

### 1. The Slack app

1. <https://api.slack.com/apps> → **Create New App** → **From a manifest** → Slack Demo 37377 (on Grid, grant it to workspace `T0BDW41TXPX`) → paste `manifest.json`.
2. **Basic Information → App-Level Tokens** → generate one named `socket` with scope `connections:write`. That's the `xapp-` token.
3. **OAuth & Permissions → Install to Workspace**. Copy the **Bot User OAuth Token** (`xoxb-`).
4. Ask your Slack contact to enable **Slack Code** for the new app ID. Without it the demo still runs in ordinary channels (diffs arrive as messages), but Slack Code channels and their tabs won't work.

The tokens are secrets: put them straight into `tokens.json` or Heroku, never into chat or a commit.

### 2. Local environment (to test or edit the story)

```bash
cd ~/dev/robot-rumble-slack-demo
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt pytest-asyncio
cp tokens.example.json tokens.json && chmod 600 tokens.json   # then fill in the IDs and tokens
.venv/bin/python qa.py --self-test && .venv/bin/python -m pytest -q tests/
.venv/bin/python channels/preflight_robot_red_card.py          # checks the tokens and scopes, posts nothing
```

`tokens.json` shape (IDs are fine to share; the two tokens are not):

```json
{
  "team_id": "T0BDW41TXPX",
  "workspace_id": "E0BE27M820L",
  "audit_channel_id": "",
  "bots": {
    "A0CAH8SFUF9": {
      "name": "Claude AI",
      "bot_token": "xoxb-…",
      "bot_user_id": "U0CAX2W8FPG",
      "app_token": "xapp-…"
    }
  },
  "users": {}
}
```

Local `.env` for scripted mode:

```
SCRIPTED_ONLY=1
SCRIPTED_SCENARIO=robot_red_card
SLACK_CODE_ENABLED=1
SLACK_WORKSPACE_TEAM_ID=T0BDW41TXPX
```

Run it locally with `./run.sh`. It reads `tokens.json` and `.env`, prints `SCRIPTED_ONLY: no model, no Claude login`, and runs the bot (`app.py`) only, not the show poster. **Never run it locally while Heroku is running.** Two copies with the same tokens split the messages between them and the demo breaks. Check first: `heroku ps -a cc-slack-code-channel` should say "No dynos".

### 3. Heroku

```bash
cd ~/dev/robot-rumble-slack-demo
heroku login
heroku git:remote -a cc-slack-code-channel     # the app exists; a new one: heroku create
heroku config:set -a cc-slack-code-channel \
  SLACK_BOT_TOKEN='xoxb-…' SLACK_APP_TOKEN='xapp-…' \
  SCRIPTED_ONLY=1 SCRIPTED_SCENARIO=robot_red_card \
  SLACK_CODE_ENABLED=1 SLACK_WORKSPACE_TEAM_ID=T0BDW41TXPX \
  LOG_LEVEL=INFO
git push heroku robot-rumble:main
heroku ps:scale worker=1 web=0 -a cc-slack-code-channel
```

What Heroku uses from the repo:
- `Procfile`: `worker: python app.py` (the bot) and `web: python show_poster.py` (the show poster). Always scale `web` explicitly: keep it at 0 while the app is internal-only.
- `.python-version`: `3.12`.
- `requirements.txt`: dependencies.

`run.sh`, `tokens.json` and `.env` aren't used on Heroku. The bot reads its config vars instead.

**Dyno hours:** a worker never sleeps, so scale it to 0 when there's no event.

**Restarts:** Heroku restarts each dyno about once a day, and on every push or config change, and wipes its disk. The bot copes: in scripted mode every channel is a demo channel, and a channel whose story was forgotten falls back to `SCRIPTED_SCENARIO` (the red card). A restart mid-run means re-posting the trigger. A channel running the export story needs the export trigger again, or its next step plays the red card.

### Config vars

What the code reads in scripted mode. Set them with `heroku config:set` (each change restarts the dynos), or in `.env` locally. The generator's other knobs (live mode, Claude Tag, audit channel) are in `.env.sample`.

| Var | Process | Needed | What it does |
|---|---|---|---|
| `SLACK_BOT_TOKEN` | both | yes | Bot token (`xoxb-`). Secret. Locally, `run.sh` sets it from `tokens.json` |
| `SLACK_APP_TOKEN` | worker | yes | App-level token (`xapp-`) for Socket Mode. Secret. Locally, from `tokens.json` |
| `SCRIPTED_ONLY` | worker | yes, `1` | No model and no Claude login: every reply is pre-written |
| `SLACK_CODE_ENABLED` | worker | yes, `1` | Turns the Slack Code stories on. Without it the bot only replies in threads |
| `SLACK_WORKSPACE_TEAM_ID` | worker | yes | `T0BDW41TXPX`. On Grid, user lookups need the team ID |
| `SCRIPTED_SCENARIO` | worker | no | The story for a channel with none recorded (after a restart). Default `robot_red_card` |
| `ROBOT_NAME` | worker | no | The robot's name in the red card. Default `Edinburgh` |
| `LOG_LEVEL` | both | no | `INFO` on Heroku. Defaults: `DEBUG` (worker), `INFO` (web) |
| `SLACK_CODE_BEAT_GAP_S` | worker | no | Seconds between two people's lines in one beat. Default 2 |
| `SLACK_CODE_PREBUILT_DWELL_S` | worker | no | Seconds the agent shows "working" before a scripted diff. Default 3 |
| `SHOW_POST_TOKEN` | web | to turn the poster on | The bearer token Salesforce sends. Unset, the poster refuses everything. Secret. **Unset for the Premiere** |
| `SHOW_POST_CHANNELS` | web | no | Comma-separated channel IDs the poster may post to. Unset means any |
| `SHOW_POST_ICON_URL` | web | no | Default avatar for posted lines (`https://` only) |
| `PORT` | web | set by Heroku | The port the poster listens on. Default 8080 |

Locally only: `RUN_VIA_SLACK_CLI=1` makes `./run.sh` use `slack run` in live mode. Don't: `slack run` connects as "Claude AI (local)", which no channel has invited.

---

## Live mode (not used for the event)

With `SCRIPTED_ONLY=` blank in `.env`, `./run.sh` on Carl's Mac sends the agent's own sentences to Claude through his Claude Code login, so it can answer anything and build new things. The scripted steps are the same in both modes.

**Not demo-safe yet.** The live agent currently runs with every tool and no permission prompts, as Carl's user. That's how it opened a real PR on `robot-rumble-pi` (since closed). Before using it again it needs:

- A temporary copy of `robot-rumble-pi-public` to work in.
- Tools limited to file edits in that copy, plus `git` and `gh`.
- A fine-grained GitHub token limited to that repo.
- Only named people allowed to drive it.
- A fresh branch per run, plus a clean-up script for old PRs.

Until then, don't run live mode where others can @mention the bot.

How live mode signs in: `run.sh` exports the `env` block from `~/.claude/settings.json`, and the bot passes only the `apiKeyHelper` setting to the `claude` CLI. Your gateway sign-in has to be working, and you can check it by running `claude -p hi`.

The live agent's channel context comes from `personas/_demo_context.md` (gitignored). [demo_context.md](demo_context.md) is the red card's: copy it there for a live red-card run. It doesn't cover the export story. Scripted mode doesn't read it.

---

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| No reply at all | Worker not running, or a second copy running | RUNBOOK → If the bot is silent |
| Replies in a thread, no story | `SLACK_CODE_ENABLED` not set | Set it in Heroku config or `.env` |
| Reviewer lines show the bot's name | `chat:write.customize` scope missing | Reinstall the app from `manifest.json` |
| "Not logged in · Please run /login" | Live mode without a working gateway sign-in | Use scripted mode, or check `claude -p hi` works |
| Diff missing in an ordinary channel | Slack rejected the message | Check `heroku logs` for "stage diff fallback post failed" |
| A step fires that you didn't mean, or the story restarts | A trigger word in your @mention | RUNBOOK → Typing rules |
| The trigger did nothing, or opened a new channel | It was posted in a thread | Post at the top level of the channel |
| "Run the security scan" plays the track replay | The worker restarted and forgot the channel's story | Re-post the export trigger |
