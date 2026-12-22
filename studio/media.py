"""FFmpeg helpers. Restrict inputs to local media formats and ignore source dialogue."""
import json
import subprocess

from .job import FPS, RATE, STILL

DEMUX = {".wav": "wav", ".mp3": "mp3", ".flac": "flac", ".m4a": "mov",
         ".mov": "mov", ".mp4": "mov", ".png": "png_pipe", ".ppm": "ppm_pipe",
         ".jpeg": "jpeg_pipe", ".jpg": "jpeg_pipe"}


def invoke(command, *args):
    result = subprocess.run([command, "-v", "error", *map(str, args)],
                            capture_output=True, timeout=3600)
    if result.returncode:
        detail = result.stderr.decode(errors="replace")[-1000:]
        raise ValueError(f"{command} failed: {detail}")
    return result.stdout


def encode(*args):
    invoke("ffmpeg", "-nostdin", "-xerror", "-threads", 2, *args)


def local(path):
    return ["-protocol_whitelist", "file", "-f", DEMUX[path.suffix.lower()], "-i", path]


def streams(path):
    return json.loads(invoke("ffprobe", *local(path), "-show_streams", "-of", "json"))["streams"]


def shot_clip(shot, frames, output):
    path = shot["visual"]
    args = []
    if path.suffix.lower() in STILL:
        args = ["-framerate", FPS]
    else:
        args = ["-ss", shot.get("source_frame", 0) / FPS]
    filters = ("fps=25,scale=1920:1080:force_original_aspect_ratio=decrease,"
               "pad=1920:1080:(ow-iw)/2:(oh-ih)/2,setsar=1")
    if path.suffix.lower() in STILL:
        filters += f",tpad=stop_mode=clone:stop={frames}"
    encode(*args, *local(path), "-map", "0:v:0", "-an", "-vf", filters, "-frames:v", frames,
           "-c:v", "libx264", "-threads", 2, "-pix_fmt", "yuv420p", "-crf", 18,
           "-preset", "veryfast", output)
    if int(streams(output)[0].get("nb_frames", 0)) != frames:
        raise ValueError(f"short video source {path.name}")


def verify(path, frames):
    video, audio = streams(path)
    if (video["codec_name"], video["width"], video["height"], video["r_frame_rate"],
            int(video["nb_frames"])) != ("h264", 1920, 1080, f"{FPS}/1", frames):
        raise ValueError("unexpected video format or frame count")
    if audio["codec_name"] != "aac" or int(audio["sample_rate"]) != RATE:
        raise ValueError("unexpected audio format")
    if abs(float(video["duration"]) - float(audio["duration"])) > 1 / FPS:
        raise ValueError("audio and video differ by more than one frame")
    encode(*local(path), "-f", "null", "-")
