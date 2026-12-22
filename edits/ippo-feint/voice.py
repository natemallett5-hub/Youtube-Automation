"""Narrate script.json, lay the takes on a frame clock and align every word.

python voice.py --models KOKORO_FOLDER --asr PARAKEET_FOLDER --out BUILD_FOLDER
"""
import argparse
import difflib
import json
import re
import sys
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from studio.job import FPS, RATE  # noqa: E402
from studio.speech import Kokoro, SpeechSession  # noqa: E402

LEAD = 0.30


def load(path):
    with wave.open(str(path), "rb") as audio:
        return np.frombuffer(audio.readframes(audio.getnframes()), "<i2").astype(np.float32) / 32768


def trim(x, floor=0.006):
    """Drop model padding so the gaps in the script are the real pauses."""
    loud = np.flatnonzero(np.abs(x) > floor)
    return x[max(0, loud[0] - RATE // 50):loud[-1] + RATE // 20]


def norm(word):
    return re.sub(r"[^a-z]", "", word.lower())


def recogniser(folder):
    import sherpa_onnx
    return sherpa_onnx.OfflineRecognizer.from_transducer(
        *(str(folder / f"{n}.int8.onnx") for n in ("encoder", "decoder", "joiner")),
        tokens=str(folder / "tokens.txt"), num_threads=2, model_type="nemo_transducer")


def hear(asr, x):
    pad = RATE // 2
    stream = asr.create_stream()
    stream.accept_waveform(RATE, np.concatenate([np.zeros(pad, np.float32), x, np.zeros(pad, np.float32)]))
    asr.decode_stream(stream)
    words = []
    for token, at in zip(stream.result.tokens, stream.result.timestamps):
        if token.startswith((" ", "\u2581")) or not words:
            words.append([token.strip(" \u2581"), at - 0.5])
        else:
            words[-1][0] += token
    return stream.result.text, words


def align(display, heard, length):
    """Give each display word a start. Interpolate where the recogniser spelled a name its own way."""
    a, b = [norm(w) for w in display], [norm(w) for w, _ in heard]
    start = [None] * len(a)
    for i, j, n in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(n):
            start[i + k] = max(0.0, heard[j + k][1])
    exact = sum(s is not None for s in start)
    start[0] = 0.0
    known = [i for i, s in enumerate(start) if s is not None] + [len(a)]
    for lo, hi in zip(known, known[1:]):
        end = length if hi == len(a) else start[hi]
        weights = [len(w) + 2 for w in display[lo:hi]]
        for k in range(lo + 1, hi):
            start[k] = start[lo] + (end - start[lo]) * sum(weights[:k - lo]) / sum(weights)
    return start, exact


def main():
    parser = argparse.ArgumentParser()
    for name in ("models", "asr", "out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    script = json.loads((HERE / "script.json").read_text(encoding="utf-8"))
    cache = args.out / "takes"
    cache.mkdir(parents=True, exist_ok=True)
    voice = script["voice"]
    session = SpeechSession(Kokoro(args.models, voice["voice"], voice["speed"]))
    asr = recogniser(args.asr)
    clock, master, lines = round(LEAD * FPS), [np.zeros(round(LEAD * FPS) * RATE // FPS, np.float32)], []
    for line in script["lines"]:
        spoken = line["text"]
        for name, sound in script["say"].items():
            spoken = re.sub(rf"\b{re.escape(name)}(?!\w|')", sound, spoken)
        take = trim(load(session.take(spoken, cache)))
        length = len(take) / RATE
        text, heard = hear(asr, take)
        display = line["text"].split()
        starts, exact = align(display, heard, length)
        frames = int(np.ceil((length + line["gap"]) * FPS))
        master.append(np.pad(take, (0, frames * RATE // FPS - len(take))))
        lines.append({"id": line["id"], "start": clock, "speech_end": clock + int(np.ceil(length * FPS)),
                      "end": clock + frames, "heard": text,
                      "words": [[w, round(clock / FPS + s, 3)] for w, s in zip(display, starts)]})
        print(f"{clock/FPS:6.2f} {length:5.2f}s {exact}/{len(display)}  {line['id']:9} {text}")
        clock += frames
    audio = np.concatenate(master)
    with wave.open(str(args.out / "voice.wav"), "wb") as out:
        out.setparams((1, 2, RATE, 0, "NONE", ""))
        out.writeframes((np.clip(audio, -1, 1) * 32767).astype("<i2").tobytes())
    words = sum(len(l["words"]) for l in lines)
    (args.out / "timing.json").write_text(json.dumps({"frames": clock, "lines": lines}, indent=1), encoding="utf-8")
    print(f"{clock/FPS:.2f}s, {words} words, {words/(clock/FPS)*60:.0f} per finished minute")


if __name__ == "__main__":
    main()
