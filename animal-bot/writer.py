"""Writes a new story with Gemini. The facts come from Wikipedia articles that are fetched first, so every source is real and every claim can be checked against them."""
import json
import os
import pathlib
import random
import re
import time

import requests

import library

MODELS = ["gemini-flash-latest", "gemini-flash-lite-latest"]
ARTICLES = {"penguin": ["Emperor penguin"], "polar bear": ["Polar bear"], "brown bear": ["Brown bear"], "elephant": ["African bush elephant", "Elephant"], "giraffe": ["Giraffe"], "hippo": ["Hippopotamus"],
            "crocodile": ["Nile crocodile", "Crocodile"], "shark": ["Great white shark"], "octopus": ["Giant Pacific octopus", "Octopus"]}
AGENT = {"User-Agent": "animal-story-bot/1.0 (https://github.com/destro0007/youtube-autopilot-app)"}
HERE = pathlib.Path(__file__).resolve().parent
USED_UP = set()


def models():
    """The models to try, in order. If both names are retired, asks Google which Flash models exist now."""
    yield from MODELS
    try:
        found = requests.get("https://generativelanguage.googleapis.com/v1beta/models", params={"pageSize": 200}, headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]}, timeout=60).json().get("models", [])
    except (requests.RequestException, ValueError):
        return
    names = [m["name"].split("/")[-1] for m in found if "generateContent" in m.get("supportedGenerationMethods", [])]
    yield from sorted((n for n in names if re.fullmatch(r"gemini-[\d.]+-flash(-lite)?", n)), key=lambda n: (float(re.search(r"\d+(\.\d+)?", n)[0]), "lite" not in n), reverse=True)[:3]


def gemini(prompt):
    last = None
    for model in models():
        for wait in (0, 10, 30, 60):
            if model in USED_UP:
                break
            time.sleep(wait)
            try:
                r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent", headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]}, timeout=300,
                                  json={"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"responseMimeType": "application/json"}})
            except (requests.ConnectionError, requests.Timeout) as e:
                last = e
                continue
            if r.ok:
                try:
                    return r.json()["candidates"][0]["content"]["parts"][0]["text"]
                except (KeyError, IndexError):  # an empty answer: ask again
                    last = RuntimeError("Gemini sent an empty answer")
                    continue
            last = RuntimeError(f"Gemini answered {r.status_code}")
            print(model, r.status_code, flush=True)
            if r.status_code == 429 and "PerDay" in r.text:
                USED_UP.add(model)
            if r.status_code != 429 and r.status_code < 500:
                break
    raise last or RuntimeError("Every free Gemini model is used up for today")


def read(title):
    """The text of one Wikipedia article and its address."""
    r = requests.get("https://en.wikipedia.org/w/api.php", headers=AGENT, timeout=60,
                     params={"action": "query", "prop": "extracts|info", "inprop": "url", "explaintext": 1, "redirects": 1, "titles": title, "format": "json", "formatversion": 2})
    r.raise_for_status()
    page = r.json()["query"]["pages"][0]
    text = re.split(r"\n== (?:See also|References|Notes|Further reading|External links) ==", page.get("extract", ""))[0]
    return {"title": page["title"], "url": page.get("fullurl", ""), "text": text[:45000]}


def idea(state):
    """An animal and a place this channel hasn't had yet; the animals take turns."""
    done = [tuple(x) for x in state.get("combos", [])]
    combos = [(a, p) for a in library.ANIMALS for p in library.PLACES if (a in library.SWIMMERS) == (p == "swimming pool")]
    times = {c: done.count(c) for c in combos}
    fewest = min(times.values())
    fresh = [c for c in combos if times[c] == fewest]
    for recent in ([a for a, _ in done[-5:]], [a for a, _ in done[-1:]], []):
        pick = [c for c in fresh if c[0] not in recent]
        if pick:
            most = max(sum(c[0] == x[0] for x in pick) for c in pick)  # animals with many rooms left go first, so the end isn't one animal over and over
            return random.choice([c for c in pick if sum(c[0] == x[0] for x in pick) == most])


def prompt(animal, place, articles, before):
    example = [x["say"] for x in json.loads((HERE / "episodes/penguin.json").read_text())["lines"]]
    return f"""You write one short, funny, fact-based 3D animated video for YouTube: what would it really take to keep a {animal} in your {place}?

HOW THE STORY WORKS
- The first line says what you need, and it sounds easy. Then each problem follows from the last fix: "but now...". A problem gets 1 to 3 lines, then a fix.
- Exactly 6 fixes. Each fix is bigger and sillier than the one before, but it solves a real need of the animal.
- The last line leads straight back into the first line, so the video loops. Don't say goodbye and don't ask for likes.
- Speak to the viewer as "you". Call the animal "he". Short spoken sentences, simple words, dry humour. Write numbers as words.
- Never make cruelty funny. The animal is the hero, and the viewer is the one who didn't think it through.

FACTS
- Every fact about the animal must be in the articles below. If a fact isn't there, don't use it. The fixes may be silly, the facts may not.
- Use surprising numbers from the articles and make them easy to picture.

WHAT THE 3D TOOLS CAN SHOW
- Effects that change the whole room: {", ".join(library.EFFECTS)}.
- Things that drop into the room: {", ".join(library.THINGS)}.
- Each fix uses one of these, never the same one twice. Use 2 to 4 effects and the rest things. Fix "friends" brings more of the same animal.
- What a line says must fit what is shown. Don't describe anything the tools can't show as if the viewer sees it.
- moods: {", ".join(sorted(library.MOODS))}. shots: wide, close (the face), low, top, side, thing.

LENGTH: 16 to 22 lines, 210 to 260 words together, at most 24 words in a line.

TONE, from another video (don't reuse its jokes or sentences):
{json.dumps(example, ensure_ascii=False)}

TITLES ALREADY USED, make something different: {json.dumps(before[-40:], ensure_ascii=False)}

Answer with JSON only:
{{"title": "a question or a claim that makes people curious, under 70 letters", "description": "2 sentences, and a line that wild animals don't belong in homes", "tags": ["6 to 10 tags"],
 "lines": [{{"say": "the spoken line", "mood": "one mood", "shot": "one shot", "fact": "the words in the article that prove this line, or empty for a joke"}},
           {{"say": "So you bring in a freezer.", "mood": "happy", "shot": "wide", "fact": "", "fix": {{"name": "FREEZER", "use": "freezer"}}}}]}}
"fix" is only on the line where the fix arrives. Its name is 1 or 2 short words without THE, and the line should end with that word.

ARTICLES
{articles}"""


def parse(text):
    story = json.loads(re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M))
    return story[0] if isinstance(story, list) else story


