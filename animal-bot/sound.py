"""Music and sound effects, made from scratch, mixed under the voice. Every fix in the story gets its own key and tune."""
import random

import numpy as np
import soundfile as sf

SR, PI = 48000, np.pi
# chords as steps from the key, and the third that fits each (3 minor, 4 major)
TUNES = [[(0, 3), (-4, 4), (3, 4), (-2, 4)], [(0, 3), (5, 3), (-4, 4), (-5, 4)], [(0, 4), (-3, 3), (5, 4), (7, 4)], [(0, 3), (-2, 4), (-4, 4), (-2, 4)],
         [(0, 4), (5, 4), (-3, 3), (7, 4)], [(0, 3), (3, 4), (5, 3), (-4, 4)], [(0, 4), (4, 3), (5, 4), (7, 4)]]


def clock(d):
    return np.arange(int(d * SR)) / SR


def low(x, k):
    X = np.fft.rfft(x)
    return np.fft.irfft(X / (1 + (np.fft.rfftfreq(len(x), 1 / SR) / k) ** 4) ** .5, len(x))


def high(x, k):
    return x - low(x, k)


def smooth(points, n, width=.35):
    """A level that follows (time, value) steps without clicks."""
    v = np.zeros(n)
    for (t, a), end in zip(points, [p[0] for p in points[1:]] + [n / SR + 1]):
        v[int(t * SR):int(end * SR)] = a
    k = int(width * SR)
    c = np.cumsum(np.concatenate([np.full(k, v[0]), v]))
    return (c[k:] - c[:-k]) / k


