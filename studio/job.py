"""Versioned local scene contract. Validate the entire edit before encoding."""
import json
import re
from pathlib import Path

FPS = 25
RATE = 48000
SAMPLES_PER_FRAME = RATE // FPS
GAP = 5
VIDEO = {".mov", ".mp4"}
STILL = {".ppm", ".png", ".jpg", ".jpeg"}
AUDIO = {".wav", ".mp3", ".flac", ".m4a"}


def fields(obj, required, extra=()):
    if not isinstance(obj, dict):
        raise ValueError("expected a JSON object")
    missing = set(required) - obj.keys()
    unknown = obj.keys() - set(required) - set(extra)
    if missing or unknown:
        raise ValueError(f"missing fields {sorted(missing)}, unknown fields {sorted(unknown)}")


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", value):
        raise ValueError(f"invalid ID {value!r}, use lowercase letters, digits, _ or -")
    return value


def asset(root, name, allowed):
    if not isinstance(name, str) or not name or "\x00" in name:
        raise ValueError("expected an asset filename")
    rel = Path(name)
    if rel.is_absolute() or ".." in rel.parts:
        raise ValueError(f"unsafe asset path {name}")
    path = (root / rel).resolve()
    if not path.is_relative_to(root) or not path.is_file() or path.suffix.lower() not in allowed:
        raise ValueError(f"missing, unsupported or out-of-project asset {name}")
    return path


def read_job(path, *, script=False):
    root = path.resolve().parent
    job = json.loads(path.read_text(encoding="utf-8"))
    fields(job, ("schema_version", "channel_id", "job_id", "revision", "scenes"))
    if type(job["schema_version"]) is not int or job["schema_version"] != 1:
        raise ValueError("expected schema_version 1")
    for key in ("channel_id", "job_id", "revision"):
        identifier(job[key])
    if not isinstance(job["scenes"], list) or not job["scenes"]:
        raise ValueError("scenes must be a nonempty list")
    seen = set()
    for scene in job["scenes"]:
        if script:
            fields(scene, ("id", "text", "shots"), ("spoken_text",))
        else:
            fields(scene, ("id", "text", "audio", "shots"))
        name = identifier(scene["id"])
        if name in seen:
            raise ValueError(f"duplicate scene ID {name}")
        seen.add(name)
        text = scene["text"]
        if not isinstance(text, str) or not text.strip() or len(text.splitlines()) != 1 or "\n" in text or "\r" in text or "-->" in text:
            raise ValueError(f"{name}: expected a single line of caption text")
        if script:
            spoken = scene.get("spoken_text", text)
            if not isinstance(spoken, str) or not spoken.strip() or "\x00" in spoken:
                raise ValueError(f"{name}: invalid spoken_text")
        else:
            scene["audio"] = asset(root, scene["audio"], AUDIO)
        if not isinstance(scene["shots"], list) or not scene["shots"]:
            raise ValueError(f"{name}: shots must be a nonempty list")
        previous = -1
        for shot in scene["shots"]:
            fields(shot, ("visual", "at_frame"), ("source_frame",))
            shot["visual"] = asset(root, shot["visual"], STILL | VIDEO)
            at = shot["at_frame"]
            start = shot.get("source_frame", 0)
            if type(at) is not int or at <= previous or (previous == -1 and at != 0):
                raise ValueError(f"{name}: shot frames must start at zero and increase")
            if type(start) is not int or start < 0 or (start and shot["visual"].suffix.lower() in STILL):
                raise ValueError(f"{name}: invalid source_frame")
            previous = at
    return job


def destination(job, runs):
    """Disallow redirects under the output root, including between channels."""
    dest = Path(runs).absolute()
    for key in ("channel_id", "job_id", "revision"):
        if dest.is_symlink():
            raise ValueError(f"symlinked output directory {dest}")
        dest = dest / job[key]
    if dest.exists() or dest.is_symlink():
        raise FileExistsError(f"output {dest} already exists, choose a new revision")
    return dest
