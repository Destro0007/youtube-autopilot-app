"""What a written story may use, and how its simple lines become cameras and cues. Needs no Blender, so the writer can check itself."""
# animal: height, half length, head (y, z), the word for how it moves
ANIMALS = {"penguin": (1.1, .3, (-.1, .98)), "polar bear": (1.45, 1.4, (-1.15, 1.15)), "brown bear": (1.45, 1.4, (-1.15, 1.15)), "elephant": (2.45, 1.7, (-1.2, 1.85)), "giraffe": (4.15, 1.2, (-1.4, 3.8)),
           "hippo": (1.4, 1.6, (-1.3, 1.0)), "crocodile": (.6, 2.1, (-1.1, .38)), "shark": (1.3, 1.4, (-.95, 1.0)), "octopus": (.75, .6, (-.1, .4))}
PLACES = {"bedroom", "living room", "bathroom", "swimming pool"}
MOODS = {"happy", "hot", "cold", "sad", "hungry", "sick", "scared", "bored", "sleepy", "angry", "curious", "calm"}
SHOTS = {"wide", "close", "low", "top", "side", "thing"}
EFFECTS = {"freezer": "severe_cold", "snow": "cloudy_snowing", "sand": "landscape", "grass": "grass", "heat": "local_fire_department", "night": "dark_mode", "water": "pool", "mud": "water_drop",
           "friends": "groups", "bigger room": "open_in_full"}
THINGS = {"fish": "set_meal", "meat": "lunch_dining", "hay": "agriculture", "leaves": "eco", "fruit": "spa", "bucket": "takeout_dining", "ball": "sports_soccer", "tyre": "trip_origin", "fan": "air",
          "lamp": "light_mode", "fence": "fence", "vitamins": "medication", "tree": "park", "rock": "terrain", "shower": "shower", "jar": "inventory_2"}
SWIMMERS = {"shark"}
SOUNDS = {"freezer": "panels", "snow": "snow", "sand": "snow", "grass": "pops", "heat": "hum", "night": "click", "water": "splash", "mud": "splash", "friends": "pops", "bigger room": "saw", "fan": "fan", "shower": "hiss",
          "lamp": "click", "ball": "pop", "fish": "drop", "meat": "drop", "vitamins": "pop"}
MOOD_SOUNDS = {"hot": "pant", "sick": "cough", "angry": "honk", "scared": "womp", "hungry": "gulp"}
SLOTS = [(1.25, -.55), (-1.25, -.5), (1.35, .6), (-1.35, .7), (.75, -1.15), (-.75, -1.15), (0, 1.35)]  # where things land, round the animal


def scale(kind):
    h, half, _ = ANIMALS[kind]
    return max(.62, half * .62, h * .42) if kind != "giraffe" else 1.35


def camera(*args):
    return [inside(c, args[1]) for c in _camera(*args)]


def inside(c, kind):
    """Keeps the camera between the side walls, at the same distance from what it looks at."""
    h, half, _ = ANIMALS[kind]
    wall = 2.3 * max(1., h / 1.35, half / 1.25) - .35
    x, y, z, tx, ty, *rest = c
    if abs(x) > wall:
        nx = wall if x > 0 else -wall
        y = ty - max(0, (x - tx) ** 2 + (y - ty) ** 2 - (nx - tx) ** 2) ** .5
        x = nx
    return [x, y, z, tx, ty, *rest]


def _camera(shot, kind, place, side, slot=None):
    """[from], [to]: eye (x, y, z), target (x, y, z) and lens, all in metres."""
    h, half, (hy, hz) = ANIMALS[kind]
    lift = .55 if kind in SWIMMERS else 0
    s, r = side, max(h * 1.15, half * 1.35)
    if shot == "thing" and slot is not None:
        k = scale(kind)
        x, y = (c * k for c in slot)
        tx, ty, tz = x * .5, y * .6, .12 * k + .12 * h + lift * .6  # the thing in front, the animal beside it, the title words below
        return [tx + 1.4 * s * k, y - 4.1 * k, 1.45 * k + lift, tx, ty, tz, 25], [tx + .8 * s * k, y - 3.5 * k, 1.2 * k + lift, tx, ty, tz, 26]
    if shot == "close":
        q = max(.5, .9 * half, .36 * h)
        return [1.5 * s * q, hy - 1.75 * q, hz + .25 * q + lift, 0, hy, hz + lift, 32], [1.1 * s * q, hy - 1.35 * q, hz + .12 * q + lift, 0, hy, hz + lift, 36]
    if shot == "low":
        return [.9 * s * r, -half * .6 - 1.5 * r, .25 + lift, 0, 0, h * .55 + lift, 25], [.55 * s * r, -half * .6 - 1.35 * r, .22 + lift, 0, 0, h * .6 + lift, 25]
    if shot == "top":
        return [.2 * s * r, -1.9 * r, h + 1.5 * r, 0, .1, h * .3, 24], [-.15 * s * r, -2.2 * r, h + 1.2 * r, 0, .1, h * .35, 24]
    if shot == "side":
        return [2.0 * s * r, -1.25 * r, h * .8 + lift, 0, -.1, h * .5 + lift, 27], [1.75 * s * r, -1.5 * r, h * .7 + lift, 0, -.1, h * .5 + lift, 28]
    return [1.0 * s * r, -2.9 * r, h * .95 + .3 * r + lift, 0, 0, h * .38 + lift, 25], [.6 * s * r, -2.5 * r, h * .8 + .25 * r + lift, 0, 0, h * .38 + lift, 26]


