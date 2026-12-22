"""Join picture and sound, then refuse to deliver a cut that fails the technical checks.

python finish.py --out BUILD_FOLDER --name ippo-feint-v1
"""
import argparse
import json
import re
import shutil
import subprocess
from pathlib import Path

import cv2
import numpy as np


def run(*args):
    return subprocess.run([str(a) for a in args], capture_output=True, text=True, check=True)


def flashes(path):
    """Most opposing brightness swings over a quarter of the frame within one second. Over 6 is unsafe."""
    video, seen = cv2.VideoCapture(str(path)), []
    # Sample at 25 to 30 pictures a second, so a swing is not hidden by spreading it over more frames.
    every = max(1, round(video.get(cv2.CAP_PROP_FPS) / 30))
    window = round(video.get(cv2.CAP_PROP_FPS) / every)
    n = 0
    while True:
        ok, frame = video.read()
        if not ok:
            break
        n += 1
        if (n - 1) % every:
            continue
        grey = cv2.resize(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), (64, 36), interpolation=cv2.INTER_AREA)
        seen.append((grey / 255) ** 2.2)
    seen = np.array(seen)
    step, side, events = np.diff(seen, axis=0), 0, []
    for i, change in enumerate(step):
        up = ((change >= .1) & (seen[i] < .8)).mean() >= .25
        down = ((change <= -.1) & (seen[i + 1] < .8)).mean() >= .25
        if (up and side != 1) or (down and not up and side != -1):
            side = 1 if up else -1
            events.append(i)
    events = np.array(events)
    return max((int(((events >= t) & (events < t + window)).sum()) for t in range(len(seen))), default=0)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--name", required=True)
    args = parser.parse_args()
    out, final = args.out, args.out / f"{args.name}.mp4"
    if final.exists():
        raise SystemExit(f"{final} exists, choose a new name")
    temp = out / "join.tmp.mp4"
    run("ffmpeg", "-v", "error", "-nostdin", "-y", "-i", out / "picture.mp4", "-i", out / "master.wav", "-map", "0:v",
        "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", temp)
    frames = json.loads((out / "timing.json").read_text(encoding="utf-8"))["frames"]
    video, audio = json.loads(run("ffprobe", "-v", "error", "-show_streams", "-of", "json", temp).stdout)["streams"]
    rate = int(video["r_frame_rate"].split("/")[0]) // int(video["r_frame_rate"].split("/")[1])
    run("ffmpeg", "-v", "error", "-nostdin", "-xerror", "-i", temp, "-f", "null", "-")
    meter = run("ffmpeg", "-nostdin", "-nostats", "-hide_banner", "-i", temp, "-af",
                "ebur128=peak=true:framelog=quiet", "-f", "null", "-").stderr
    loud = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", meter)[-1])
    peak = float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", meter)[-1])
    swings = flashes(temp)
    cues = re.findall(r"(\d+):(\d+):(\d+),(\d+) --> (\d+):(\d+):(\d+),(\d+)", (out / "captions.srt").read_text())
    times = [[(int(c[k]) * 3600 + int(c[k + 1]) * 60 + int(c[k + 2])) * 1000 + int(c[k + 3]) for k in (0, 4)] for c in cues]
    checks = {
        f"1080p{rate} H.264": (video["codec_name"], video["width"], video["height"]) == ("h264", 1920, 1080) and rate in (25, 50, 60),
        f"{video['nb_frames']} frames": int(video["nb_frames"]) == -(-frames * rate // 25),
        "audio within one frame": abs(float(video["duration"]) - float(audio["duration"])) <= 0.04,
        f"loudness {loud} LUFS": -15 <= loud <= -13,
        f"true peak {peak} dBTP": peak <= -1,
        f"{swings} brightness swings a second": swings <= 6,
        f"{len(times)} captions in order": all(a < b for a, b in times) and all(p[1] <= q[0] for p, q in zip(times, times[1:])),
    }
    for name, passed in checks.items():
        print("pass" if passed else "FAIL", name)
    if not all(checks.values()):
        raise SystemExit("not delivered")
    temp.replace(final)
    shutil.copyfile(out / "captions.srt", out / f"{args.name}.srt")
    print(final)


if __name__ == "__main__":
    main()
