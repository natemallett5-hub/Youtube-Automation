"""Cut the supplied footage to the measured narration, with captions and callouts burned in.

python picture.py --sources FOOTAGE_FOLDER --out BUILD_FOLDER [--stills 30,150,...] [--fps 60 [--smooth]]

Edit positions always use the 25 fps clock. --fps 60 only draws more often: zooms, shakes, labels and
captions become smoother while the animation keeps its own drawings. --smooth also invents in-between
pictures with motion estimation, which can smear fast punches.
"""
import argparse
import json
import subprocess
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
W, H, FPS = 1920, 1080, 25
NATIVE = 24000 / 1001
FONT = "/usr/share/fonts/truetype/google-fonts/ofl/montserrat/Montserrat[wght].ttf"
AMBER = (255, 190, 60)


def font(size, weight=800):
    face = ImageFont.truetype(FONT, size)
    face.set_variation_by_axes([weight])
    return face


def decode(path, start, count, native, crop):
    """Decode `count` frames. Native 23.976 footage plays one source frame per output frame."""
    filters = [] if native else [f"fps={FPS}"]
    if crop:
        filters.append("crop={2}:{3}:{0}:{1}".format(*crop))
    filters.append("scale=1440:1080")
    raw = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-ss", f"{start:.3f}", "-i", str(path), "-an",
                          "-vf", ",".join(filters), "-frames:v", str(count), "-f", "rawvideo",
                          "-pix_fmt", "bgr24", "pipe:1"], capture_output=True, check=True).stdout
    frames = np.frombuffer(raw, np.uint8).reshape(-1, 1080, 1440, 3)
    if len(frames) < count:
        raise ValueError(f"{path.name} at {start}s is short, {len(frames)} of {count} frames")
    return frames


def indexes(shot, length, times):
    """Source position for each drawn time, in source frames from the start of the shot."""
    speed = shot.get("speed", 1)
    if speed < 0:
        return [max(0, length - 1 - t) * -speed for t in times]
    moving = length - shot.get("freeze", 0)
    return [min(t, moving - 1) * speed for t in times]


def poses(frames):
    """Index of every new drawing. Anime holds a pose for several frames, so most frames repeat."""
    small = [cv2.resize(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (480, 360), interpolation=cv2.INTER_AREA) for f in frames]
    return [0] + [i for i in range(1, len(small)) if (cv2.absdiff(small[i], small[i - 1]) > 12).mean() > 0.002]


