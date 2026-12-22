"""Make a deterministic four-scene timing fixture. No downloads or secret keys."""
import json
import math
import struct
import wave
from pathlib import Path

from .example import script

COLORS = ["19336e", "ff6443", "204ab5", "172549"]


def tone(path, seconds, frequency):
    # One second contains a whole number of periods.
    samples = [int(2500 * math.sin(2 * math.pi * frequency * i / 48000))
               for i in range(48000)]
    with wave.open(str(path), "wb") as audio:
        audio.setparams((1, 2, 48000, 0, "NONE", ""))
        audio.writeframes(struct.pack("<48000h", *samples) * seconds)


def make_fixture(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=False)
    scenes = []
    for i, color in enumerate(COLORS, 1):
        picture = f"{i}.ppm"
        audio = f"{i}.wav"
        (folder / picture).write_bytes(b"P6\n320 180\n255\n" + bytes.fromhex(color) * 57600)
        tone(folder / audio, i + 1, 120 + i * 100)
        scenes.append({"id": f"beat-{i}", "text": f"Test tone {i}", "audio": audio,
                       "shots": [{"visual": picture, "at_frame": 0}]})
    job = {"schema_version": 1, "channel_id": "example", "job_id": "timing",
           "revision": "v1", "scenes": scenes}
    (folder / "script.json").write_text(json.dumps(script(), indent=2) + "\n", encoding="utf-8")
    path = folder / "job.json"
    path.write_text(json.dumps(job, indent=2) + "\n", encoding="utf-8")
    return path