def make(vo_path, plan, seed, target):
    r, rng = random.Random(seed), np.random.default_rng(random.Random(seed).randrange(2 ** 32))
    v, rate = sf.read(vo_path)
    duration = len(v) / rate
    n = int(duration * SR)
    vo = np.interp(np.arange(n) * rate / SR, np.arange(len(v)), v)
    fx, music = np.zeros((n, 2)), np.zeros((n, 2))

    def put(track, t, x, gain=1., pan=0.):
        i = int(t * SR)
        if 0 <= i < n:
            x = x[:n - i]
            track[i:i + len(x), 0] += x * gain * np.sqrt((1 - pan) / 2) * 1.41
            track[i:i + len(x), 1] += x * gain * np.sqrt((1 + pan) / 2) * 1.41

    def noise(t):
        return rng.standard_normal(len(t))

    def sweep(f):  # a tone whose pitch follows f
        return np.cumsum(f) / SR

    def saw(f, top=14):
        p = sweep(f)
        return sum(np.sin(2 * PI * p * k) / k for k in range(1, top))

    def pop(f=420):
        t = clock(.09)
        return np.sin(2 * PI * (f * t + f * .5 * (1 - np.exp(-t * 60)) / 60)) * np.exp(-t * 60)

    def thud():
        t = clock(.4)
        return np.sin(2 * PI * (52 * t + 90 * (1 - np.exp(-t * 28)) / 28)) * np.exp(-t * 11) + .35 * low(noise(t), 900) * np.exp(-t * 45)

    def whoosh(d=.5, k=2400):
        t = clock(d)
        return high(low(noise(t), k), 350) * np.sin(PI * t / d) ** 2 * 1.5

    def ding(f, d=1.):
        t = clock(d)
        return sum(np.sin(2 * PI * f * m * t) * np.exp(-t * (5 + m * 2)) / m for m in (1, 2.76, 5.4)) * .6

    def chime():
        t = clock(1.6)
        out = np.zeros(len(t))
        for i, f in enumerate((1047, 1319, 1568, 2093)):
            k = int(i * .07 * SR)
            out[k:] += (np.sin(2 * PI * f * t) * np.exp(-t * 4))[:len(t) - k] * .4
        return out

    def many(f, n, gap, spread=.3):
        out = np.zeros(int((n * gap + 1.5) * SR))
        for k in range(n):
            x, i = f(), int((k * gap + spread * gap * r.random()) * SR)
            out[i:i + len(x)] += x[:len(out) - i] * (.6 + .4 * r.random())
        return out

    def clank():
        t = clock(.7)
        return sum(np.sin(2 * PI * f * t) * np.exp(-t * (7 + k * 3)) for k, f in enumerate((412, 873, 1490, 2310))) * .3 + .4 * low(noise(t), 1800) * np.exp(-t * 40)

    def flap():
        t = clock(.13)
        return low(noise(t), 900) * np.sin(PI * t / .13)

    def breath():
        t = clock(.2)
        return high(low(noise(t), 2600), 700) * np.sin(PI * t / .2) ** 2

    def cough():
        t = clock(.22)
        return (high(low(noise(t), 1900), 300) + .6 * low(saw(240 - 400 * t, 12), 1500)) * np.exp(-t * 15)

    def honk():
        t = clock(.5)
        return low(saw(330 + 60 * np.sin(PI * t / .5), 12) * (1 + .7 * np.sign(np.sin(2 * PI * 38 * t))), 1700) * np.sin(PI * t / .5) * .5

    def hum(d=3.):
        t = clock(d)
        return (low(saw(96 + 20 * np.minimum(1, t), 10), 500) * .4 + .25 * low(noise(t), 900)) * np.minimum(1, t * 3) * np.minimum(1, (d - t) * 2)

    def snow():
        t = clock(3.2)
        return high(low(noise(t), 1500), 200) * np.minimum(1, t * 1.5) * np.minimum(1, (3.2 - t) * 1.5)

    def splash():
        t = clock(1.3)
        return low(noise(t), 2600) * np.exp(-t * 4) + .6 * low(noise(t), 300) * np.exp(-t * 7)

    def chainsaw():
        t = clock(1.)
        return low(saw(70 + 45 * np.minimum(1, t * 3), 24), 2600) * (.6 + .4 * np.sin(2 * PI * 26 * t)) * np.minimum(1, t * 15) * np.minimum(1, (1 - t) * 8)

    def womp():
        t = clock(.9)
        return low(saw(190 - 90 * t, 12), 900) * np.minimum(1, t * 20) * np.minimum(1, (.9 - t) * 5) * (1 + .3 * np.sin(2 * PI * 6 * t))

    def gulp():
        t = clock(.2)
        return np.sin(2 * PI * np.cumsum(520 - 1900 * t) / SR) * np.exp(-t * 12)

    def click():
        t = clock(.03)
        return high(noise(t), 1200) * np.exp(-t * 200)

    def hiss():
        t = clock(1.3)
        return high(noise(t), 3000) * np.exp(-t * 3.2) * np.minimum(1, t * 40) * .5

    single = {"clank": (clank, .5), "flap": (lambda: many(flap, 5, .16), .5), "pant": (lambda: many(breath, 7, .3, .05), .3), "whoosh": (whoosh, .5), "panels": (lambda: many(thud, 12, .06), .4),
              "ouch": (honk, .25), "snow": (snow, .35), "cough": (lambda: many(cough, 3, .42), .4), "fan": (hum, .28), "drop": (lambda: whoosh(.35, 1800), .5), "pop": (pop, .5), "gulp": (gulp, .45),
              "splash": (splash, .45), "womp": (womp, .22), "saw": (chainsaw, .2), "click": (click, .6), "wind": (lambda: whoosh(3., 700), .6), "hum": (hum, .2), "pops": (lambda: many(thud, 18, .07), .35),
              "chime": (chime, .15), "thud": (thud, .7), "hiss": (hiss, .3), "honk": (honk, .25)}
    for a in plan["actions"]:
        t, kind = a["t"], a["do"]
        if kind == "title":
            put(fx, t - .1, whoosh(.3), .3)
            put(fx, t + .05, thud(), .8)
            for i, f in enumerate((784, 988, 1175, 1568)):
                put(fx, t + .05 + i * .07, ding(f, 1.2), .12)
        elif kind == "count":
            for i in range(int(a["dur"] / .07)):
                put(fx, t + i * .07, pop(500 + i * 14), .1)
        elif a.get("sfx"):
            f, g = single[a["sfx"]]
            put(fx, t, f(), g)
    for s in plan["shots"][1:]:
        if s.get("whip"):
            put(fx, s["t"] - .22, whoosh(.42), .38)

    # music: a plucked tune over a bass and a soft pad. The instruments change at every chapter.
    def string(f, d, bright):  # plucked string (Karplus-Strong, done in the frequency domain of its harmonics)
        t = clock(d)
        return sum(np.sin(2 * PI * f * k * (1 + .0002 * k * k) * t) * np.exp(-t * (1.6 + k * bright)) / k ** .9 for k in range(1, 9) if f * k < 9000) * np.minimum(1, t * 400)

    def pad(notes, d):
        t = clock(d)
        x = sum(np.sin(2 * PI * f * (1 + e) * t) + .3 * np.sin(4 * PI * f * (1 + e) * t) for f in notes for e in (-.0025, .0025))
        return x * np.minimum(1, t / .7) * np.minimum(1, (d - t) / .7) / len(notes)

    hz = lambda m: 440 * 2 ** ((m - 69) / 12)  # noqa: E731
    starts = [0] + [a["t"] + .2 for a in plan["actions"] if a["do"] == "title"] + [duration]
    for c, (begin, end) in enumerate(zip(starts, starts[1:])):
        last = c == len(starts) - 2
        tune, root = TUNES[0 if last else c % len(TUNES)], [45, 43, 48, 41, 46, 45, 40, 43][c % 8] + (5 if last else 0)
        beat = 60 / [88, 96, 84, 104, 92, 80, 98, 90][c % 8]
        bars = max(1, round((end - begin) / (4 * beat)))
        beat = (end - begin) / (bars * 4)
        arp = [r.sample(range(4), 4) + r.sample(range(4), 4) for _ in range(2)]
        rest = {(b, e) for b in range(2) for e in range(1, 8) if r.random() < .3}
        melody = [(r.choice([0, 0, 2, 3]), r.choice([1, 1, 2])) for _ in range(8)]
        bright = r.uniform(.7, 1.6)
        for b in range(bars):
            step, third = tune[b % 4]
            chord = [0, third, 7, 12]
            t0 = begin + b * 4 * beat
            build = min(1, .55 + b * .12)
            put(music, t0, pad([hz(root + 12 + step + k) for k in chord[:3]], 4 * beat + .5), .11)
            put(music, t0, string(hz(root - 12 + step + (12 if root < 43 else 0)), 1.2, 2.5), .5)
            put(music, t0 + 2.5 * beat, string(hz(root - 12 + step + 7), .8, 2.5), .28)
            for e in range(8):
                if (b % 2, e) not in rest:
                    put(music, t0 + e * beat / 2, string(hz(root + 24 + step + chord[arp[b % 2][e]]), .9, bright), .17 * build, -.35)
            if b % 4 >= 2 or last:  # an answer on top, every other phrase
                t = t0
                for k, long in melody[(b % 2) * 4:(b % 2) * 4 + 4]:
                    if t < t0 + 3.9 * beat:
                        put(music, t, string(hz(root + 36 + step + chord[k % 4]), 1.3, bright * .7), .12, .4)
                    t += long * beat
            if c and b % 8 >= 2:
                for q in range(4):
                    x = clock(.05)
                    put(music, t0 + (q + .5) * beat, high(noise(x), 6000) * np.exp(-x * 90), .05, .25)
                    if q in (1, 3):
                        put(music, t0 + q * beat, low(noise(clock(.1)), 1400) * np.exp(-clock(.1) * 45), .2)
    level = low(np.abs(vo), 4)
    duck = 1 - .5 * np.clip(level / (level.max() * .3), 0, 1)
    mixed = vo[:, None] + fx * .6 + music * .26 * duck[:, None]
    f = int(.25 * SR)
    mixed[-f:] *= np.linspace(1, 0, f)[:, None]
    mixed = np.tanh(mixed * 1.05)
    sf.write(target, mixed * .92 / np.abs(mixed).max(), SR)
