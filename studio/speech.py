"""Local draft narration and a testable per-session spending boundary."""
import hashlib
import json
import re
import subprocess
import tempfile
import wave
from pathlib import Path

from .job import RATE, read_job


class Flite:
    """A free offline timing voice, available with some FFmpeg builds."""
    def __init__(self, voice="rms"):
        if voice not in {"awb", "kal", "kal16", "rms", "slt"}:
            raise ValueError("unknown Flite voice")
        version = subprocess.check_output(["ffmpeg", "-version"], timeout=15).decode().splitlines()[0]
        self.config = {"provider": "flite", "voice": voice, "version": version,
                       "rate": RATE, "recipe": 1}

    def quote_cents(self, text):
        return 0

    def generate(self, text, target):
        # Only the allowlisted voice enters the filter expression.
        # The input file prevents script punctuation from becoming FFmpeg syntax.
        (target.parent / "script.txt").write_text(text, encoding="utf-8")
        result = subprocess.run(
            ["ffmpeg", "-v", "error", "-nostdin", "-f", "lavfi", "-i",
             f"flite=textfile=script.txt:voice={self.config['voice']}",
             "-ar", str(RATE), "-ac", "1", "-c:a", "pcm_s16le", target.name],
            cwd=target.parent, capture_output=True, timeout=120)
        if result.returncode:
            raise ValueError("Flite synthesis failed. Check ffmpeg -filters for flite or use recorded WAVs.")


def digest(path):
    value = hashlib.sha256()
    with open(path, "rb") as stream:
        while block := stream.read(1 << 20):
            value.update(block)
    return value.hexdigest()


def parse_blend(voice):
    """Read am_michael or am_michael:55+am_onyx:45 as normalised weights."""
    parts = {}
    for part in voice.split("+"):
        match = re.fullmatch(r"([a-z]{2}_[a-z]+)(?::([1-9][0-9]{0,2}))?", part)
        if not match or match[1] in parts:
            raise ValueError(f"invalid Kokoro voice {voice!r}, use a name or name:weight+name:weight")
        parts[match[1]] = int(match[2] or 100)
    total = sum(parts.values())
    return {name: weight / total for name, weight in parts.items()}


class Kokoro:
    """Free local narrator. Needs the optional kokoro-onnx package and two model files."""
    FILES = ("kokoro-v1.0.onnx", "voices-v1.0.bin")

    def __init__(self, models, voice="am_michael:55+am_onyx:45", speed=1.0, engine=None):
        if type(speed) not in (int, float) or not 0.5 <= speed <= 2:
            raise ValueError("Kokoro speed must be between 0.5 and 2")
        self.blend = parse_blend(voice)
        paths = [Path(models) / name for name in self.FILES]
        for path in paths:
            if not path.is_file():
                raise ValueError(f"missing Kokoro model file {path}. See README.md for the download.")
        if engine is None:
            try:
                from importlib.metadata import version
                from kokoro_onnx import Kokoro as Engine
            except ImportError as exc:
                raise ValueError("Kokoro needs: pip install kokoro-onnx") from exc
            engine, release = Engine(*map(str, paths)), version("kokoro-onnx")
        else:
            release = "injected"
        unknown = self.blend.keys() - set(engine.get_voices())
        if unknown:
            raise ValueError(f"unknown Kokoro voice {sorted(unknown)}")
        self.engine = engine
        self.speed = float(speed)
        self.config = {"provider": "kokoro", "voice": voice, "speed": self.speed, "lang": "en-us",
                       "version": release, "models": [digest(p) for p in paths],
                       "rate": RATE, "recipe": 1}

    def quote_cents(self, text):
        return 0

    def generate(self, text, target):
        style = sum(self.engine.get_voice_style(n) * w for n, w in self.blend.items())
        samples, rate = self.engine.create(text, voice=style, speed=self.speed, lang="en-us")
        result = subprocess.run(
            ["ffmpeg", "-v", "error", "-nostdin", "-f", "f32le", "-ar", str(rate), "-ac", "1",
             "-i", "pipe:0", "-ar", str(RATE), "-ac", "1", "-c:a", "pcm_s16le", str(target)],
            input=samples.astype("<f4").tobytes(), capture_output=True, timeout=120)
        if result.returncode:
            raise ValueError("could not convert the Kokoro take")


def valid_take(path):
    if path.is_symlink() or not path.is_file():
        return False
    try:
        with wave.open(str(path), "rb") as audio:
            if audio.getparams()[:3] != (1, 2, RATE) or not audio.getnframes():
                return False
            audio.setpos(audio.getnframes() - 1)
            return len(audio.readframes(1)) == 2
    except (wave.Error, OSError, EOFError):
        return False


class SpeechSession:
    """One job at a time. Simulated costs only. No live billing or remote provider."""
    def __init__(self, provider, limit_cents=0):
        if type(limit_cents) is not int or limit_cents < 0:
            raise ValueError("expected a non-negative integer budget")
        self.provider = provider
        self.remaining = limit_cents
        self.hits = 0
        self.uncertain = set()

    def take(self, text, folder):
        identity = json.dumps([self.provider.config, text], sort_keys=True).encode()
        key = hashlib.sha256(identity).hexdigest()
        path = folder / f"{key}.wav"
        if valid_take(path):
            self.hits += 1
            return path
        if path in self.uncertain:
            raise ValueError("unresolved generation failure, reconcile before retry")
        cost = self.provider.quote_cents(text)
        if type(cost) is not int or not 0 <= cost <= self.remaining:
            raise ValueError("speech request exceeds remaining budget")
        self.remaining -= cost
        self.uncertain.add(path)
        with tempfile.TemporaryDirectory(dir=folder) as tmp:
            result = Path(tmp) / "take.wav"
            self.provider.generate(text, result)
            if not valid_take(result):
                raise ValueError("provider returned invalid audio")
            result.replace(path)
        self.uncertain.remove(path)
        return path


def narrate(path, session):
    job = read_job(path, script=True)
    root = path.resolve().parent
    output = root / f"{job['job_id']}-{job['revision']}.json"
    if output.exists() or output.is_symlink():
        raise FileExistsError(f"{output} exists, use a new revision")
    folder = root
    for name in (".cache", job["channel_id"], job["job_id"]):
        folder = folder / name
        if folder.is_symlink():
            raise ValueError("symlinked voice cache")
        folder.mkdir(exist_ok=True)
    for scene in job["scenes"]:
        take = session.take(scene.pop("spoken_text", scene["text"]), folder)
        scene["audio"] = take.relative_to(root).as_posix()
        for shot in scene["shots"]:
            shot["visual"] = shot["visual"].relative_to(root).as_posix()
    with output.open("x", encoding="utf-8") as stream:
        json.dump(job, stream, indent=2)
        stream.write("\n")
    return output
