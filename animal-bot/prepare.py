"""Voice and timings of one story: python prepare.py <episode.json> <work folder>"""
import json
import pathlib
import subprocess
import sys

import soundfile as sf

import timeline

HERE = pathlib.Path(__file__).resolve().parent


def prepare(file, out):
    episode = json.loads(pathlib.Path(file).read_text())
    bad = timeline.problems(episode)
    if bad:
        raise ValueError("; ".join(bad))
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    r = subprocess.run([sys.executable, str(HERE / "voice.py"), str(file), str(out)], capture_output=True, text=True)
    if not (out / "seg.json").exists():
        raise RuntimeError(r.stderr[-1500:])
    print(r.stdout, "\n".join(x for x in r.stderr.splitlines() if "was heard as" in x))  # worth a look, but the speech checker is sometimes wrong
    plan = timeline.build(episode, json.loads((out / "seg.json").read_text()), sf.info(str(out / "vo.wav")).duration)
    (out / "video.json").write_text(json.dumps(plan))
    return plan


if __name__ == "__main__":
    print(prepare(sys.argv[1], sys.argv[2])["duration"], "seconds")
