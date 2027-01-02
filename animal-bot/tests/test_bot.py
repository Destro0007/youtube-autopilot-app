"""python tests/test_bot.py: the writer and the bot with a pretend Gemini, Wikipedia and YouTube. Nothing leaves this machine."""
import json, os, pathlib, random, sys, tempfile
HERE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
os.chdir(tempfile.mkdtemp())
os.environ.update(YT_CLIENT_ID="a", YT_CLIENT_SECRET="b", YT_REFRESH_TOKEN="c", GEMINI_API_KEY="g")
import bot, library, timeline, writer

FACT = "An adult eats about 150 kg of plants every day"
say = lambda i: f"He needs something else from you today, and nobody told you about number {'abcdefghijklmnopqrst'[i]}."
lines = [{"say": say(i), "mood": "happy", "shot": ["wide", "close", "low", "side"][i % 4], "fact": ""} for i in range(18)]
for i, use in zip((2, 5, 8, 11, 14, 17), ("hay", "mud", "friends", "fan", "ball", "bigger room")):
    lines[i] = {"say": f"So you bring in the {use}.", "mood": "happy", "shot": "wide", "fact": "", "fix": {"name": use.split()[0].upper(), "use": use}}
lines[1] = {"say": "He eats a hundred and fifty kilos of plants every day.", "mood": "hungry", "shot": "close", "fact": "eats about 150 kg of plants every day"}
good = {"title": "Could You Keep an Elephant at Home?", "description": "It starts with hay. Wild animals don't belong in homes.", "tags": ["elephant"], "lines": lines}
wrong = json.loads(json.dumps(good)); wrong["lines"][1]["fact"] = "eats 900 kg every day"; wrong["lines"][2]["fix"]["use"] = "rocket"
asked = []
def fake(prompt):
    asked.append(prompt)
    return ["not json", json.dumps(wrong), "```json\n" + json.dumps(good) + "\n```", json.dumps(good)][len(asked) - 1]
writer.gemini = fake
writer.read = lambda t: {"title": t, "url": "https://en.wikipedia.org/wiki/" + t.replace(" ", "_"), "text": (FACT + ". ") * 90}
writer.idea = lambda s: ("elephant", "living room")
state = {}
name, ep = writer.write({}, state)
assert len(asked) == 4 and "rocket" in asked[2] and "isn't word for word" in asked[2] and "strict editor" in asked[3]
assert name == "could-you-keep-an-elephant-at-home" and timeline.problems(ep) == [] and len(ep["icons"]) == 6 and state["combos"] == [["elephant", "living room"]]
import importlib; importlib.reload(writer)
s = {}
for _ in range(22):  # every combination once before any comes back, and no animal twice in a row
    c = writer.idea(s); assert list(c) not in s.get("combos", []) and (not s or c[0] != s["combos"][-1][0]); s.setdefault("combos", []).append(list(c))

calls = []
class Call:
    def __init__(self, r): self.r = r
    def execute(self): return self.r
class Videos:
    def update(self, **k): calls.append(k); return Call({})
    def insert(self, **k): calls.append(k); return Call({"id": "vid1"})
bot.yt = lambda: type("Y", (), {"videos": lambda s: Videos()})()
import prepare; prepare.prepare = lambda a, b: None
writer.write = lambda c, s: (name, ep)
made = []; bot.output = lambda **k: made.append(k["draw"])
bot.plan(); assert made == ["true"]
bot.post(); assert not bot.STATE.get("pending") and "NOT MADE" in bot.STATE["log"][-1]["text"]  # drawing failed
bot.plan(); assert made[-1] == "false"  # not again right away
bot.OUT.joinpath("video.mp4").write_bytes(b"x")
bot.post(); body = calls[-1]["body"]
assert body["status"] == {"privacyStatus": "private", "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True} and "wikipedia.org" in body["snippet"]["description"]
assert bot.STATE["pending"]["video"] == "vid1"
os.environ["FORCE"] = "workflow_dispatch"; bot.plan(); assert made[-1] == "false"  # one waits for an answer
os.environ["REPLY"] = "yes"; bot.plan(); assert calls[-1]["body"]["status"]["privacyStatus"] == "public" and bot.STATE["published"][0]["id"] == "vid1" and not bot.STATE["pending"]
saved = json.loads(pathlib.Path("state.json").read_text()); assert saved["stories"] == [name]
import sounds
pathlib.Path("lex.txt").write_text("animal ˈ æ n\nfamily f i\nsmart s m ˈ ɑ ɹ t\nbox b ɑ k s\nbe b i\n"); pathlib.Path("own.txt").write_text("that's ð z\n")
new = {w: "".join(x) for w, x in sounds.missing(["animals", "families", "smartest", "boxes", "that's", "be"], "lex.txt", "own.txt").items()}
assert new == {"animals": "ˈænz", "families": "fiz", "smartest": "smˈɑɹtɪst", "boxes": "bɑksɪz"}, new  # no word is skipped
print("Bot test passed")
