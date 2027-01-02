"""Runs one channel of 3D animal stories. GitHub Actions calls it from the channel's own project, where config.json and state.json live.

    python bot.py plan    reads your reply, picks or writes the next story, records the voice      (work folder: out/)
    python bot.py post    uploads the finished video and remembers it
"""
import datetime as dt
import json
import os
import pathlib
import re
import sys
import traceback

import requests

CODE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
E, OUT = os.environ, pathlib.Path("out")
DEFAULT = {"auto_publish_hours": 0, "every_days": 1, "disclose_synthetic_media": True, "language": "en", "timezone": "UTC", "topics": []}


def load(name, default):
    p = pathlib.Path(name)
    return json.loads(p.read_text()) if p.exists() else default


CFG, STATE = {**DEFAULT, **load("config.json", {})}, load("state.json", {})


def now():
    return dt.datetime.now(dt.timezone.utc)


def save():
    STATE["log"] = STATE.get("log", [])[-40:]
    pathlib.Path("state.json").write_text(json.dumps(STATE, indent=1, ensure_ascii=False) + "\n")


def say(text):
    """Shows a message in the app and, if alerts are on, on your phone."""
    print(text)
    STATE.setdefault("log", []).append({"at": now().isoformat(timespec="seconds"), "text": text})
    if E.get("NTFY_TOPIC"):
        first, _, rest = text.partition("\n")
        url = re.search(r"https://youtu\.be/\S+", text)
        head = {"Title": first[:200].encode(), **({"Click": url.group(0)} if url else {})}
        try:
            requests.post(f"https://ntfy.sh/{E['NTFY_TOPIC']}", data=(rest.strip() or first)[:3500].encode(), headers=head, timeout=60)
        except requests.RequestException:
            pass  # an alert that doesn't arrive must not stop a video


def output(**values):
    if E.get("GITHUB_OUTPUT"):
        with open(E["GITHUB_OUTPUT"], "a") as f:
            f.writelines(f"{k}={v}\n" for k, v in values.items())
    print(values)


def yt():
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    return build("youtube", "v3", cache_discovery=False, credentials=Credentials(None, refresh_token=E["YT_REFRESH_TOKEN"], client_id=E["YT_CLIENT_ID"],
                 client_secret=E["YT_CLIENT_SECRET"], token_uri="https://oauth2.googleapis.com/token"))


def status(publish_at=None, public=False):
    return {"privacyStatus": "public" if public else "private", "selfDeclaredMadeForKids": False, "containsSyntheticMedia": bool(CFG["disclose_synthetic_media"]),
            **({"publishAt": publish_at} if publish_at else {})}


def answer(reply):
    """"yes" publishes the video that waits, "skip" leaves it private."""
    p = STATE.get("pending")
    if not p or not p.get("video"):
        return
    url = f"https://youtu.be/{p['video']}"
    if reply in ("yes", "post", "publish"):
        yt().videos().update(part="status", body={"id": p["video"], "status": status(public=True)}).execute()
        STATE.setdefault("published", []).append({"id": p["video"], "title": p["title"], "date": now().date().isoformat()})
        STATE["pending"] = None
        say(f"PUBLISHED: {p['title']}\n{url}")
    elif reply == "skip":
        yt().videos().update(part="status", body={"id": p["video"], "status": status()}).execute()
        STATE["pending"] = None
        say(f"SKIPPED: {p['title']}\nIt stays private on your channel: {url}")
    elif p.get("publish_at") and p["publish_at"] < now().strftime("%Y-%m-%dT%H:%M:%SZ"):
        STATE.setdefault("published", []).append({"id": p["video"], "title": p["title"], "date": p["publish_at"][:10]})
        STATE["pending"] = None


def due():
    tried = STATE.get("last_try")  # a video that failed is tried again later the same day, not every time the bot wakes up
    if tried and now() - dt.datetime.fromisoformat(tried) < dt.timedelta(hours=8):
        return False
    last = STATE.get("last_made")
    return not last or now() - dt.datetime.fromisoformat(last) > dt.timedelta(days=CFG["every_days"], hours=-3)