def problems(story):
    """Everything that would stop a written story from becoming a video, in words the writer understands."""
    bad = []
    for k, allowed in (("animal", ANIMALS), ("place", PLACES)):
        if story.get(k) not in allowed:
            bad.append(f"{k} must be one of: {', '.join(sorted(allowed))}")
    if bad:
        return bad
    if (story["animal"] in SWIMMERS) != (story["place"] == "swimming pool"):
        bad.append("a shark must be in the swimming pool, and every other animal somewhere else")
    lines = story.get("lines") or []
    words = sum(len(str(x.get("say", "")).split()) for x in lines)
    if not 12 <= len(lines) <= 30:
        bad.append(f"there are {len(lines)} lines; write 14 to 24")
    if not 170 <= words <= 300:
        bad.append(f"the lines have {words} words together; write 190 to 270")
    fixes = [x["fix"] for x in lines if x.get("fix")]
    if not 5 <= len(fixes) <= 7:
        bad.append(f"there are {len(fixes)} fixes; write 5 to 7")
    for f in fixes:
        if f.get("use") not in EFFECTS and f.get("use") not in THINGS:
            bad.append(f"fix {f.get('name')!r}: use must be one of: {', '.join([*EFFECTS, *THINGS])}")
        if not f.get("name") or len(str(f["name"]).split()) > 2 or max(len(w) for w in str(f["name"]).split()) > 9:
            bad.append(f"fix name {f.get('name')!r} must be 1 or 2 short words, without THE")
    if len({f.get("use") for f in fixes}) != len(fixes):
        bad.append("every fix must use something else")
    for x in lines:
        if not str(x.get("say", "")).strip() or len(str(x["say"]).split()) > 26:
            bad.append(f"line {str(x.get('say'))[:50]!r} must have 1 to 26 words")
        if x.get("mood") not in MOODS:
            bad.append(f"mood {x.get('mood')!r} must be one of: {', '.join(sorted(MOODS))}")
        if x.get("shot") not in SHOTS:
            bad.append(f"shot {x.get('shot')!r} must be one of: {', '.join(sorted(SHOTS))}")
    for k, n in (("title", 80), ("description", 1500)):
        if not 10 <= len(str(story.get(k, ""))) <= n:
            bad.append(f"{k} must have 10 to {n} letters")
    if len([s for s in story.get("sources", []) if str(s).startswith("https://")]) < 1:
        bad.append("give at least 1 source that starts with https://")
    return bad


def compile_story(story):
    """A written story becomes an episode: the same kind of file as episodes/*.json."""
    kind, lines, icons, n, side = story["animal"], [], [], 0, 1
    last = None
    for i, x in enumerate(story["lines"]):
        fix, do = x.get("fix"), []
        slot = None
        if fix and fix["use"] in THINGS:
            slot = SLOTS[n % len(SLOTS)]
        shot = x["shot"] if not fix else "thing" if slot else "wide"
        if shot == "thing" and not slot:
            shot = "close"
        if shot == last and shot != "thing":  # never the same view twice in a row
            shot = {"wide": "side", "side": "close", "close": "low", "low": "wide", "top": "close"}[shot]
        last, side = shot, -side
        a, b = camera(shot, kind, story["place"], side if not slot else (-1 if slot[0] > 0 else 1), slot)
        words = x["say"].split()
        long = len(words) > 13 and not fix
        do.append({"do": "cam", "set": "home", "a": a, "b": b, "dur": 2.6 if long else 4.2, **({"whip": True} if fix or i == 0 else {})})
        if long:  # a second view in the middle of a long line
            other = "close" if shot != "close" else "side"
            a, b = camera(other, kind, story["place"], -side)
            w = words[len(words) // 2]
            nth = sum(norm(q) == norm(w) for q in words[:len(words) // 2 + 1])
            do.append({"do": "cam", "set": "home", "w": f"{norm(w)}#{nth}" if norm(w) else "", "a": a, "b": b, "dur": 3.4})
            last = other
        do.append({"do": "cue", "name": f"mood{i}", "mood": x["mood"], **({"sfx": MOOD_SOUNDS[x["mood"]]} if x["mood"] in MOOD_SOUNDS and not fix else {})})
        if fix:
            do.append({"do": "cue", "name": f"fix{n}", "use": fix["use"], "slot": slot, "d": .25, "sfx": SOUNDS.get(fix["use"], "thud")})
            w = norm(words[-1])
            do.append({"do": "title", "w": f"{w}#{sum(norm(q) == w for q in words)}", "d": .15, "text": ["THE", *str(fix["name"]).upper().split()]})
            icons.append((EFFECTS | THINGS)[fix["use"]])
            n += 1
        lines.append({"say": x["say"], "pause": .75 if fix else .12, "do": do})
    lines[0]["do"][0].pop("whip", None)
    return {"title": story["title"], "description": story["description"].replace("{", "(").replace("}", ")") + "\n\nSources:\n{sources}\n\n#animals #3danimation", "tags": [str(t)[:40] for t in story.get("tags", [])][:12] or [kind, "animals"],
            "sources": [s for s in story["sources"] if str(s).startswith("https://")][:8], "set": "home", "animal": kind, "place": story["place"], "voice": story.get("voice", 16), "speed": 1.08,
            "look": {**story.get("look", LOOKS[sum(map(ord, story["title"])) % len(LOOKS)])}, "icons": icons, "lines": lines}


def norm(w):
    return "".join(c for c in w.lower() if c.isascii() and c.isalnum())


LOOKS = [{"accent": "#35c8ff", "deep": "#0a6fae"}, {"accent": "#ffb52e", "deep": "#b0560c"}, {"accent": "#4fe08a", "deep": "#127a45"}, {"accent": "#ff7a6b", "deep": "#a52a2f"}, {"accent": "#c79bff", "deep": "#5f35a8"}]
