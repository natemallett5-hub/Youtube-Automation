"""Run with python3 -m unittest discover -s tests -v."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from studio import media
from studio.fixture import make_fixture
from studio.job import read_job
from studio.render import render, stamp


class JobTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.path = make_fixture(self.base / "assets")
        self.runs = self.base / "runs"
        self.job = json.loads(self.path.read_text())

    def save(self, **changes):
        self.path.write_text(json.dumps({**self.job, **changes}), encoding="utf-8")
        return self.path

    def test_invalid_jobs(self):
        first = self.job["scenes"][0]
        for changes in ({"channel_id": "../x"}, {"revision": "/tmp"}, {"schema_version": True},
                        {"schema_version": 2}, {"scenes": []}, {"scenes": [first, first]},
                        {"scenes": [{**first, "text": " "}]}, {"scenes": [{**first, "shots": []}]},
                        {"scenes": [{**first, "audio": "../bad.wav"}]}, {"unexpected": True}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                read_job(self.save(**changes))

    def test_symlink_escape(self):
        path = self.path.parent / "outside.wav"
        (self.base / "outside.wav").touch()
        try:
            path.symlink_to(self.base / "outside.wav")
        except OSError:
            self.skipTest("symlinks unavailable")
        self.job["scenes"][0]["audio"] = path.name
        with self.assertRaisesRegex(ValueError, "out-of-project"):
            read_job(self.save())

    def test_missing_last_input_prevents_encoding(self):
        (self.path.parent / "4.wav").unlink()
        with patch("studio.media.encode") as encode, self.assertRaisesRegex(ValueError, "4.wav"):
            render(self.path, self.runs)
        encode.assert_not_called()
        self.assertFalse(self.runs.exists())

    def test_timestamp_rollover(self):
        self.assertEqual(stamp(90001), "01:00:00,040")

    def test_bad_timing(self):
        self.job["scenes"][0]["shots"].append({"at_frame": 50, "visual": "1.ppm"})
        with patch("studio.media.shot_clip") as cut, self.assertRaisesRegex(ValueError, "after speech"):
            render(self.save(), self.runs)
        cut.assert_not_called()

    def test_clean_fixture_and_captions(self):
        dest = render(self.path, self.runs)
        movie = dest / "review.mp4"
        video, audio = media.streams(movie)
        self.assertEqual((video["width"], video["height"], video["nb_frames"]), (1920, 1080, "370"))
        self.assertEqual((video["codec_name"], audio["codec_name"]), ("h264", "aac"))
        for stream in (video, audio):
            self.assertAlmostEqual(float(stream["duration"]), 14.8, places=2)
        subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-i", str(movie), "-f", "null", "-"],
                       check=True, timeout=90)
        cues = (dest / "review.srt").read_text().strip().split("\n\n")
        self.assertEqual(len(cues), 4)
        for i, (start, end) in enumerate([(0, 50), (55, 130), (135, 235), (240, 365)]):
            self.assertEqual(cues[i].splitlines(), [str(i+1), f"{stamp(start)} --> {stamp(end)}",
                                                     f"Test tone {i+1}"])

    def test_isolation_and_failed_revision(self):
        self.job["scenes"] = self.job["scenes"][:1]
        first = render(self.save(), self.runs)
        before = (first / "review.mp4").read_bytes()
        with self.assertRaises(FileExistsError):
            render(self.path, self.runs)
        other = render(self.save(job_id="another"), self.runs)
        self.assertNotEqual(first, other)
        self.assertTrue((other / "review.mp4").is_file())
        with patch("studio.media.verify", side_effect=ValueError("interrupted")):
            with self.assertRaisesRegex(ValueError, "interrupted"):
                render(self.save(revision="v2"), self.runs)
        self.assertEqual(list(first.parent.iterdir()), [first])
        self.assertEqual((first / "review.mp4").read_bytes(), before)

    def test_video_trim(self):
        self.job["scenes"] = self.job["scenes"][:1]
        # A video source may have its own audio. Only the local take should survive.
        clip = self.path.parent / "source.mp4"
        media.encode("-f", "lavfi", "-i", "color=c=blue:d=3:s=320x180",
                     "-f", "lavfi", "-i", "sine=frequency=990:duration=3", "-c:v", "libx264", clip)
        shot = self.job["scenes"][0]["shots"][0]
        shot.update(visual=clip.name, source_frame=25)
        with self.assertRaisesRegex(ValueError, "range exceeds"):
            render(self.save(), self.runs)
        shot["source_frame"] = 5
        dest = render(self.save(), self.runs)
        self.assertEqual(media.streams(dest / "review.mp4")[0]["nb_frames"], "55")
