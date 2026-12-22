"""Full 180-second regression. Runs separately from the quick suite."""
import json
from pathlib import Path
import tempfile
import unittest
import wave

from studio import media
from studio.fixture import make_fixture
from studio.render import render, stamp


class LongTiming(unittest.TestCase):
    def test_three_minutes_and_retime(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            path = make_fixture(root / "assets")
            job = json.loads(path.read_text())
            job["scenes"][0]["shots"] += [{"visual": "2.ppm", "at_frame": 375},
                                          {"visual": "3.ppm", "at_frame": 750}]
            for scene in job["scenes"]:
                take = path.parent / scene["audio"]
                with wave.open(str(take), "rb") as audio:
                    one_second = audio.readframes(48000)
                with wave.open(str(take), "wb") as audio:
                    audio.setparams((1, 2, 48000, 0, "NONE", ""))
                    audio.writeframes(one_second * 44 + one_second[:76800])
            path.write_text(json.dumps(job))
            cut = render(path, root / "runs")
            timing = json.loads((cut / "timeline.json").read_text())
            self.assertEqual(timing[0]["shots"], [
                {"start_frame": i, "frames": 375} for i in (0, 375, 750)])
            self.assertEqual(timing[-1]["end_frame"], 4500)
            self.assertEqual(media.streams(cut / "review.mp4")[0]["duration"], "180.000000")

            # Change the second take only. All subsequent times must move by one second.
            from_tail = path.parent / job["scenes"][1]["audio"]
            with wave.open(str(from_tail), "rb") as audio:
                shorter = audio.readframes(audio.getnframes() - 48000)
            with wave.open(str(path.parent / "new.wav"), "wb") as audio:
                audio.setparams((1, 2, 48000, 0, "NONE", ""))
                audio.writeframes(shorter)
            job["scenes"][1]["audio"] = "new.wav"
            job["revision"] = "v2"
            path.write_text(json.dumps(job))
            revised = render(path, root / "runs")
            for folder, shift in [(cut, 0), (revised, 25)]:
                cues = (folder / "review.srt").read_text().strip().split("\n\n")
                self.assertEqual(len(cues), 4)
                for i, cue in enumerate(cues):
                    start = 1125*i - (shift if i > 1 else 0)
                    end = 1125*(i+1) - 5 - (shift if i >= 1 else 0)
                    self.assertEqual(cue.splitlines()[1], f"{stamp(start)} --> {stamp(end)}")
                self.assertEqual(int(media.streams(folder / "review.mp4")[0]["nb_frames"]),
                                 4500-shift)