def squash(s):
    return re.sub(r"[^a-z0-9]+", " ", str(s).lower()).strip()


def unproven(story, source):
    """Lines that quote a proof which isn't in the articles."""
    have, bad = squash(source), []
    for x in story.get("lines", []):
        quote = squash(x.get("fact", ""))
        if quote and quote not in have:
            bad.append(f"line {x.get('say')!r}: its proof isn't word for word in the articles. Copy the exact words (one continuous piece), or remove the claim")
        if not quote and re.search(r"\d|\b(hundred|thousand|million|percent|degrees|kilos?|kilograms|tons?|pounds|metres|meters|miles)\b", str(x.get("say", "")), re.I) and not x.get("fix"):
            bad.append(f"line {x.get('say')!r} has a number but no proof from the articles")
    return bad


def write(cfg, state):
    """Returns (name, episode)."""
    animal, place = idea(state)
    found = [read(t) for t in ARTICLES[animal]]
    found = [a for a in found if len(a["text"]) > 2000]
    if not found:
        raise RuntimeError("Wikipedia didn't answer")
    source = "\n\n".join(f"# {a['title']}\n{a['text']}" for a in found)
    ask = prompt(animal, place, source, [p["title"] for p in state.get("published", [])] + state.get("titles", []))
    if cfg.get("topics"):
        ask += f"\n\nThe owner of the channel also asks: {json.dumps(cfg['topics'], ensure_ascii=False)[:600]}"
    extra, checked, bad = "", False, []
    for _ in range(6):
        try:
            story = parse(gemini(ask + extra))
            story.update(animal=animal, place=place, sources=[a["url"] for a in found])
            bad = library.problems(story) + unproven(story, source)
        except (ValueError, AttributeError, TypeError, KeyError) as e:
            story, bad = None, [f"the answer wasn't the JSON that was asked for ({type(e).__name__})"]
        if story and not bad:
            if checked:
                break
            checked = True  # one more look with fresh eyes: does each proof really say what the line claims?
            extra = (f"\n\nYOUR STORY\n{json.dumps(story, ensure_ascii=False)}\n\nNow check it like a strict editor. For every line: does its proof really say what the line says, with the same number and unit? "
                     "Does each problem follow from the last fix? Is it funny without being mean? Does the last line lead into the first? Correct what isn't right and answer with the whole story as JSON.")
            continue
        extra = f"\n\nYOUR LAST ANSWER\n{json.dumps(story, ensure_ascii=False)}\n\nIt has these problems. Correct them and answer with the whole story as JSON:\n- " + "\n- ".join(bad[:20])
    if not story or bad:
        raise ValueError("the story kept having problems: " + "; ".join(bad)[:400])
    if cfg.get("voice") is not None:
        story["voice"] = cfg["voice"]
    state.setdefault("combos", []).append([animal, place])
    state.setdefault("titles", []).append(story["title"])
    episode = library.compile_story(story)
    return re.sub(r"[^a-z0-9]+", "-", story["title"].lower()).strip("-")[:60], episode
