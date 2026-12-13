# Setup guide: connecting to Garmin and getting your data

This guide covers every step, from installing to the first question, and explains what happens
behind the scenes so you know exactly what the server does with your account.

- [1. Before you start](#1-before-you-start)
- [2. How the Garmin connection works](#2-how-the-garmin-connection-works)
- [3. Install](#3-install)
- [4. Log in (once)](#4-log-in-once)
- [5. Download your history](#5-download-your-history)
- [6. Connect your AI app](#6-connect-your-ai-app)
- [7. First conversation and commands](#7-first-conversation-and-commands)
- [8. What data is downloaded, and how it stays fresh](#8-what-data-is-downloaded-and-how-it-stays-fresh)
- [9. Workouts on your watch](#9-workouts-on-your-watch)
- [10. Updating, moving, uninstalling](#10-updating-moving-uninstalling)
- [11. Troubleshooting](#11-troubleshooting)

---

## 1. Before you start

You need:

| | Notes |
|---|---|
| **A Garmin watch synced to Garmin Connect** | The server reads what the watch uploads to Garmin Connect. It never talks to the watch directly. |
| **A Garmin Connect email + password** | If you sign in with Google or Apple you have no Garmin password yet: on the Garmin sign-in page choose *Forgot password* to create one. Signing in with Google/Apple keeps working afterwards. |
| **A computer with Windows 10/11, macOS or Linux** | Everything runs on it. No server needed. |
| **An AI app that supports MCP** | **Claude Desktop** (works with the **free** Claude plan), Claude Code (paid plans), Cursor, VS Code… See [which Claude plan do I need?](#which-claude-plan-do-i-need) |

To get the most out of it, **wear the watch at night**. Sleep, HRV, Training Readiness and a
reliable resting heart rate all come from the night. Without them the daily suggestion relies on
Body Battery and training load only, and says so.

### Which Claude plan do I need?

| Plan | What works |
|---|---|
| **Free** | **Claude Desktop** on your computer with selfcoach installed locally (this guide). Not on the phone. Daily message limits are low, but enough for a morning check and a few questions. |
| **Free, with your own server** | One *custom connector* is allowed on Free, so a [remote server](remote.md) also works on claude.ai and the mobile apps. |
| **Pro / Max / Team** | All of the above, plus Claude Code and higher limits. |

`claude mcp add …` commands are for **Claude Code** only. With Claude Desktop you don't need
them: follow [step 6](#claude-desktop-windows-and-mac).

## 2. How the Garmin connection works

Garmin has no public API for individuals. The official
[Garmin Connect Developer Program](https://developer.garmin.com/gc-developer-program/) is for
companies and requires approval. Like every community Garmin tool, this server uses the same
interface as the Garmin Connect website, through the open-source library
[python-garminconnect](https://github.com/cyberjunky/python-garminconnect).

The flow:

```
 you (terminal, once)            your computer                         Garmin
 ───────────────────            ─────────────                         ──────
 selfcoach-mcp login  ── email, password, MFA ──────────────────────────▶ Garmin SSO
                                ◀───────────────────────────────── OAuth tokens
                    ~/.selfcoach/tokens  (password is discarded)

 MCP client starts selfcoach-mcp
   tool call ─▶ local database fresh? ── no ─▶ download recent days ──▶ Garmin Connect API
                      │ yes                     (with tokens, auto-refreshed)
                      ▼
              Markdown summary ─▶ AI model ─▶ answer
```

Key points:

- **The password is used once** to obtain tokens and is never written to disk or logs.
- **Tokens** live in `~/.selfcoach/tokens` (folder `0700`, files `0600`). Treat them like a
  password: anyone with them can read your Garmin account. The library refreshes them
  automatically. You only log in again if Garmin revokes them, for example after a password
  change.
- **Tools never call Garmin for every question.** They read a local database that is refreshed
  in the background (see [section 8](#8-what-data-is-downloaded-and-how-it-stays-fresh)). This
  keeps answers fast and keeps you under Garmin's rate limits.
- If Garmin is unreachable, tools still answer from the local data and tell you it may be stale.

## 3. Install

You install two things: **uv**, a small tool that downloads the right Python by itself, and then
**selfcoach-mcp**.

### Windows

Open **PowerShell** (Start menu → type *PowerShell* → open it) and run:

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

**Close PowerShell and open it again** so the new commands are found. Then:

```powershell
uv tool install git+https://github.com/danielerpl/selfcoach-mcp
```

Check that it worked and note the path it prints. You'll need it in step 6:

```powershell
where.exe selfcoach-mcp
# C:\Users\<you>\.local\bin\selfcoach-mcp.exe
```

In PowerShell, use `where.exe`. Plain `where` is a different command and prints nothing.

### macOS / Linux

Open **Terminal** and run:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Close the terminal and open it again, then:

```bash
uv tool install git+https://github.com/danielerpl/selfcoach-mcp
which selfcoach-mcp
# /Users/<you>/.local/bin/selfcoach-mcp
```

### Checking the install

After this, `selfcoach-mcp` is a normal command in the terminal. If you get *"not recognized"*
(Windows) or *"command not found"* (macOS/Linux), run `uv tool update-shell`, then close and
reopen the terminal.

**For developers**, from a clone instead:
`git clone https://github.com/danielerpl/selfcoach-mcp && cd selfcoach-mcp && uv sync`, then use
`uv run selfcoach-mcp …`.

## 4. Log in (once)

Run this in the terminal (PowerShell on Windows), not inside the AI chat, because it asks for your
password:

```bash
selfcoach-mcp login
```

```
Garmin email: you@example.com
Garmin password (hidden):
MFA code (from email or authenticator app): 123456      ← only if MFA is on
Logged in as Jane Doe. Tokens saved in /Users/you/.selfcoach/tokens
Your password was not stored. You can now start the MCP server.
```

The password does not appear while you type it. That's normal: type it and press Enter.

Then check that everything is in place:

```bash
selfcoach-mcp check
```

```
Tokens:   /Users/you/.selfcoach/tokens OK
Database: sqlite:////Users/you/.selfcoach/garmin.db
Garmin:   OK, connected as Jane Doe (profile 12345678)
Local:    0 activities, 0 days of metrics, last sync never
```

On Windows the folder is `C:\Users\<you>\.selfcoach`.

Notes:

- **MFA**: supported. The code arrives by email or from your authenticator app, depending on
  your Garmin settings.
- **Non-interactive login** (servers, containers): set `GARMIN_EMAIL` and `GARMIN_PASSWORD` in
  the environment for the `login` command only, then unset them. MFA still needs a terminal.
- **China accounts** (garmin.cn): set `SELFCOACH_CHINA=1` for both `login` and the server.
- **Error 429 / "rate limiting"**: Garmin blocks logins that come too fast. Wait 15–30 minutes
  and do not retry in between, because every attempt extends the block.

## 5. Download your history

The first time a tool runs, it downloads the last 60 days by itself. That can take a couple of
minutes, and some apps time out a tool call that slow. It is better to do the first download from
the terminal:

```bash
selfcoach-mcp sync --days 180     # up to 730 days
```

Expect roughly **1–2 seconds per day**. Each day needs about five calls (summary, sleep, HRV,
readiness, training status), and the server pauses between calls on purpose to stay below
Garmin's limits. 180 days takes about 4–6 minutes. You only do this once.

Trends and the training-load baseline get better with more history. Four weeks is the minimum
for meaningful comparisons, and 3–6 months is ideal.

## 6. Connect your AI app

The app starts `selfcoach-mcp` by itself whenever it needs it. You don't run the server by hand
and you don't keep a terminal open.

### Claude Desktop (Windows and Mac)

Works with the **free** Claude plan.

1. Install Claude Desktop from [claude.ai/download](https://claude.ai/download) and sign in.
2. Open **Settings → Developer → Edit Config**. That opens the `claude_desktop_config.json` file
   in your text editor.
3. Replace its content with the block for your system, put in **your** path from step 3, and save.

   **Windows.** Every `\` in the path is written twice:

   ```json
   {
     "mcpServers": {
       "selfcoach": {
         "command": "C:\\Users\\<you>\\.local\\bin\\selfcoach-mcp.exe",
         "env": { "SELFCOACH_LANGUAGE": "Italian" }
       }
     }
   }
   ```

   **Mac:**

   ```json
   {
     "mcpServers": {
       "selfcoach": {
         "command": "/Users/<you>/.local/bin/selfcoach-mcp",
         "env": { "SELFCOACH_LANGUAGE": "Italian" }
       }
     }
   }
   ```

   `SELFCOACH_LANGUAGE` is optional. It sets the language of the ready-made commands, so remove
   that line or change it, for example to `"English"`. If the file already has other servers, add
   the `"selfcoach": {…}` block inside the existing `"mcpServers"` instead of replacing everything.
4. **Quit Claude Desktop completely and reopen it.** Closing the window is not enough:
   - Windows: icon next to the clock (bottom right, maybe under `^`) → right-click → **Quit**.
   - Mac: **Cmd+Q**.
5. Start a new chat and ask *"How am I today?"*. Claude asks permission the first time it uses a
   selfcoach tool.

**Where the ready-made commands are:** in Claude Desktop, typing `/` shows *skills*, not these
commands. Click **+** next to the message box → **selfcoach** → pick `start`, `today`, `week`…
Or just ask in plain words: the tools are used either way.

The file lives in `%APPDATA%\Claude\claude_desktop_config.json` (Windows) or
`~/Library/Application Support/Claude/claude_desktop_config.json` (Mac). If Claude Desktop was
installed from the Microsoft Store the path can differ, so always open it from *Edit Config*.

### Claude Code (paid plans)

```bash
claude mcp add selfcoach -s user -- selfcoach-mcp
```

Check it with `claude mcp list`. The server should appear as connected. Then open a **new**
session: servers are loaded when a session starts, so a session that was already open (or one
resumed with `--continue`) won't see it. Inside the session, `/mcp` → *selfcoach* → *View tools*
lists the tools, and the commands are `/mcp__selfcoach__today` etc.

### Other apps (Cursor, VS Code, Windsurf, …)

Any app that runs local MCP servers works. Add a "stdio" server whose command is the full path to
`selfcoach-mcp` from step 3, with no arguments.

## 7. First conversation and commands

The quickest way in is the **`start`** command. In Claude Desktop pick it from the **+** menu → *selfcoach*;
in Claude Code type `/mcp__selfcoach__start` (type `/selfcoach` and autocomplete does the rest).
It checks what data you have, asks for your goal and explains the routine.

| Command | When |
|---|---|
| `start` | first time |
| `today` | every morning: suggestion + session for today |
| `plan [request] [day]` | one workout on the watch, e.g. `/mcp__selfcoach__plan "5x3' Z4" 2026-03-02` |
| `log [notes]` | after training |
| `week [week_of]` | Sunday: review + next week's plan |
| `progress [weeks]` | every few weeks |
| `goal [description]` | when your goal changes |
| `coach_report [week_of]` | only if you have a coach |

You don't have to use commands: plain questions work too. Try, in your own language:

1. *"Set my goal: 10 km race on 15 March, aiming for under 50 minutes. I can train 4 days a week,
   1 hour max on weekdays."* → `set_goal`
2. *"How am I today? What should I do?"* → `today_status`
3. *"OK, build that session and put it on my watch for tomorrow."* → `schedule_workout`. The
   model should show it to you and ask before sending.
4. After the session: *"Done, RPE 7, legs heavy in the last rep."* → `add_note`, then
   *"How did it go?"* → `analyze_session`
5. Sunday: *"Review my week and plan the next one."* → `weekly_review`

## 8. What data is downloaded, and how it stays fresh

| Data | Garmin source | Used for |
|---|---|---|
| Activities | activity list: duration, HR, HR zones, training load, Training Effect, laps, strength sets | sessions, load, intensity mix |
| Laps / splits | fetched on demand for one activity | lap/moto table, cardiac drift |
| Daily summary | resting HR, stress, Body Battery, steps, intensity minutes | readiness, trends |
| Sleep | duration, sleep score | readiness, reliability of resting HR |
| HRV | overnight average and status | readiness |
| Training Readiness | score, level, recovery time | readiness |
| Training status | acute/chronic load, ACWR, VO2max, load balance | load management |
| Calendar + workouts | planned workouts with their steps and author (you, a coach via Garmin Clipboard, or this server) | plan vs done |

Not every watch produces every metric. For example, Training Readiness and HRV status need
recent models. Missing metrics show as `-` and are left out of the suggestion.

**Refresh policy:**

- Before each tool call, if the last sync is older than 30 minutes
  (`SELFCOACH_AUTO_SYNC_MINUTES`), the last **7 days** are re-downloaded. That's about 35
  calls, a few seconds.
- The last 2 days are always re-read, because Garmin keeps updating them (sleep is processed in
  the morning, activities sync late).
- Older days already stored are not downloaded again, unless you run `sync --force`.
- Your notes and goals live only in the local database. Garmin never sees them.

**Where it's stored:** `~/.selfcoach/garmin.db` (SQLite). It's a regular file, so you can back
it up, copy it to another machine or open it with any SQLite viewer. To use Postgres/Supabase
instead, install with the extra (`uv tool install 'selfcoach-mcp[postgres] @ git+https://github.com/danielerpl/selfcoach-mcp'`)
and set `SELFCOACH_DB_URL=postgresql+psycopg://user:pass@host:5432/db`. The schema is created
automatically.

## 9. Workouts on your watch

`schedule_workout` creates a workout in your Garmin Connect library and places it on your
calendar. On the next watch sync (Bluetooth with the phone app, or Wi-Fi) it appears on the
watch:

- under the calendar / *Training → Workouts*, depending on the model;
- many watches also offer it from the morning report or when you start the matching activity.

It supports warm-up, intervals, recovery, rest, cool-down and repeats. Steps can be time-,
distance- or lap-button-based, with HR zone, HR range, power, pace or cadence targets. Strength
workouts use exercises from Garmin's catalog of 1,500+ exercises, with sets, reps, weight and
rest. Sports without a Garmin workout type (motocross, climbing…) are created as *other* or
*cardio* with time-based steps.

Safeguards:

- The model is instructed to get your agreement before scheduling or removing anything.
  `preview=True` shows the workout without sending it.
- Workouts created here carry *"Planned with selfcoach-mcp"* in the description and are tracked as
  source **AI plan**.
- `remove_workout` only removes workouts created by this server. Workouts from a coach (Garmin
  Clipboard) or other apps are never modified.
- `SELFCOACH_ALLOW_WRITE=0` disables writing entirely.

## 10. Updating, moving, uninstalling

- **Update**: `uv tool upgrade selfcoach-mcp`, then quit and reopen your AI app. From a clone:
  `git pull && uv sync`.
- **Another computer**: copy `~/.selfcoach/` (tokens + database), or log in again there.
- **Log out**: `selfcoach-mcp logout` deletes the tokens and keeps the database.
- **Remove everything**: remove the server from your app's config, run `uv tool uninstall selfcoach-mcp`
  and delete `~/.selfcoach/` (`C:\Users\<you>\.selfcoach` on Windows).
  Workouts already on your Garmin calendar stay there until you delete them in Garmin Connect.

## 11. Troubleshooting

| Symptom | Cause and fix |
|---|---|
| "No valid Garmin tokens found" | Run `selfcoach-mcp login` in a terminal. If you set `SELFCOACH_HOME`/`SELFCOACH_TOKENS`, the client config needs the same values. |
| "Garmin rejected the email/password" | Typo, or a Google/Apple account without a Garmin password (see [section 1](#1-before-you-start)). Test at connect.garmin.com. |
| HTTP 429 / rate limiting | Too many logins or requests. Wait 15–30 minutes without retrying. Don't run several syncs in parallel. |
| Tool times out on first use | The initial download is running. Run `selfcoach-mcp sync --days 60` from the terminal, then retry. |
| "Could not sync with Garmin, showing cached data" | Garmin is unreachable or tokens expired. Answers use local data; run `selfcoach-mcp check`. |
| Resting HR marked ⚪ unreliable | No sleep recorded that night, so Garmin estimated it during the day. Wear the watch at night. |
| Tools or commands not showing in Claude Code | Open a new session (not `--continue`), then `/mcp`. Check `claude mcp list` shows *selfcoach ✔ Connected*. |
| Not available on claude.ai, the mobile app or in Connectors | A **local** server only works for clients on that computer (Claude Code, Claude Desktop, Cursor…), and each client has its own config. For claude.ai and mobile use [remote mode](remote.md). |
| Server not showing in Claude Desktop | Use the **full path** to `selfcoach-mcp` (`where.exe selfcoach-mcp` on Windows, `which selfcoach-mcp` on Mac). On Windows double every `\` in the JSON. Check the JSON is valid (no missing commas or braces). Quit the app completely and reopen it. Logs: `%APPDATA%\Claude\logs\mcp-server-selfcoach.log` (Windows) or `~/Library/Logs/Claude/mcp-server-selfcoach.log` (Mac). |
| `claude : The term 'claude' is not recognized` | That's a Claude Code command. With Claude Desktop you don't need it: follow [step 6](#claude-desktop-windows-and-mac). |
| `selfcoach-mcp : The term … is not recognized` / `command not found` | Close and reopen the terminal after installing. If it persists, run `uv tool update-shell`, then reopen the terminal. |
| `uv` not recognized right after installing it (Windows) | Close and reopen PowerShell. |
| Commands (`start`, `today`…) not found with `/` in Claude Desktop | In Claude Desktop they are in the **+** menu → *selfcoach*. `/` only lists skills. |
| `UnicodeEncodeError` in the terminal on Windows | Fixed in 0.4.1. Update with `uv tool upgrade selfcoach-mcp`. |
| Workout not on the watch | Sync the watch with Garmin Connect. Check that the watch model supports structured workouts for that sport. |
| Exercise name rejected | The error lists the closest names in Garmin's catalog. The model retries with one of them. |
| Everything broke after a Garmin change | Update (see [section 10](#10-updating-moving-uninstalling)). Fixes usually land quickly in python-garminconnect. If not, open an issue. |
