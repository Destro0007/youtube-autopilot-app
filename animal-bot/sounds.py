"""How to say words that the voice's own word list doesn't have. Without this, the voice silently skips them: "animals" and "families" are missing there, for example."""
import re

ESPEAK = [("aɪ", "I"), ("eɪ", "A"), ("oʊ", "O"), ("əʊ", "O"), ("aʊ", "W"), ("ɔɪ", "Y"), ("dʒ", "ʤ"), ("tʃ", "ʧ"), ("ɜːɹ", "ɜɹ"), ("ɝ", "ɜɹ"), ("ɜː", "ɜɹ"), ("ɚ", "əɹ"), ("r", "ɹ"), ("ɐ", "ə"), ("ᵻ", "ɪ"), ("g", "ɡ"), ("ː", "")]


def ending(stem, end):
    """The sounds of a stem plus s, 's, ed, ing, er, est or ly."""
    last = stem[-1]
    if end in ("s", "'s"):
        return stem + (["ɪ", "z"] if last in "szʃʒʧʤ" else ["s"] if last in "ptkfθ" else ["z"])
    if end == "ed":
        return stem + (["ɪ", "d"] if last in "td" else ["t"] if last in "pkfθsʃʧ" else ["d"])
    return stem + {"ing": ["ɪ", "ŋ"], "er": ["ə", "ɹ"], "est": ["ɪ", "s", "t"], "ly": ["l", "i"]}[end]


def derive(word, known):
    for end, forms in (("'s", ("",)), ("s", ("",)), ("es", ("",)), ("ies", ("y",)), ("ed", ("", "e")), ("ied", ("y",)), ("ing", ("", "e")), ("est", ("", "e")), ("iest", ("y",)), ("er", ("", "e")), ("ier", ("y",)), ("ly", ("",))):
        if not word.endswith(end) or len(word) < len(end) + 3:
            continue
        stem = word[:-len(end)]
        kind = {"es": "s", "ies": "s", "ied": "ed", "iest": "est", "ier": "er"}.get(end, end)
        for base in [stem + f for f in forms] + ([stem[:-1]] if stem[-1:] == stem[-2:-1] and end in ("ed", "ing", "er", "est") else []):
            if base in known:
                return ending(known[base], kind)
    return None


def spell_out(word, allowed):
    """Falls back to espeak-ng, a free program that can read any word."""
    import espeakng_loader
    from phonemizer.backend import EspeakBackend
    from phonemizer.backend.espeak.wrapper import EspeakWrapper
    EspeakWrapper.set_library(espeakng_loader.get_library_path())
    EspeakWrapper.set_data_path(espeakng_loader.get_data_path())
    ipa = EspeakBackend("en-us", with_stress=True, preserve_punctuation=False).phonemize([word], strip=True)[0]
    for a, b in ESPEAK:
        ipa = ipa.replace(a, b)
    return [c for c in ipa if c in allowed]


def missing(words, lexicon, own):
    """{word: sounds} for the words that neither word list has."""
    known = {}
    for file in (lexicon, own):
        for line in open(file, encoding="utf-8"):
            w, _, sounds = line.strip().partition(" ")
            if w:
                known.setdefault(w.lower(), sounds.split())
    allowed = {c for s in known.values() for c in s}
    return {w: derive(w, known) or spell_out(w, allowed) for w in sorted(set(words)) if w not in known and re.fullmatch(r"[a-z][a-z']*", w)}
