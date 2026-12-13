# Robot Rumble red card: event-day runbook

**The point:** Agentforce handles the routine. When it's critical, the team comes together, and AI is one of the team, not the boss of it. A coding agent writes the change, a reviewer challenges it, the evidence decides, and a named person signs off. That's maker-checker with AI as the maker.

**Length:** about 5 minutes per run. **Presenters:** one SE per location, each in their own channel, running as many times as they like. Nobody's laptop needs to be on: the bot runs on Heroku in scripted mode, with no Claude login involved.

The DemoJam Premiere on Thu 17 Dec 2026 uses a second story from the same bot: see [DemoJam Premiere](#demojam-premiere-thu-17-dec-2026-the-export-story).

| Thing | Value |
|---|---|
| Heroku app | `cc-slack-code-channel` |
| Heroku processes | `worker` (the bot) and `web` (the show poster). Run `worker=1`, keep `web=0` |
| Live release | v11, build `0962eed` (6 Dec 2026, tag `premiere-rc1`). Rollback: v10, `08d52ff`. See [Releases and rollback](#releases-and-rollback) |
| Slack app | **Claude AI** (`A0CAH8SFUF9`), bot user `U0CAX2W8FPG` |
| Workspace | Slack Demo 37377 (`T0BDW41TXPX`) |
| Repo / branch | `~/dev/robot-rumble-slack-demo`, branch `robot-rumble` |

---

## Morning: start the bot (one person, about 2 minutes)

Do this once, before the first demo in either city. The bot is kept off between events (both processes were scaled to 0 on 6 December 2026), so nothing answers until someone does this.

**1. Make sure nothing is running on your Mac.** Two copies of the bot sharing one set of tokens split the messages between them at random, and the demo breaks.

```bash
pgrep -fl "python app.py|slack_cli_hooks" || echo "nothing running locally - good"
```

If anything is listed, stop it: press Ctrl+C in its terminal, or `kill <number>`.

**2. Start the worker on Heroku.**

```bash
heroku ps:scale worker=1 web=0 -a cc-slack-code-channel
```

**3. Check it's up.** Wait about 20 seconds, then:

```bash
heroku ps -a cc-slack-code-channel
```

You want `worker.1: up` (or `worker-…: up`) and no `web` line.

**4. Smoke test in Slack.** In any channel with Claude AI in it, post the trigger (below). You should see Callum's line within a few seconds. Then post the trigger again to reset it for the first audience.

If nothing happens, see **If the bot is silent** at the bottom.

---

## Each demo channel (each SE)

You can use the same channel all day or a fresh one per audience (for example a new Slack Code channel each time). No list to update anywhere.

1. Create the channel, or open a new Slack Code channel.
2. `/invite @Claude AI`
3. Run the demo below.

---

## The demo: what the SE posts

Every message is in your channel, at the top level (not in a thread), and every one starts with an @mention of **Claude AI**. Type them exactly.

| # | Post this | What the room sees |
|---|---|---|
| 1 | `@Claude AI fix the late stop on red cards in line_follower.py` | Callum (safety) and Priya (engineering) explain the late stop. The agent posts its first-pass diff. Priya: "Not approving it blind. Replay yesterday's laps first." Morgan has the laps ready |
| 2 | `@Claude AI run the track replay` | **FAIL**: 14 false critical stops from glare. Callum: "Not shipping that." Priya suggests slowing down first |
| 3 | `@Claude AI patch it` | Patched diff, replay **PASS**. Priya approves, Callum signs off |
| 4 | `@Claude AI show me the numbers` | Before and after: stop distance 9 cm → 3 cm, 0 false stops |
| 5 | `@Claude AI write the postmortem` | Five-part recap |

**Slow down at step 2.** That's the moment: a person had a hunch, the agent proved it, and nobody shipped a bad fix. Let the fail sit on screen for a breath before anyone speaks.

**Next audience:** post step 1 again, in the same channel or a new one. The story resets and the replay fails again.

**Optional Q&A,** any time after step 1. These get a pre-written answer in a thread:

- `@Claude AI why did you keep the debounce?`
- `@Claude AI why the crawl?`
- `@Claude AI who approves this?`
- `@Claude AI is this deployed to the robot?`

Anything else gets a polite "I can run the track replay, patch it, show the numbers or write the postmortem".

**Pit Crew in the same channel is fine.** Claude AI ignores messages to Robot Rumble Pit Crew and Pit Crew's replies. Pit Crew's answers arrive as "Only visible to you": click **Share in Thread** so the room sees them.

### Typing rules

Steps fire on **keywords** inside an @mention of Claude AI. Plain messages (no @mention) are ignored completely, so chat freely. Two rules for the @mentions:

**Post at the top level of the channel.** In a thread the story doesn't run. You get a stock reply, or, for the red-card trigger in an ordinary channel, a brand-new Slack Code channel.

**Keep these words out of anything except the scripted step:**

| Does | Trigger words |
|---|---|
| Restarts the red card | "red card", "red-card", "line_follower", "line follower", "late stop", "stopped too late", "stop sooner", "rvr", "robot rumble" |
| Starts the export story (Premiere) | "excel export", "export carl promised", "the export carl", "hobbs" |
| Replay or security scan | "check", "verify", "replay", "security scan", "scan it", "run the scan", "stable", "lock", "safe to ship" |
| Patch | "patch", "fix it", " fix ", "apply the fix", "make it safe" |
| Numbers | "dashboard", "metrics", "the numbers", "is it working" |
| Recap | "recap", "deck", "slides", "leadership", "postmortem", "write-up" |

The story words win over everything, and the export's win over the red card's. So "@Claude AI is the red card fix live?" restarts the red card, and anything with "Hobbs" in it switches the channel to the export story. If one message matches two steps, patch wins, then recap, then numbers, then the check.

---

## What to say (spoken, not read)

**Before step 1:** "Yellow and green, our Pit Crew agent fixes on its own. Red it hands to us. That's deliberate: critical stays with a person. So let's get the team together."

**Step 1, as the team chimes in:** "Everyone who needs to be here is already here. The engineer who knows the code, the person who owns safety, the data. And the agent's already taken a first pass."

**Step 2, after the fail:** "That's the reviewer earning their keep. The first fix stopped sooner, and it would have flooded us with false alarms. In a bank, that's the fraud rule that blocks every genuine customer."

**Step 3, after sign-off:** "Soft stop, then hard stop. Slow down on suspicion, halt on confirmation. Same pattern as a soft hold on a suspicious payment. And look who approved it: a named reviewer and a named owner, with the evidence in the channel."

**Closing:** "Agentforce runs the routine. Slack is where the team comes together for the critical. And every decision, every review and every approval is written down."

### Be upfront about what's staged

The Slack workflow, the channel and the robot are real. **The team's lines and the code change are pre-written** so it runs the same every time, and **the robot's code doesn't change** during the demo. Both diffs are genuine changes to the robot's real code, with passing tests, so anyone who checks the repo will find matching code. If a bank architect asks: "The workflow's real, the conversation is scripted for the stage, and here's the real diff." Hiding it is what would cost you credibility.

---

## Evening: stop the bot (after the last city finishes)

Edinburgh runs longer, so wait for them.

```bash
heroku ps:scale worker=0 web=0 -a cc-slack-code-channel
heroku ps -a cc-slack-code-channel        # "No dynos" = stopped
```

Stopping it saves dyno hours. Nothing is lost: the bot keeps no data you need.

---

## If the bot is silent

Work down the list:

1. **Is it running?** `heroku ps -a cc-slack-code-channel`. If it says "No dynos", run the morning step 2 again.
2. **Is a second copy running?** Check your Mac (morning step 1). Also make sure nobody else is running `./run.sh` with the same tokens.
3. **Is the bot in the channel?** `/invite @Claude AI`.
4. **Did you @mention the right app?** It must be **Claude AI**. Not "Claude AI (local)" and not "Claude".
5. **Did you post in a thread?** Post at the top level of the channel.
6. **What do the logs say?**
   ```bash
   heroku logs --tail -a cc-slack-code-channel
   ```
   Post the trigger while watching. You want `app_mention IN:` then `app_mention GATE: … stage trigger → robot_red_card (in place)` (or `se_renewal_export` for the Premiere story). No `app_mention IN:` at all means Slack isn't delivering to this process (go back to 2 and 4).
7. **Restart it:** `heroku ps:restart -a cc-slack-code-channel`, wait 20 seconds, then post the trigger again.

**A run stuck partway?** Post the trigger again. That always resets it.

**Heroku restarted the worker mid-run?** Heroku restarts a dyno about once a day, and on every push or config change. The bot forgets each channel's progress and story, and falls back to the red card. Post the trigger again (the replay fails again). In a channel running the export story, re-post the export trigger, not the next step: "run the security scan" would otherwise play the red card's replay. Every other channel carries on.

---

## Changing the story

Everything on screen comes from `scenarios/robot_red_card.py`:

| What | Where |
|---|---|
| Replay numbers (9 cm, 14 false stops…) | `REPLAY` |
| The team's lines | `participant_beats()` |
| The agent's own sentences and Q&A answers | `SCRIPTED_REPLIES` |
| Cast names | `PARTICIPANTS` (also update `participant_beats()`) |
| The robot's name ("Edinburgh" by default) | The `ROBOT_NAME` config var, no code change: `heroku config:set ROBOT_NAME="Astro" -a cc-slack-code-channel` (this restarts the bot). Match it to the name on the EDI robot's Account in Salesforce |

The export story is `scenarios/se_renewal_export.py`, built the same way (`SCAN` holds its numbers).

After editing:

```bash
cd ~/dev/robot-rumble-slack-demo
.venv/bin/python qa.py --self-test && .venv/bin/python -m pytest -q tests/
git commit -am "Update the red-card story"
git push origin robot-rumble
git push heroku robot-rumble:main         # Heroku rebuilds and restarts the bot
```

**Premiere freeze:** from noon on Wed 16 Dec 2026 until the show is over, no pushes to Heroku and no config changes. Each one restarts the bot.

Before the event, swap the illustrative replay numbers for figures from a real practice run (Data 360 has the telemetry).

---

## Releases and rollback

```bash
heroku releases -a cc-slack-code-channel     # v11 (0962eed) should be the latest deploy
```

| Release | Build | What it has |
|---|---|---|
| v11 | `0962eed`, deployed 6 Dec 2026 | The red card, the export story, per-channel replies, `ROBOT_NAME`, the show poster (off) |
| v10 | `08d52ff`, committed 21 Oct 2026 | The red card in any channel. No export story, and the robot is always "Edinburgh" |

**Roll back** only if the red card itself is broken. v10 has no export story, so sign 3 of the Premiere would have nothing to run.

```bash
heroku rollback v10 -a cc-slack-code-channel
# or: git push heroku 08d52ff:main --force    (the heroku remote only, never origin)
```

`heroku rollback` also puts back v10's config vars. The force-push keeps today's. To go forward again: `git push heroku robot-rumble:main`.

---

## Heroku config (reference)

Already set on `cc-slack-code-channel`. Only needed if you rebuild the app or rotate the Slack tokens:

```bash
heroku config:set -a cc-slack-code-channel \
  SLACK_BOT_TOKEN='xoxb-…' SLACK_APP_TOKEN='xapp-…' \
  SCRIPTED_ONLY=1 SCRIPTED_SCENARIO=robot_red_card \
  SLACK_CODE_ENABLED=1 SLACK_WORKSPACE_TEAM_ID=T0BDW41TXPX \
  LOG_LEVEL=INFO
```

Optional: `ROBOT_NAME` (see Changing the story). Leave `SHOW_POST_TOKEN` unset (see the Premiere section). Every var the code reads is listed in [SETUP.md](SETUP.md#config-vars).

The two tokens are secrets: copy them from `tokens.json` or the app's settings at api.slack.com, never into chat. Changing a config var restarts the worker automatically.

**Live mode** (the agent writing its own replies through your Claude Code login) isn't used for the event. It runs only on your Mac with `SCRIPTED_ONLY=` blank in `.env`, and still needs locking down before it's demo-safe. See SETUP.md.

---

## DemoJam Premiere (Thu 17 Dec 2026): the export story

"2 Fast 2 Fixable: The Renewal", in the Salesforce prod org. Sign 3 (red) is a Slack Code story from this bot. Nothing here changes the red card. The show's run sheet is `docs/event-day/09-demojam-2-fast-2-fixable.md` in robot-rumble-sf, and its release plan is `10-premiere-deployment-plan.md`.

**The morning of the show:**

```bash
heroku ps:scale worker=1 web=0 -a cc-slack-code-channel
heroku ps -a cc-slack-code-channel          # worker up, no web
```

Scale up that morning, not the night before. Heroku restarts a dyno within about 24 to 27 hours of its start, and a restart mid-show loses the story (see below). Then run both triggers in a test channel (UAT section E). After the show, scale back to 0.

**The story** (`scenarios/se_renewal_export.py`). Hilary posts at the **top level of the show channel**, never in the sign 3 thread:

| Step | Post | What the room sees |
|---|---|---|
| Start | `@Claude AI build the Excel export Carl promised Hobbs & Shaw` | Claude's opener and Priya ("it goes through the security scan"), the first-pass diff (`without sharing`, no `WHERE`), then Priya: "Not approving that blind" |
| Scan (fails) | `@Claude AI run the security scan` | **FAILED**: 4 findings at High or above, "47 other customers' discounts". Then the Deal Desk and Priya |
| Patch (passes) | `@Claude AI patch it` | The patched diff, a clean pass with 0 findings, then Priya's ✅ |
| Q&A | `@Claude AI can I approve it?` | In a thread under the question: "…Carl approves discounts, inside the limit. Not code." |
| Numbers (optional) | `@Claude AI show me the numbers` | Before and after: findings 4 → 0, customers in the export 48 → 1 |
| Recap (optional) | `@Claude AI write the postmortem` | Five-part recap |

Other questions with a pre-written answer: sharing, one customer, CSV quoting, the first pass, deploying, and payroll ("Let's take it offline"). Anything else gets "I can run the security scan, patch it, show the numbers or write the postmortem". The typing rules above apply: keep "scan", "check", "patch", "fix" and "Hobbs" out of anything but the step.

The trigger picks the story per channel, so the red card keeps working in every other channel. Re-posting the trigger restarts the story. **If the worker restarts mid-show,** the channel falls back to the red card: re-post the export trigger before the next step.

The scan numbers are real: Salesforce Code Analyzer (PMD and Graph Engine) on both versions of the Apex, 4 Dec 2026. The first pass has 4 findings at High or above, the patch has none. "47 other customers" is the story's number.

### The show poster: off for the Premiere

`show_poster.py` (Procfile `web`) lets Salesforce post the Pit Crew's exact lines into Slack as this bot, so the whole room sees them. **It can't work here.** `cc-slack-code-channel` is in the `se-uki-internal` Private Space, where apps are internal-only, so Salesforce can't reach it. Keep `web=0` and leave `SHOW_POST_TOKEN` unset.

Salesforce doesn't need it: the Renewal show's `Robot_Show__mdt` **Poster** stays blank, or is set to `Salesforce` if the Pit Crew's replies turn out to be "Only visible to you" (the release plan's "Decide this first"). No deploy either way.

**How it works,** for the day the app has public routing:

- `POST /show/post`, header `Authorization: Bearer <SHOW_POST_TOKEN>`, JSON body `{"channel": "C…", "text": "…", "thread_ts": "…", "as": "…", "icon_url": "https://…", "post_key": "…"}`. Only `channel` and `text` are required.
- It posts `text` to `channel` as the bot, in the `thread_ts` thread if given, under the name in `as` (default "DemoJam Pit Crew") and the icon in `icon_url` (else `SHOW_POST_ICON_URL`, else :robot_face:). It replies `{"ok": true, "ts": "…", "channel": "…", "duplicate": false}`.
- No `SHOW_POST_TOKEN` set: 503 for everything. Wrong or missing token: 401. A channel not in `SHOW_POST_CHANNELS` (when set): 403. Bad JSON, no channel or text, or text over 3,000 characters: 400. Slack refused the post: 502.
- The same `post_key` within an hour returns the first post's `ts` and posts nothing. The memory is in the process, so a restart clears it.
- `GET /health` returns `{"ok": true}`.
- The caller is Apex `RobotShowPoster` in robot-rumble-sf, through Named Credential **Robot Rumble Show Poster** (`callout:RobotRumble_ShowPoster`, URL `https://cc-slack-code-channel.herokuapp.com`). It sends `channel`, `text`, `thread_ts`, `as` and `post_key`.

**Turning it on** (only once the app is reachable from Salesforce):

```bash
# a long random token; Salesforce sends it as a bearer token
heroku config:set -a cc-slack-code-channel SHOW_POST_TOKEN="$(openssl rand -hex 32)"
# optional: only allow the show's channel(s)
heroku config:set -a cc-slack-code-channel SHOW_POST_CHANNELS=C0XXXXXXX
heroku ps:scale web=1 worker=1 -a cc-slack-code-channel
```

Then in Salesforce, Setup → Named Credentials → External Credentials → **Robot Rumble Show Poster** → principal **ShowPoster**: add an authentication parameter named `Token` with the same value. Give the users who run the show access to that principal (a permission set's External Credential Principal Access). Check the Named Credential's URL is the app's web URL (`heroku apps:info -a cc-slack-code-channel`). Set the show's **Poster** to `Heroku`, and its **Posted_Ack** line to a short ack such as "👍" so the line isn't shown twice.

Check it: `curl -s https://<app>/health` returns `{"ok": true}`. A post without the token gets 401.
