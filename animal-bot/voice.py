"""Speaks an explainer with the free Kokoro voice, one line at a time, and checks that no word was dropped.

Usage: python voice.py <episode.json> <work folder>   (writes vo.wav and seg.json there)
Lines are kept in <work folder>/lines, so changing one line only records that line again. Kokoro silently skips words
it doesn't know, so sounds.py works those out. If one sounds wrong, add it to words.txt, spelled in sounds like lexicon-us-en.txt.
"""
import difflib
import glob
import hashlib
import json
import os
import pathlib
import re
import sys

import numpy as np
import sherpa_onnx
import soundfile as sf

import sounds

episode, folder = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
WORDS = pathlib.Path(__file__).resolve().parent / "words.txt"
models = os.environ.get("SHORTS_MODELS", os.path.expanduser("~/.cache/shorts-models"))
kokoro, rate = f"{models}/kokoro-multi-lang-v1_0/", 24000
asr = glob.glob(f"{models}/sherpa-onnx-nemo-parakeet*/")[0]
script = json.loads(episode.read_text())
NUMBERS = set("one two three four five six seven eight nine ten eleven twelve sixteen twenty thirty forty fifty sixty seventy eighty ninety hundred hundreds thousand "
              "million fifteen degrees celsius minus plus".split())  # written as digits and signs in the transcript
known = {x.split(" ", 1)[0]: x for x in WORDS.read_text().splitlines() if x}


def words(text):
    return re.findall(r"[a-z]+(?:'[a-z]+)*", text.lower())


folder.mkdir(parents=True, exist_ok=True)
new = sounds.missing([w for x in script["lines"] for w in words(x["say"])], kokoro + "lexicon-us-en.txt", WORDS)
known |= {w: f"{w} {' '.join(s)}" for w, s in new.items()}
(folder / "words-new.txt").write_text("".join(known[w] + "\n" for w in new) or "zzqx z\n")
print("new words:", ", ".join(known[w] for w in new))


def key(line):
    """Changes when the line, the voice or the sounds of one of its words change."""
    own = [known[w] for w in words(line["say"]) if w in known]
    return hashlib.sha1(json.dumps([line["say"], script.get("voice", 16), script.get("speed", 1.1), own]).encode()).hexdigest()[:16]


tts = recognizer = None


def record(line, wav):
    global tts, recognizer
    if tts is None:
        tts = sherpa_onnx.OfflineTts(sherpa_onnx.OfflineTtsConfig(model=sherpa_onnx.OfflineTtsModelConfig(
            kokoro=sherpa_onnx.OfflineTtsKokoroModelConfig(
                model=kokoro + "model.onnx", voices=kokoro + "voices.bin", tokens=kokoro + "tokens.txt",
                data_dir=kokoro + "espeak-ng-data", dict_dir=kokoro + "dict", lexicon=f"{kokoro}lexicon-us-en.txt,{WORDS},{folder}/words-new.txt"),
            num_threads=os.cpu_count())))
        recognizer = sherpa_onnx.OfflineRecognizer.from_transducer(
            *[glob.glob(f"{asr}{part}*.onnx")[0] for part in ("encoder", "decoder", "joiner")],
            tokens=asr + "tokens.txt", model_type="nemo_transducer", num_threads=os.cpu_count())
    a = np.array(tts.generate(line["say"], sid=script.get("voice", 16), speed=script.get("speed", 1.1)).samples, dtype=np.float32)
    loud = np.where(np.abs(a) > 0.01)[0]
    a = a[max(0, loud[0] - 600):loud[-1] + 1500]
    stream = recognizer.create_stream()
    stream.accept_waveform(rate, a)
    recognizer.decode_stream(stream)
    heard = stream.result
    sf.write(wav, a, rate, subtype="FLOAT")
    wav.with_suffix(".json").write_text(json.dumps({"heard": heard.text, "tok": heard.tokens, "ts": [float(x) for x in heard.timestamps]}))


(folder / "lines").mkdir(parents=True, exist_ok=True)
pos, audio, segments, problems = 0, [], [], []
for line in script["lines"]:
    wav = folder / "lines" / f"{key(line)}.wav"
    if not wav.with_suffix(".json").exists():
        record(line, wav)
    a, heard = sf.read(wav, dtype="float32")[0], json.loads(wav.with_suffix(".json").read_text())
    missing = [w for w in words(line["say"]) if w not in NUMBERS and len(w) > 3 and w not in line.get("sure", [])
               and not difflib.get_close_matches(w, words(heard["heard"]), 1, 0.7)]
    if missing:
        problems.append(f"{line['say']!r} was heard as {heard['heard']!r}; check: {', '.join(missing)}")
    segments.append({"text": line["say"], "start": pos / rate, "end": (pos + len(a)) / rate, "tok": heard["tok"],
                     "ts": [round(x + pos / rate, 3) for x in heard["ts"]]})
    a = np.concatenate([a, np.zeros(int(line.get("pause", 0.25) * rate), np.float32)])
    audio.append(a)
    pos += len(a)
audio = np.concatenate(audio)
sf.write(folder / "vo.wav", audio * 0.9 / np.abs(audio).max(), rate)
(folder / "seg.json").write_text(json.dumps(segments))
print(f"voice: {pos / rate:.2f} s")
if problems:
    sys.exit("\n".join(problems))
