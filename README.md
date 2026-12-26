# 🧶 Ugly Sweater Voice Secretary

A gloriously tacky personal secretary agent, built during **Fly.io Hack-mas 2026**
(Dec 26, 2026 – Jan 1, 2027) for the **Ugliest Sweater Award**. The interface is a
crime scene of clashing knit patterns, Comic Sans, marquees and blinking text —
on purpose. Under the pom-poms, she actually works.

## What she does

- **Todos, notes, reminders** — `todo buy pom-poms`, `note ...`, `remind me to ...`,
  `done pom-poms` (中文也行：待办 / 记一下 / 提醒我 / 完成）
- **Daily briefing** — `briefing` / `简报`
- **GitHub patrol** — `github patrol` / `巡逻` lists your freshest repositories
- **Voice** — she speaks every reply (browser speech synthesis, pitch/speed sliders),
  and takes voice input where the browser supports it. Press **Ciallo!** for morale.
- **Uglier button** — sweater level goes up to 10. It never goes down.
- **Memory** — state persists in `data/state.json` on the Sprite's disk, so she
  remembers everything across sleeps and restarts.

Anything she doesn't understand is filed as a note. The boss's words are never lost.

## Architecture

```
Browser ──HTTPS──▶ Sprite `http` service (port 8080)
                     server.py  (Python stdlib only, zero dependencies)
                     agent.py   (intent parser + briefing + GitHub patrol)
                     data/state.json  (persistent on the Sprite disk)
                          │
                          └──▶ Sprites connector gateway ──▶ GitHub API
                               (credential held by Fly.io;
                                the token never enters the Sprite)
```

**Sprites connector:** the GitHub patrol calls GitHub through a Sprites
connector. On Sprites 2 the agent discovers the gateway with
`sprite-env connectors find github` and calls `<gateway>/user/repos?...` with no
Authorization header — the gateway authenticates the Sprite and attaches the
stored credential. `GITHUB_GATEWAY_URL` can override discovery. When no
connector exists (local dev), it falls back to the unauthenticated public API
and labels the reply as a fallback.

## Run it

Locally:

```sh
python3 server.py          # http://localhost:8080
python3 -m unittest discover tests
```

On a Sprite:

```sh
fly sprites create -o <org> ugly-sweater-secretary --skip-console
# copy this repo into the Sprite, then register the service:
fly sprites services register -o <org> -s ugly-sweater-secretary http --port 8080 -- python3 /home/sprite/app/server.py
fly sprites url -o <org> ugly-sweater-secretary   # then make the URL public for the demo
```

Connect the GitHub connector in the Fly.io dashboard (organization →
Connectors → Add connection → GitHub), grant it to this Sprite, and the patrol
switches from public fallback to the gateway automatically.

## Demo script (60 seconds)

1. Open the demo URL. Apologize for nothing.
2. Click **Ciallo!** — she greets you out loud.
3. Type `todo win the ugliest sweater award`, then `remind me to feed the pom-poms`.
4. Click **Briefing** — she reads your day back to you.
5. Click **GitHub patrol** — freshest repos, fetched through the Sprites connector.
6. Click **Uglier!** a few times. Grandma has been notified.

MIT licensed. No sweaters were harmed.
