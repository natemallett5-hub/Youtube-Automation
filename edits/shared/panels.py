"""Turn a video frame into a printed-comic panel, a page of panels or a character cut-out.

The results are redrawn frames. Do not present them as pages from an official manga.
"""
import cv2
import numpy as np

PAPER, INK = (236, 243, 246), (26, 20, 20)


def panel(frame, scale=2, dot=9):
    """Ink lines, solid blacks, clean whites and a 45 degree dot screen in between."""
    smooth = cv2.resize(cv2.bilateralFilter(frame, 9, 40, 9), None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    grey = cv2.cvtColor(smooth, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
    edges = cv2.GaussianBlur(grey, (0, 0), 1.6) - 0.985 * cv2.GaussianBlur(grey, (0, 0), 4.2)
    lines = np.clip(1 + np.tanh(38 * (edges - 0.004)), 0, 1)
    low, high = np.percentile(grey, [4, 93])
    light = cv2.GaussianBlur(np.clip((grey - low) / (high - low + 1e-6), 0, 1), (0, 0), 1.5)
    yy, xx = np.mgrid[0:grey.shape[0], 0:grey.shape[1]].astype(np.float32)
    turn = 2 * np.pi / dot / np.sqrt(2)
    screen = (np.cos((xx + yy) * turn) + np.cos((yy - xx) * turn)) / 4 + 0.5
    tone = np.clip((light * 1.25 - 0.12 - screen) * 7 + 0.5, 0, 1)
    tone = np.where(light > 0.70, 1, np.where(light < 0.20, 0, tone))
    print_ = cv2.GaussianBlur(np.minimum(tone, lines).astype(np.float32), (0, 0), 0.7)[..., None]
    return (np.float32(INK) + (np.float32(PAPER) - np.float32(INK)) * print_).astype(np.uint8)


def page(items, width, height):
    """Lay panels on white paper. Each item is image, focus point, zoom and a polygon of page corners."""
    sheet = np.full((height, width, 3), PAPER, np.uint8)
    for image, (fx, fy), zoom, corners in items:
        corners = np.array(corners, np.int32)
        cx, cy = corners.mean(axis=0)
        move = np.float32([[zoom, 0, cx - fx * zoom], [0, zoom, cy - fy * zoom]])
        art = cv2.warpAffine(image, move, (width, height), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REFLECT)
        mask = np.zeros((height, width), np.uint8)
        cv2.fillPoly(mask, [corners], 255, cv2.LINE_AA)
        alpha = mask[..., None] / 255
        sheet = (sheet * (1 - alpha) + art * alpha).astype(np.uint8)
        cv2.polylines(sheet, [corners], True, INK, 9, cv2.LINE_AA)
    return sheet


def camera(image, centre, zoom, tilt=0.0, size=(1920, 1080)):
    """Look at one point of a page. Move the centre and zoom over time for a slide or push-in."""
    move = cv2.getRotationMatrix2D(centre, tilt, zoom)
    move[0, 2] += size[0] / 2 - centre[0]
    move[1, 2] += size[1] / 2 - centre[1]
    return cv2.warpAffine(image, move, size, flags=cv2.INTER_AREA if zoom < 0.8 else cv2.INTER_LINEAR,
                          borderMode=cv2.BORDER_CONSTANT, borderValue=PAPER)


def ink_wipe(before, after, progress):
    """A ragged ink edge that sweeps left to right, turning one picture into another."""
    height, width = before.shape[:2]
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
    ragged = 26 * np.sin(yy / 31) + 17 * np.sin(yy / 11 + 1) + 34 * np.sin(yy / 83)
    edge = xx + yy * 0.35 + ragged
    at = -100 + progress * (width + height * 0.35 + 260)
    mix = np.clip((at - edge) / 3, 0, 1)[..., None]
    line = np.clip(1 - abs(at - edge - 8) / 11, 0, 1)[..., None]
    return ((before * (1 - mix) + after * mix) * (1 - line) + 20 * line).astype(np.uint8)


class Cutout:
    """Find the character with the isnet-anime model, isnet-anime.onnx from the rembg releases."""

    def __init__(self, model):
        import onnxruntime
        self.net = onnxruntime.InferenceSession(str(model), providers=["CPUExecutionProvider"])

    def __call__(self, frame):
        x = cv2.resize(frame, (1024, 1024))[..., ::-1].astype(np.float32) / 255 - np.float32([0.485, 0.456, 0.406])
        mask = self.net.run(None, {self.net.get_inputs()[0].name: x.transpose(2, 0, 1)[None]})[0][0, 0]
        mask = (mask - mask.min()) / (mask.max() - mask.min() + 1e-6)
        return np.clip((cv2.resize(mask, frame.shape[1::-1]) - 0.15) / 0.7, 0, 1)
