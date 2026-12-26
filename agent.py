"""Ugly Sweater Voice Secretary — the agent brain.

A deliberately tacky personal secretary that actually works:
todos, notes, reminders, a daily briefing, and a GitHub patrol
that calls GitHub through a Sprites connector gateway so the
token never lands on the Sprite.
"""
import json
import os
import re
import subprocess
import urllib.request
import urllib.error
from datetime import datetime, timezone

DATA_DIR = os.environ.get("SECRETARY_DATA_DIR", os.path.join(os.path.dirname(__file__), "data"))
DATA_FILE = os.path.join(DATA_DIR, "state.json")

JOKES = [
    "Why did the sweater go to therapy? Too many loose threads in its life.",
    "My sweater has 47 patterns. None of them match. Neither do I.",
    "I asked for a raise. They gave me another pom-pom.",
    "This interface was knitted by grandma. Grandma has seen things.",
]

CIALLO_LINES = [
    "Ciallo! Your secretary is awake and wearing the sweater again.",
    "Ciallo ciallo! Pom-poms polished, clipboard ready.",
    "Ciallo! Fashion police have been notified. We proceed anyway.",
]


def load_state():
    try:
        with open(DATA_FILE, encoding="utf-8") as f:
            state = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        state = {}
    state.setdefault("todos", [])
    state.setdefault("notes", [])
    state.setdefault("reminders", [])
    state.setdefault("sweater_level", 1)
    return state


def save_state(state):
    os.makedirs(DATA_DIR, exist_ok=True)
    tmp = DATA_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    os.replace(tmp, DATA_FILE)


# ---------------------------------------------------------------- connector

def github_gateway_base():
    """Find the Sprites connector gateway for GitHub, if one is connected.

    On Sprites 2, `sprite-env connectors find github` prints the gateway URL
    for this Sprite. GITHUB_GATEWAY_URL overrides it (also used in tests).
    Returns None when no connector is available.
    """
    env = os.environ.get("GITHUB_GATEWAY_URL", "").strip()
    if env:
        return env.rstrip("/")
    try:
        out = subprocess.run(
            ["sprite-env", "connectors", "find", "github"],
            capture_output=True, text=True, timeout=10,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return None
    if out.returncode != 0:
        return None
    for token in out.stdout.split():
        if token.startswith("http://") or token.startswith("https://"):
            return token.rstrip("/")
    return None


def github_patrol():
    """Latest repo activity, via the Sprites connector when available.

    The connector gateway attaches the stored GitHub credential; this code
    never sees a token. Without a connector (local dev / public demo) it
    falls back to the unauthenticated public API and says so.
    """
    username = os.environ.get("GITHUB_USERNAME", "lunxianzainawanxia1")
    gateway = github_gateway_base()
    if gateway:
        url = gateway + "/user/repos?sort=updated&per_page=5"
        source = "Sprites connector gateway (token stayed off the Sprite)"
    else:
        url = f"https://api.github.com/users/{username}/repos?sort=updated&per_page=5"
        source = "public GitHub API fallback (no connector found on this box)"
    req = urllib.request.Request(url, headers={"User-Agent": "ugly-sweater-secretary"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            repos = json.load(resp)
    except (urllib.error.URLError, json.JSONDecodeError, TimeoutError) as e:
        return f"GitHub patrol tripped over its own scarf: {e}"
    if not isinstance(repos, list) or not repos:
        return (f"GitHub patrol via {source}: the closet is empty — no repositories "
                "visible yet. Connect the GitHub connector and she'll see the private knitwear too.")
    lines = [f"GitHub patrol via {source} — freshest repos:"]
    for r in repos[:5]:
        lines.append(f"• {r.get('full_name', '?')} (★{r.get('stargazers_count', 0)}, "
                     f"pushed {str(r.get('pushed_at', ''))[:10]})")
    return "\n".join(lines)


# ------------------------------------------------------------------- intents

def briefing(state):
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    open_todos = [t for t in state["todos"] if not t["done"]]
    lines = [f"Briefing, {now}. Sweater level {state['sweater_level']} (it only goes up)."]
    lines.append(f"Open todos: {len(open_todos)}")
    lines += [f"  ☐ {t['text']}" for t in open_todos[:5]]
    lines.append(f"Notes on the clipboard: {len(state['notes'])}")
    lines.append(f"Reminders pinned to the pom-poms: {len(state['reminders'])}")
    lines += [f"  ⏰ {r['text']}" for r in state["reminders"][:5]]
    return "\n".join(lines)


def handle(message, state):
    """One chat turn. Mutates state; caller persists. Returns reply text."""
    msg = message.strip()
    low = msg.lower()

    m = re.match(r"(?:add todo|todo|待办)[:：]?\s+(.+)", msg, re.I)
    if m:
        state["todos"].append({"text": m.group(1), "done": False,
                                "at": datetime.now(timezone.utc).isoformat()})
        return f"Pinned to the sweater: ☐ {m.group(1)}"

    m = re.match(r"(?:note|记一下|笔记)[:：]?\s+(.+)", msg, re.I)
    if m:
        state["notes"].append({"text": m.group(1),
                                "at": datetime.now(timezone.utc).isoformat()})
        return f"Written on the clipboard in glitter pen: {m.group(1)}"

    m = re.match(r"(?:remind me to|remind|提醒我|提醒)[:：]?\s+(.+)", msg, re.I)
    if m:
        state["reminders"].append({"text": m.group(1),
                                    "at": datetime.now(timezone.utc).isoformat()})
        return f"Pom-pom alarm set: ⏰ {m.group(1)}"

    m = re.match(r"(?:done|finish|完成)\s+(.+)", msg, re.I)
    if m:
        needle = m.group(1).lower()
        for t in state["todos"]:
            if not t["done"] and needle in t["text"].lower():
                t["done"] = True
                return f"Checked off with a flourish: ☑ {t['text']}"
        return "No open todo matches that. The sweater shrugs."

    if any(k in low for k in ("github", "patrol", "巡逻")):
        return github_patrol()

    if any(k in low for k in ("briefing", "简报", "today", "今天")):
        return briefing(state)

    if "ciallo" in low:
        return CIALLO_LINES[len(state["notes"]) % len(CIALLO_LINES)]

    if any(k in low for k in ("joke", "笑话")):
        return JOKES[(len(state["todos"]) + len(state["notes"])) % len(JOKES)]

    if any(k in low for k in ("uglier", "更丑", "丑一点")):
        state["sweater_level"] = min(state["sweater_level"] + 1, 10)
        lvl = state["sweater_level"]
        flavor = [
            "A reindeer has been sewn on. It blinks.",
            "Tinsel levels rising. The office party fears us.",
            "Grandma added a second snowman. He has a name now.",
            "The sweater hums carols when nobody is looking.",
            "Pom-pom density critical. Fashion police have retired.",
        ][min(lvl - 2, 4)] if lvl >= 2 else "Grandma has been notified."
        return f"Sweater level {lvl} / 10. {flavor}"

    if any(k in low for k in ("help", "帮助", "你能做什么")):
        return ("I can: `todo <thing>`, `note <thing>`, `remind me to <thing>`, "
                "`done <thing>`, `briefing`, `github patrol`, `joke`, `ciallo`, "
                "and `uglier` if you dare. 支持中文：待办 / 记一下 / 提醒我 / 简报 / 巡逻。")

    # Default: treat it as a note so nothing the boss says is ever lost.
    state["notes"].append({"text": msg, "at": datetime.now(timezone.utc).isoformat()})
    return f"Noted, boss (filed under glitter): {msg}"
