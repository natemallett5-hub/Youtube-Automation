"""Original score, plus effects from a licensed sound library named in cut.json.

python sound.py --out BUILD_FOLDER --sounds LIBRARY_FOLDER
"""
import argparse
import json
import subprocess
import wave
from pathlib import Path

import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt, sosfiltfilt

HERE = Path(__file__).resolve().parent
SR, FPS = 48000, 25
SPF = SR // FPS
BEAT = 15 * SPF          # 100 bpm, so a beat is exactly 15 frames
rng = np.random.default_rng(12)


def flt(x, kind, freq, order=2):
    return sosfilt(butter(order, freq, kind, fs=SR, output="sos"), x)


def tvec(seconds):
    return np.arange(int(seconds * SR)) / SR


def note(name):
    step = {"C": -9, "D": -7, "E": -5, "F": -4, "G": -2, "A": 0, "Bb": 1}[name[:-1]]
    return 440 * 2 ** ((step + 12 * (int(name[-1]) - 4)) / 12)


def saw(freq, t, detune=(0,)):
    return sum(2 * ((freq * 2 ** (c / 1200) * t + rng.random()) % 1) - 1 for c in detune) / len(detune)


def taiko(low=52, gain=1.0):
    t = tvec(1.1)
    body = np.sin(2 * np.pi * (low * t + 60 * (1 - np.exp(-t * 28)) / 28)) * np.exp(-t * 5)
    skin = flt(rng.normal(0, 1, len(t)), "lowpass", 1400) * np.exp(-t * 45) * 0.9
    return np.tanh((body + skin) * 1.6) * gain


def rim():
    t = tvec(0.12)
    return flt(rng.normal(0, 1, len(t)), "bandpass", (1800, 5200)) * np.exp(-t * 60)


def tick():
    t = tvec(0.05)
    return flt(rng.normal(0, 1, len(t)), "highpass", 7000) * np.exp(-t * 120)


def bass(freq, seconds):
    t = tvec(seconds)
    x = flt(saw(freq, t, (-6, 6)) + 0.6 * np.sin(2 * np.pi * freq * t), "lowpass", 420)
    return np.tanh(x * 1.5) * np.minimum(1, t / 0.006) * np.exp(-t * 2.2) * np.minimum(1, (seconds - t) / 0.02)


def pad(names, seconds, bright=900, attack=0.8):
    t = tvec(seconds)
    env = np.minimum(1, t / attack) * np.minimum(1, (seconds - t) / 0.6)
    left = sum(saw(note(n), t, (-11, -3, 6)) for n in names) / len(names)
    right = sum(saw(note(n), t, (-6, 3, 11)) for n in names) / len(names)
    return np.stack([flt(left, "lowpass", bright), flt(right, "lowpass", bright)]) * env


def brass(names, seconds):
    t = tvec(seconds)
    x = sum(saw(note(n), t, (-8, 0, 8)) for n in names) / len(names)
    dark, open_ = flt(x, "lowpass", 700), flt(x, "lowpass", 2600)
    swell = np.exp(-t * 3.5)
    return (dark * (1 - swell) + open_ * swell) * np.minimum(1, t / 0.012) * np.exp(-t * 1.6) * np.minimum(1, (seconds - t) / 0.03)


def bell(freq, seconds=3.0):
    t = tvec(seconds)
    return sum(a * np.sin(2 * np.pi * freq * m * t) * np.exp(-t * d) for m, a, d in ((1, 1, 1.6), (2, .4, 2.6), (3.01, .15, 4)))


def riser(seconds):
    t = tvec(seconds)
    u = t / seconds
    x = rng.normal(0, 1, len(t))
    tone = saw(110, t * (1 + 0.5 * u), (-9, 9))
    return (flt(x, "bandpass", (900, 6000)) * 0.7 + flt(tone, "lowpass", 1500) * 0.6) * u ** 2.2


class Track:
    def __init__(self, frames):
        self.x = np.zeros((2, frames * SPF + 5 * SR))
        self.end = frames * SPF

    def add(self, sound, at, gain=1.0, pan=0.0):
        sound = np.atleast_2d(sound)
        if len(sound) == 1:
            sound = np.stack([sound[0] * min(1, 1 - pan), sound[0] * min(1, 1 + pan)])
        at = int(at)
        n = min(sound.shape[1], self.x.shape[1] - at)
        self.x[:, at:at + n] += sound[:, :n] * gain

    def room(self, wet, seconds=1.4):
        t = tvec(seconds)
        out = np.stack([fftconvolve(c, flt(rng.normal(0, 1, len(t)), "lowpass", 4200) * np.exp(-t * 4.5))[:len(c)] for c in self.x])
        out *= np.sqrt((self.x ** 2).mean() / max((out ** 2).mean(), 1e-12))
        self.x = self.x + out * wet