def next_story():
    """A finished story this channel hasn't had yet, or a new one written by Gemini. Returns (name, episode) or None."""
    used = set(STATE.get("stories", []))
    try:
        import writer
        return writer.write(CFG, STATE)
    except Exception as e:  # the finished stories are the backup
        traceback.print_exc()
        why = type(e).__name__
    for f in sorted((CODE / "episodes").glob("*.json")):
        if f.stem not in used:
            return f.stem, json.loads(f.read_text())
    say(f"NO VIDEO TODAY\nGemini couldn't write a new story ({why}) and every finished story has been used. The bot tries again tomorrow.")
    return None


def plan():
    reply = E.get("REPLY", "").strip().lower()
    missing = [k for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN") if not E.get(k)]
    STATE["last_run"] = now().isoformat(timespec="seconds")
    if missing:
        say("Setup not finished. Missing: " + ", ".join(missing))
        save()
        return output(draw="false")
    answer(reply)
    if reply or STATE.get("pending") or not (due() or E.get("FORCE") == "workflow_dispatch"):
        save()
        return output(draw="false")
    STATE["last_try"] = now().isoformat(timespec="seconds")
    found = next_story()
    if not found:
        save()
        return output(draw="false")
    name, episode = found
    import prepare
    OUT.mkdir(exist_ok=True)
    (OUT / "story.json").write_text(json.dumps(episode, ensure_ascii=False, indent=1))
    (OUT / "name.txt").write_text(name)
    prepare.prepare(OUT / "story.json", OUT)
    save()
    output(draw="true")


def post():
    from googleapiclient.http import MediaFileUpload
    episode, name = json.loads((OUT / "story.json").read_text()), (OUT / "name.txt").read_text()
    if name in STATE.get("stories", []):
        return print("This story was already uploaded.")
    if not (OUT / "video.mp4").exists():
        say(f"VIDEO NOT MADE: {episode['title']}\nDrawing it on GitHub failed. The bot tries again with a new story later today.")
        return save()
    hours = CFG["auto_publish_hours"]
    at = (now() + dt.timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:00Z") if hours else None
    text = episode["description"].replace("{sources}", "\n".join(episode["sources"])) + "\n\n3D animation. The voice is AI-generated."
    body = {"snippet": {"title": episode["title"][:100], "categoryId": "27", "description": text[:4900], "tags": episode["tags"][:15], "defaultLanguage": CFG["language"]}, "status": status(at)}
    vid = yt().videos().insert(part="snippet,status", body=body, media_body=MediaFileUpload(str(OUT / "video.mp4"), resumable=True)).execute()["id"]
    STATE.setdefault("stories", []).append(name)
    STATE["last_made"] = now().isoformat(timespec="seconds")
    STATE["pending"] = {"title": episode["title"], "script": " ".join(x["say"] for x in episode["lines"]), "video": vid, "publish_at": at, "check": episode["sources"]}
    save()
    say(f"{'GOES PUBLIC IN ' + str(hours) + ' HOURS' if at else 'READY FOR YOU'}: {episode['title']}\nhttps://youtu.be/{vid}\n\n" +
        ("Press Skip in the app to stop it." if at else "Watch it, then press Publish or Skip in the app."))
    save()


if __name__ == "__main__":
    try:
        {"plan": plan, "post": post}[sys.argv[1]]()
    except Exception as e:
        print(traceback.format_exc()[-3000:])
        reason = str(e)
        if "invalid_grant" in reason:
            reason = "Google signed the bot out. Open the app, go to Settings, press YouTube and sign in again."
        elif "quota" in reason.lower():
            reason = "YouTube's upload limit for today is used up. The bot tries again tomorrow."
        say(f"Bot error: {type(e).__name__}: {re.sub(r'(key|token|secret)=[^&\s]+', r'\1=...', reason)[:500]}")
        save()
        output(draw="false")
        sys.exit(1)
