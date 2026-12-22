"""Local draft narration and a testable per-session spending boundary."""
import hashlib
import json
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