def blend_between(frames, positions, hold=4):
    """Glide from one drawing to the next with optical flow.

    A pose held longer than `hold` frames stays still until its last `hold` frames, so real pauses survive.
    Pairs that do not match, such as cuts, flashes and big leaps, stay as hard steps.
    """
    flow = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    yy, xx = np.mgrid[0:1080, 0:1440].astype(np.float32)
    sy, sx = np.mgrid[0:540, 0:720].astype(np.float32)
    keys, cache = poses(frames), {}
    for position in positions:
        slot = max(i for i, k in enumerate(keys) if k <= position)
        a = keys[slot]
        if slot + 1 == len(keys):
            yield frames[a]
            continue
        b = keys[slot + 1]
        begin = max(a, b - hold)
        u = (position - begin) / (b - begin)
        if u < 0.02:
            yield frames[a]
            continue
        if a not in cache:
            small = [cv2.cvtColor(cv2.resize(f, (720, 540), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
                     for f in (frames[a], frames[b])]
            forward, back = flow.calc(small[0], small[1], None), flow.calc(small[1], small[0], None)
            landed = cv2.remap(small[1], sx + forward[..., 0], sy + forward[..., 1], cv2.INTER_LINEAR)
            wrong = (cv2.absdiff(landed, small[0]) > 28).mean()
            cache = {a: None if wrong > 0.07 else [cv2.resize(f, (1440, 1080)) * 2 for f in (forward, back)]}
        if cache[a] is None:
            yield frames[a]
            continue
        forward, back = cache[a]
        first, second = (cv2.remap(frames[k], xx - f[..., 0] * w, yy - f[..., 1] * w, cv2.INTER_LINEAR,
                                   borderMode=cv2.BORDER_REPLICATE) for k, f, w in ((a, forward, u), (b, back, 1 - u)))
        # Where the two guesses disagree, show the nearer drawing instead of a ghost of both.
        clash = cv2.GaussianBlur((cv2.absdiff(first, second).max(axis=2) > 36).astype(np.float32), (0, 0), 3)
        clash = np.clip(clash * 2.5, 0, 1)
        weight = (u * (1 - clash) + (1.0 if u >= 0.5 else 0.0) * clash)[..., None]
        yield (first * (1 - weight) + second * weight).astype(np.uint8)


def fill(image, shot, u, jolt):
    a, b = shot.get("zoom", [1.0, 1.0])
    zoom = (a + (b - a) * u) * W / 1440 * (1.03 if shot.get("shake") else 1)
    cy = 405 + shot.get("y", 0.35) * 270
    m = np.float32([[zoom, 0, W / 2 - 720 * zoom + jolt[0]], [0, zoom, H / 2 - cy * zoom + jolt[1]]])
    return cv2.warpAffine(image, m, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def inset(image):
    small = cv2.GaussianBlur(cv2.resize(image[135:945], (480, 270), interpolation=cv2.INTER_AREA), (0, 0), 12)
    back = cv2.convertScaleAbs(cv2.resize(small, (W, H)), alpha=0.42)
    h, w = 940, 1253
    x, y = (W - w) // 2, 50
    back[y - 4:y + h + 4, x - 4:x + w + 4] = 235
    back[y:y + h, x:x + w] = cv2.resize(image, (w, h), interpolation=cv2.INTER_AREA)
    return back


def calm(frame, state, rate=FPS):
    """Hold back sudden full-frame brightness jumps, so rapid white impact frames do not strobe."""
    level = float(cv2.resize(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), (64, 36), interpolation=cv2.INTER_AREA).mean())
    held = state.get("level", min(level, 90.0))
    gain = min(1.0, held * 1.08 / max(level, 1))
    state["level"] = held + (min(level, 105.0) - held) * (1 - 0.88 ** (FPS / rate))
    return cv2.convertScaleAbs(frame, alpha=gain)


def sprite(draw_into):
    """Render a transparent layer once and keep only its bounding box."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_into(ImageDraw.Draw(layer))
    box = layer.getbbox()
    pixels = np.asarray(layer.crop(box)).astype(np.float32)
    return box, pixels[..., 2::-1] * (pixels[..., 3:] / 255), 1 - pixels[..., 3:] / 255


def lay(frame, item, alpha=1.0):
    (x0, y0, x1, y1), colour, keep = item
    part = frame[y0:y1, x0:x1]
    part[:] = (part * (1 - alpha * (1 - keep)) + colour * alpha).astype(np.uint8)


def phrases(lines, most=4, wide=22):
    """Split at punctuation, then share each clause out evenly so no word is stranded."""
    out = []
    for line in lines:
        clause = []
        for word, at in line["words"]:
            clause.append((word, at))
            if word[-1] not in ".,?!" and (word, at) != tuple(line["words"][-1]):
                continue
            for parts in range(1, len(clause) + 1):
                edges = [round(i * len(clause) / parts) for i in range(parts + 1)]
                groups = [clause[i:j] for i, j in zip(edges, edges[1:])]
                if all(len(g) <= most and len(" ".join(w for w, _ in g)) <= wide for g in groups):
                    break
            out += [[g[0][1], None, " ".join(w for w, _ in g), line["speech_end"] / FPS] for g in groups]
            clause = []
    for a, b in zip(out, out[1:]):
        a[1] = min(b[0], a[3] + 0.25)
    out[-1][1] = out[-1][3] + 0.25
    return [(round(s * FPS), round(e * FPS), text) for s, e, text, _ in out]


def caption(text):
    face = font(66)
    return sprite(lambda d: d.text((W / 2, 948), text, font=face, anchor="mm", fill="white",
                                   stroke_width=7, stroke_fill=(12, 12, 16)))


def tag(number, text):
    face = font(44)

    def draw(d):
        width = d.textlength(text, font=face)
        d.rectangle((90, 80, 158, 148), fill=AMBER)
        d.rectangle((158, 80, 158 + width + 48, 148), fill=(14, 14, 18, 235))
        d.text((124, 114), number, font=face, anchor="mm", fill=(14, 14, 18))
        d.text((182, 114), text, font=face, anchor="lm", fill="white")
    return sprite(draw)


def note(item):
    face = font(46)
    (x, y), (lx, ly) = item["xy"], item["label"]

    def draw(d):
        half = d.textlength(item["text"], font=face) / 2 + 24
        d.line((lx, ly, x, y), fill=AMBER, width=6)
        d.ellipse((x - 13, y - 13, x + 13, y + 13), fill=AMBER, outline=(14, 14, 18), width=3)
        d.rectangle((lx - half, ly - 38, lx + half, ly + 38), fill=(14, 14, 18, 240), outline=AMBER, width=4)
        d.text((lx, ly), item["text"], font=face, anchor="mm", fill="white")
    return sprite(draw)


def stamp(frame):
    ms = frame * 1000 // FPS
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sources", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--stills", help="comma separated output frames to save instead of encoding")
    parser.add_argument("--fps", type=int, default=FPS, choices=(25, 50, 60))
    parser.add_argument("--smooth", action="store_true", help="invent in-between pictures")
    parser.add_argument("--only", help="first,last edit frame, whole shots only, for a short test")
    args = parser.parse_args()
    rate = args.fps
    cut = json.loads((HERE / "cut.json").read_text(encoding="utf-8"))
    timing = json.loads((args.out / "timing.json").read_text(encoding="utf-8"))
    total, shots = timing["frames"], cut["shots"]
    starts = [s["at"] for s in shots]
    if starts[0] != 0 or starts != sorted(set(starts)) or starts[-1] >= total:
        raise ValueError("shots must start at zero, increase and end inside the narration")
    cues = phrases(timing["lines"])
    (args.out / "captions.srt").write_text("".join(
        f"{i}\n{stamp(a)} --> {stamp(b)}\n{t}\n\n" for i, (a, b, t) in enumerate(cues, 1)), encoding="utf-8")
    wanted = {int(n) for n in args.stills.split(",")} if args.stills else None
    encoder = None
    if wanted is None:
        temp = args.out / "picture.tmp.mp4"
        encoder = subprocess.Popen(["ffmpeg", "-v", "error", "-nostdin", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24",
                                    "-s", f"{W}x{H}", "-r", str(rate), "-i", "pipe:0", "-c:v", "libx264", "-crf", "17",
                                    "-preset", "veryfast", "-pix_fmt", "yuv420p", str(temp)], stdin=subprocess.PIPE)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    edge = np.clip(((xx / W - .5) ** 2 + (yy / H - .5) ** 2) * 1.0 - 0.12, 0, 1)
    vignette = cv2.merge([((1 - edge) * 255).astype(np.uint8)] * 3)
    rng = np.random.default_rng(7)
    layers = {}
    low, high = map(int, args.only.split(",")) if args.only else (0, total)
    drawn = 0
    for k, shot in enumerate(shots):
        begin, end = shot["at"], shots[k + 1]["at"] if k + 1 < len(shots) else total
        if wanted is not None and not any(begin <= n < end for n in wanted):
            continue
        if begin < low or end > high:
            continue
        length, steady = end - begin, {}
        # Every drawn frame that falls inside this shot, as a time on the 25 fps edit clock.
        ticks = range(-(-begin * rate // FPS), -(-end * rate // FPS))
        times = [n * FPS / rate - begin for n in ticks]
        if shot["src"]:
            source, order = cut["sources"][shot["src"]], indexes(shot, length, times)
            step = NATIVE if source.get("native") else FPS
            first = shot["t"] - (max(order) / step if shot.get("speed", 1) < 0 else 0)
            frames = decode(args.sources / source["file"], first, int(max(order)) + 1, source.get("native"), source.get("crop"))
            if args.smooth:
                frames = blend_between(frames, order)
        jolts = rng.normal(0, 1, (length + 1, 2)) * shot.get("shake", 0) * np.exp(-np.arange(length + 1) / 5)[:, None]
        for j, i in enumerate(times):
            n = begin + i
            jolt = jolts[int(i)] + (jolts[int(i) + 1] - jolts[int(i)]) * (i % 1)
            if wanted is not None and n not in wanted and not (shot.get("calm") or args.smooth):
                continue
            if not shot["src"]:
                frame = np.zeros((H, W, 3), np.uint8)
            else:
                image = next(frames) if args.smooth else frames[int(order[j])]
                frame = inset(image) if shot.get("mode") == "inset" else fill(image, shot, i / max(1, length - 1), jolt)
                if "wash" in shot:
                    grey = cv2.cvtColor(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR)
                    frame = cv2.addWeighted(frame, 1 - shot["wash"], grey, shot["wash"], 0)
                frame = cv2.multiply(frame, vignette, scale=1 / 255)
                if shot.get("calm"):
                    frame = calm(frame, steady, rate)
                if i < shot.get("flash", 0):
                    white = 0.85 * (1 - i / shot["flash"])
                    frame = cv2.addWeighted(frame, 1 - white, np.full_like(frame, 255), white, 0)
            if "tag" in shot:
                key = tuple(shot["tag"])
                layers.setdefault(key, tag(*key))
                fresh = k == 0 or shots[k - 1].get("tag") != shot["tag"]
                lay(frame, layers[key], min(1.0, (i + 1) / 4) if fresh else 1)
            for item in shot.get("notes", []):
                if n >= item["from"]:
                    layers.setdefault(item["text"], note(item))
                    lay(frame, layers[item["text"]], min(1, (n - item["from"] + 1) / 4))
            for a, b, text in cues:
                if a <= n < b:
                    layers.setdefault(("cue", text), caption(text))
                    lay(frame, layers["cue", text])
            left = total - n
            if left <= cut["fade_out"]:
                frame = cv2.convertScaleAbs(frame, alpha=max(0, left - 1) / cut["fade_out"])
            if encoder:
                encoder.stdin.write(frame.tobytes())
                drawn += 1
            elif n in wanted:
                cv2.imwrite(str(args.out / f"still-{int(n):04}.jpg"), frame, [cv2.IMWRITE_JPEG_QUALITY, 92])
    if encoder:
        encoder.stdin.close()
        if encoder.wait():
            raise SystemExit("picture encode failed")
        temp.replace(args.out / "picture.mp4")
        print(f"{drawn} frames at {rate} fps, {len(shots)} shots, {len(cues)} caption phrases")


if __name__ == "__main__":
    main()
