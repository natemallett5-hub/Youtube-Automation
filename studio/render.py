"""Plan from decoded sample counts, assemble shots, verify, publish locally."""
import json
import shutil
import tempfile
import wave
from pathlib import Path

from . import media
from .job import FPS, GAP, RATE, SAMPLES_PER_FRAME, VIDEO, destination, read_job


def stamp(frame):
    seconds, ms = divmod(frame * 1000 // FPS, 1000)
    minutes, sec = divmod(seconds, 60)
    hours, minute = divmod(minutes, 60)
    return f"{hours:02}:{minute:02}:{sec:02},{ms:03}"


def prepare(job, work):
    clock = 0
    timeline = []
    with wave.open(str(work / "narration.wav"), "wb") as master:
        master.setparams((1, 2, RATE, 0, "NONE", ""))
        for i, scene in enumerate(job["scenes"]):
            take = work / f"take{i}.wav"
            media.encode(*media.local(scene["audio"]), "-map", "0:a:0", "-ar", RATE,
                         "-ac", 1, "-c:a", "pcm_s16le", take)
            with wave.open(str(take), "rb") as audio:
                count = audio.getnframes()
                if not count:
                    raise ValueError(f"{scene['id']}: empty audio")
                spoken = (count + SAMPLES_PER_FRAME - 1) // SAMPLES_PER_FRAME
                frames = spoken + GAP
                while data := audio.readframes(RATE):
                    master.writeframesraw(data)
                master.writeframesraw(bytes((frames * SAMPLES_PER_FRAME - count) * 2))
            take.unlink()
            shots = scene["shots"]
            if shots[-1]["at_frame"] >= spoken:
                raise ValueError(f"{scene['id']}: shot starts after speech ends")
            for j, shot in enumerate(shots):
                path = shot["visual"]
                end = shots[j+1]["at_frame"] if j+1 < len(shots) else frames
                shot["frames"] = end - shot["at_frame"]
                stream = next((s for s in media.streams(path) if s["codec_type"] == "video"), None)
                if stream is None:
                    raise ValueError(f"{scene['id']}: no visual stream")
                if path.suffix.lower() in VIDEO:
                    available = round(float(stream.get("duration", 0)) * FPS)
                    if shot.get("source_frame", 0) + shot["frames"] > available:
                        raise ValueError(f"{scene['id']}: video range exceeds {path.name}")
            timeline.append({"id": scene["id"], "start_frame": clock, "samples": count,
                             "cue_end_frame": clock+spoken, "end_frame": clock+frames,
                             "shots": [{"start_frame": clock+s["at_frame"], "frames": s["frames"]}
                                       for s in shots]})
            clock += frames
    return timeline


def render(path, runs=Path("runs")):
    job = read_job(path)
    dest = destination(job, runs)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".render-", dir=dest.parent) as tmp:
        work = Path(tmp)
        package = work / "review"
        package.mkdir()
        timeline = prepare(job, work)
        captions, cuts = [], []
        for i, (scene, timing) in enumerate(zip(job["scenes"], timeline), 1):
            start, end = stamp(timing["start_frame"]), stamp(timing["cue_end_frame"])
            captions.append(f"{i}\n{start} --> {end}\n{scene['text'].strip()}\n\n")
            for shot in scene["shots"]:
                clip = work / f"shot{len(cuts)}.mp4"
                media.shot_clip(shot, shot["frames"], clip)
                cuts.append(f"file '{clip.name}'\n")
            print(f"[{i}/{len(timeline)}] {scene['id']}  {start}", flush=True)
        (work / "list.txt").write_text("".join(cuts), encoding="utf-8")
        movie = package / "review.mp4"
        media.encode("-f", "concat", "-safe", 1, "-i", work / "list.txt",
                     "-i", work / "narration.wav", "-map", "0:v:0", "-map", "1:a:0",
                     "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", movie)
        media.verify(movie, timeline[-1]["end_frame"])
        (package / "review.srt").write_text("".join(captions), encoding="utf-8")
        (package / "timeline.json").write_text(json.dumps(timeline, indent=2)+"\n", encoding="utf-8")
        shutil.copyfile(path, package / "job.json")
        (work / "narration.wav").rename(package / "narration.wav")
        package.rename(dest)
    return dest