def score(frames, at):
    """Sections follow the script, so a new narration moves the music with it."""
    tonal, drums = Track(frames), Track(frames)
    f = lambda n: n * SPF

    def steps(a, b, division=1):
        k = 0
        while a * SPF + k * BEAT / division < b * SPF:
            yield k, a * SPF + k * BEAT / division
            k += 1

    # Cold open. Heartbeat, low drone and an unresolved second.
    stop = at["after"] - 4
    tonal.add(pad(["D2", "A2"], stop / FPS, 420, 0.2), 0, 0.55)
    tonal.add(pad(["D4", "E4"], (stop - at["guard"]) / FPS, 1100, 2.5), f(at["guard"]), 0.10)
    for k, p in steps(8, stop, 1):
        if k % 2 == 0:
            drums.add(taiko(44), p, 0.50)
            drums.add(taiko(44), p + BEAT * 0.45, 0.28)

    # The technique, explained. A steady groove with somewhere to go.
    a, b = at["after"], at["catch"]
    riff = ["D2", "D2", "F2", "D2", "Bb1", "Bb1", "C2", "C2"]
    for k, p in steps(a, b, 2):
        tonal.add(bass(note(riff[k // 2 % 8]), 0.29), p, 0.34 if k % 2 else 0.46)
        drums.add(tick(), p, 0.10, 0.3 if k % 2 else -0.3)
    for k, p in steps(a, b):
        drums.add(taiko(56), p, 0.60 if k % 4 in (0, 3) else 0.26)
        if k % 2:
            drums.add(rim(), p, 0.26, 0.2)
    bar = 4 * BEAT / SR
    for k, p in enumerate(np.arange(f(a), f(b), 4 * BEAT)):
        chord = [["D3", "F3", "A3"], ["Bb2", "D3", "F3"]][k % 2]
        tonal.add(pad(chord, min(bar + .3, (f(b) - p) / SR + .3), 1200, 0.15), p, 0.24)

    # The problem. The groove falls away.
    a, b = at["catch"], at["liver"]
    tonal.add(pad(["D2", "A2", "C3"], (b - a) / FPS + .4, 600, 0.3), f(a), 0.42)
    for k, p in steps(a, b):
        if k % 4 == 0:
            drums.add(taiko(46), p, 0.62)
        drums.add(tick(), p + BEAT / 2, 0.10)

    # One, two. A clock that keeps tightening until the glove comes up.
    a, b = at["liver"], at["gazelle"] + 14
    for k, p in steps(a, b, 2):
        grow = k / ((b - a) * SPF / BEAT * 2)
        drums.add(tick(), p, 0.12 + 0.16 * grow, -0.35 if k % 2 else 0.35)
        if grow > 0.45:
            drums.add(tick(), p + BEAT / 4, 0.06 + 0.12 * grow)
        tonal.add(bass(note("D2" if k % 16 < 12 else "E2"), 0.27), p, 0.16 + 0.30 * grow)
        if k % 8 == 0 or (grow > 0.6 and k % 4 == 0):
            drums.add(taiko(50), p, 0.45 + 0.2 * grow)
    tonal.add(pad(["D3", "A3"], (b - a) / FPS, 800, 5), f(a), 0.26)
    tonal.add(pad(["E4", "Bb4"], (b - at["twitch"]) / FPS, 1700, 6), f(at["twitch"]), 0.13)

    # He is standing still, so the music is too.
    a, b = at["still"], at["needed"]
    tonal.add(pad(["D2"], (b - a) / FPS + 1.5, 300, 0.5), f(a), 0.5)
    for k, p in steps(a, b):
        if k % 2 == 0:
            drums.add(taiko(42), p, 0.42)
            drums.add(taiko(42), p + BEAT * 0.45, 0.24)

    # Four. Build under the line, then everything at once.
    a, b = at["needed"], at["turned"]
    drop = at["needed_end"] - 3
    for k, p in steps(a, drop, 4):
        drums.add(taiko(60), p, 0.10 + 0.45 * k / max(1, (drop - a) * SPF / BEAT * 4))
    tonal.add(riser((drop - a) / FPS), f(a), 0.20)
    chords = [("D2", ["D3", "F3", "A3", "D4"]), ("Bb1", ["Bb2", "F3", "Bb3", "D4"]),
              ("F2", ["F3", "A3", "C4", "F4"]), ("C2", ["C3", "G3", "C4", "E4"])]
    lead = ["D5", "F5", "E5", "D5", "D5", "F5", "G5", "F5", "A5", "G5", "F5", "C5", "E5", "D5", "C5", "E5"]
    for k, p in steps(drop, b, 4):
        root, _ = chords[k // 8 % 4]
        tonal.add(bass(note(root) * (2 if k % 4 == 2 else 1), 0.15), p, 0.50)
        drums.add(tick(), p, 0.20 if k % 2 else 0.12, 0.4 if k % 2 else -0.4)
        if k % 8 in (0, 3, 6):
            drums.add(taiko(54), p, 0.95)
        elif k % 2:
            drums.add(taiko(82), p, 0.22, 0.4 if k % 4 == 1 else -0.4)
        if k % 8 == 4:
            drums.add(rim(), p, 0.75)
    for k, p in steps(drop, b):
        chord = chords[k // 2 % 4][1]
        if k % 2 == 0:
            left = min(1.2, (f(b) - p) / SR + 0.05)
            tonal.add(brass(chord, left), p, 0.75)
            tonal.add(pad(chord, left + .2, 2600, 0.05), p, 0.42)
        tonal.add(brass([lead[k % 16]], 0.62), p, 0.26, 0.15)

    # The thought it leaves you with.
    a = at["turned"]
    tonal.add(pad(["D2", "A2", "F3"], (frames - a) / FPS + 1.5, 700, 0.6), f(a), 0.40)
    for k, n in enumerate(["A4", "F4", "D4", "E4", "F4", "D4"]):
        tonal.add(bell(note(n)), f(a) + k * 2 * BEAT, 0.11, 0.25 if k % 2 else -0.25)
    drums.add(taiko(40), f(at["close_end"]) + 4 * SPF, 0.95)

    tonal.room(0.35)
    drums.room(0.16, 0.9)
    # Keep the pulse but not the chest thump. Low drums and sub bass were too much in v2.
    low = butter(2, 85, "highpass", fs=SR, output="sos")
    return sosfilt(butter(2, 55, "highpass", fs=SR, output="sos"), tonal.x) * 0.62 + sosfilt(low, drums.x) * 0.50


def sample(folder, name, spec):
    """Load one library sound, take out the deep bass, even out its level and find its loudest moment."""
    path = (folder / spec["file"]).resolve()
    if not path.is_relative_to(folder.resolve()) or not path.is_file():
        raise ValueError(f"missing sound {name}: {spec['file']} is not in {folder}")
    raw = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", str(path), "-ac", "1", "-ar", str(SR),
                          "-f", "f32le", "pipe:1"], capture_output=True, check=True).stdout
    x = np.pad(np.frombuffer(raw, "<f4").astype(float), (0, SR // 20))
    x = sosfilt(butter(4, spec["low"], "highpass", fs=SR, output="sos"), x)
    if "reverse" in spec:
        x = x[:int(spec["reverse"] * SR)][::-1]
        x = x * np.linspace(0, 1, len(x)) ** 1.5
    x = x * np.minimum(1, (len(x) - np.arange(len(x))) / (SR * 0.015))
    power = np.convolve(x ** 2, np.ones(SR // 20) / (SR // 20), "same")
    x = np.tanh(x * 0.24 / np.sqrt(power.max()))
    return x, len(x) if "reverse" in spec else int(power.argmax())


def effects(frames, items, sounds, folder):
    """Each effect lands its loudest moment on the named frame. Reversed sounds end there."""
    track, cache = Track(frames), {}
    for frame, name, gain in items:
        if name not in sounds:
            raise ValueError(f"unknown sound {name}")
        if name not in cache:
            cache[name] = sample(folder, name, sounds[name])
        x, peak = cache[name]
        early = max(0, peak - (frame * SPF + (0 if "reverse" in sounds[name] else SPF // 2)))
        track.add(x[early:], frame * SPF + (0 if "reverse" in sounds[name] else SPF // 2) - peak + early, gain * 1.45, rng.uniform(-.2, .2))
    track.room(0.06, 0.5)
    return track.x


def duck(voice, depth, attack=0.05, release=0.35):
    level = np.sqrt(np.maximum(0, sosfiltfilt(butter(2, 12, fs=SR, output="sos"), voice ** 2)))
    block = SR // 200
    gate = (level[::block] > 0.012).astype(float)
    out, now = np.empty_like(gate), 0.0
    for i, g in enumerate(gate):
        now += (g - now) * (1 - np.exp(-1 / (200 * (attack if g > now else release))))
        out[i] = now
    curve = np.interp(np.arange(len(voice)), np.arange(len(out)) * block, out)
    return 10 ** (-depth * curve / 20)


def rms(x):
    return 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9)


def clear(voice, bed, lines, margin):
    """Lower a bed further under any line where the voice leads it by less than `margin` dB."""
    trim = np.zeros(len(voice))
    for line in lines:
        s = slice(line["start"] * SPF, line["speech_end"] * SPF)
        trim[s] = max(0, margin - (rms(voice[s]) - rms(bed[:, s])))
    window = np.hanning(SR // 4)
    return bed * 10 ** (-fftconvolve(trim, window / window.sum(), "same") / 20)


def save(path, x):
    with wave.open(str(path), "wb") as out:
        out.setparams((2, 2, SR, 0, "NONE", ""))
        out.writeframes((np.clip(x.T, -1, 1) * 32767).astype("<i2").tobytes())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--sounds", type=Path, required=True, help="unpacked sound effects library")
    args = parser.parse_args()
    timing = json.loads((args.out / "timing.json").read_text(encoding="utf-8"))
    cut = json.loads((HERE / "cut.json").read_text(encoding="utf-8"))
    frames = timing["frames"]
    at = {line["id"]: line["start"] for line in timing["lines"]}
    at |= {line["id"] + "_end": line["speech_end"] for line in timing["lines"]}
    with wave.open(str(args.out / "voice.wav"), "rb") as audio:
        voice = np.frombuffer(audio.readframes(audio.getnframes()), "<i2").astype(float) / 32768
    voice = flt(voice, "highpass", 65)
    voice = voice + 0.25 * flt(voice, "highpass", 3200, 1)
    level = np.sqrt((voice[np.abs(voice) > 0.01] ** 2).mean())
    voice = np.tanh(voice * 0.16 / level * 1.15) / 1.15
    end = frames * SPF
    music, fx = score(frames, at)[:, :end], effects(frames, cut["sfx"], cut["sounds"], args.sounds)[:, :end]
    # A true rest before the two reveals. Only the voice crosses it.
    rest = np.ones(end)
    for a, b in ((at["after"] - 4, at["after"]), (1481, 1485)):
        rest[a * SPF:b * SPF] = 0
    rest = np.convolve(rest, np.ones(480) / 480, "same")
    fade = np.minimum(1, (end - np.arange(end)) / (cut["fade_out"] * SPF))
    music *= rest * fade * duck(voice, 9) * 0.62
    fx *= np.where(rest < 1, rest, 1) * fade * duck(voice, 5) * 0.62
    music, fx = clear(voice, music, timing["lines"], 12.5), clear(voice, fx, timing["lines"], 9)
    mix = np.stack([voice, voice]) + music + fx
    for name, stem in (("music", music), ("effects", fx), ("mix", mix * 0.7)):
        save(args.out / f"{name}.wav", stem)
    raw = args.out / "mix.wav"
    target = "loudnorm=I=-14:TP=-1.5:LRA=11"
    report = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", str(raw), "-af", target + ":print_format=json",
                             "-f", "null", "-"], capture_output=True, text=True, check=True).stderr
    seen = json.loads(report[report.rindex("{"):])
    gain = -14 - float(seen["input_i"])
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y", "-i", str(raw), "-af",
                    f"volume={gain:.2f}dB,aresample=192000,alimiter=limit=0.72:level=0:attack=3:release=60,aresample={SR}",
                    "-c:a", "pcm_s16le", str(args.out / "master.wav")], check=True)
    print(f"mix {seen['input_i']} LUFS, gain {gain:.1f} dB")
    for line in timing["lines"]:
        s = slice(line["start"] * SPF, line["speech_end"] * SPF)
        print(f"{line['id']:9} voice over music {rms(voice[s]) - rms(music[:, s]):5.1f} dB, over effects {rms(voice[s]) - rms(fx[:, s]):5.1f} dB")


if __name__ == "__main__":
    main()
