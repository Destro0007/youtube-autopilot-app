"""Works out when every word is spoken, when every action happens, and which camera shot is showing.

Actions in an episode wait for a spoken word ("w": "freezer", or "freezer#2" for the second time in that line), so nobody times anything by hand.
"""
import difflib
import re

ACTIONS = {"cam", "cue", "title", "count"}


def norm(w):
    return re.sub(r"[^a-z0-9]", "", w.lower())


def word_times(segment):
    """The start time of every written word, matched to what the speech checker heard; gaps are filled in evenly."""
    heard = []
    for token, t in zip(segment["tok"], segment["ts"]):
        if token.startswith(" ") or not heard:
            heard.append([token.strip(), t])
        else:
            heard[-1][0] += token
    heard = [h for h in heard if norm(h[0])]
    words = segment["text"].split()
    times = [None] * len(words) + [segment["end"]]
    match = difflib.SequenceMatcher(None, [norm(w) for w in words], [norm(h[0]) for h in heard])
    for b in match.get_matching_blocks():
        for k in range(b.size):
            times[b.a + k] = heard[b.b + k][1]
    if times[0] is None:
        times[0] = segment["start"]
    i = 0
    while i < len(words):
        if times[i] is not None:
            i += 1
            continue
        j = next(k for k in range(i, len(times)) if times[k] is not None)
        total, done = sum(len(w) + 1 for w in words[i - 1:j]), len(words[i - 1]) + 1
        start, end = times[i - 1], times[j]
        for k in range(i, j):
            times[k] = start + (end - start) * done / total
            done += len(words[k]) + 1
        i = j
    return [[w, round(t, 2)] for w, t in zip(words, times)]


def find_word(action, line):
    """Position of the word an action waits for. "w#2" means the second time that word comes up in the line."""
    want, _, nth = str(action.get("w", "")).partition("#")
    if not want:
        return 0
    hits = [i for i, w in enumerate(line["say"].split()) if norm(w) == norm(want)]
    if len(hits) < int(nth or 1):
        raise ValueError(f"the line {line['say']!r} has no word {action['w']!r}")
    return hits[int(nth or 1) - 1]


def build(episode, segments, duration):
    words, actions = [word_times(s) for s in segments], []
    for line, spoken in zip(episode["lines"], words):
        for a in line.get("do", []):
            actions.append({**a, "t": round(max(0, spoken[find_word(a, line)][1] + a.get("d", 0)), 3)})
    actions.sort(key=lambda a: a["t"])
    actions[0]["t"] = 0
    shots = [dict(a) for a in actions if a["do"] == "cam"]
    shots[0]["t"] = 0
    for s, end in zip(shots, [s["t"] for s in shots[1:]] + [duration]):
        s["end"] = round(end, 3)
    return {"duration": round(duration, 3), "words": words, "actions": [a for a in actions if a["do"] != "cam"], "shots": shots, "icons": episode["icons"],
            "look": episode.get("look", {}), "set": episode["set"],
            **{k: episode[k] for k in ("animal", "place") if k in episode}}


def problems(episode):
    """Mistakes in an episode file that can be found without making the video."""
    bad = [f"no {k}" for k in ("title", "description", "tags", "sources", "lines", "icons", "set") if not episode.get(k)]
    if bad:
        return bad
    if len(episode["title"]) > 90:
        bad.append("the title is too long")
    if not all(s.startswith("https://") for s in episode["sources"]):
        bad.append("sources must be links")
    titles = 0
    for line in episode["lines"]:
        for a in line.get("do", []):
            if a["do"] not in ACTIONS:
                bad.append(f"unknown action {a['do']}")
            titles += a["do"] == "title"
            try:
                find_word(a, line)
            except ValueError as e:
                bad.append(str(e))
    if titles != len(episode["icons"]):
        bad.append(f"{titles} fixes have a title but there are {len(episode['icons'])} icons")
    if episode["lines"][0].get("do", [{}])[0].get("do") != "cam":
        bad.append("the video must start with a camera")
    return bad
