import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from studio.fixture import make_fixture, tone
from studio.job import read_job
from studio.speech import Flite, Kokoro, SpeechSession, narrate, parse_blend, valid_take


class MockVoice:
    def __init__(self):
        self.config = {"provider": "test", "voice": "one"}
        self.calls = []

    def quote_cents(self, text):
        return 5

    def generate(self, text, target):
        self.calls.append(text)
        if text == "timeout":
            raise TimeoutError("mock failure")
        tone(target, 1, 440)


class MockSamples(bytes):
    def astype(self, kind):
        return self

    def tobytes(self):
        return bytes(self)


class MockEngine:
    def __init__(self):
        self.styles = []

    def get_voices(self):
        return ["am_one", "am_two"]

    def get_voice_style(self, name):
        return {"am_one": 1.0, "am_two": 3.0}[name]

    def create(self, text, voice, speed, lang):
        self.styles.append(voice)
        return MockSamples(4 * 24000), 24000


class SpeechTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.provider = MockVoice()
        self.path = make_fixture(self.root / "fixture")
        self.script = json.loads(self.path.read_text())
        for scene in self.script["scenes"]:
            del scene["audio"]

    def save(self):
        self.path.write_text(json.dumps(self.script), encoding="utf-8")
        return self.path

    def test_budget_refusal_before_provider(self):
        with self.assertRaisesRegex(ValueError, "budget"):
            narrate(self.save(), SpeechSession(self.provider))
        self.assertEqual(self.provider.calls, [])

    def test_edit_regenerates_one_take(self):
        session = SpeechSession(self.provider, 25)
        first = read_job(narrate(self.save(), session))
        self.script["revision"] = "v2"
        self.script["scenes"][1]["spoken_text"] = "The second test."
        edited = read_job(narrate(self.save(), session))
        self.assertEqual(edited["scenes"][1]["text"], "Test tone 2")
        self.assertEqual(session.hits, 3)
        self.assertEqual(session.remaining, 0)
        self.assertEqual(self.provider.calls[-1], "The second test.")
        self.assertEqual([a["audio"] == b["audio"] for a, b in zip(first["scenes"], edited["scenes"])],
                         [True, False, True, True])

    def test_channel_scoping_and_voice_change(self):
        session = SpeechSession(self.provider, 60)
        narrate(self.save(), session)
        self.script.update(channel_id="second", revision="v2")
        narrate(self.save(), session)
        self.script["revision"] = "v3"
        self.provider.config["voice"] = "two"
        narrate(self.save(), session)
        self.assertEqual(len(self.provider.calls), 12)
        self.assertEqual(session.hits, 0)

    def test_no_retry_after_unknown_outcome_in_session(self):
        session = SpeechSession(self.provider, 20)
        with self.assertRaises(TimeoutError):
            session.take("timeout", self.root)
        with self.assertRaisesRegex(ValueError, "reconcile"):
            session.take("timeout", self.root)
        self.assertEqual(len(self.provider.calls), 1)
        self.assertEqual(session.remaining, 15)

    def test_flite_when_available(self):
        filters = subprocess.check_output(["ffmpeg", "-hide_banner", "-filters"], timeout=15)
        if b" flite " not in filters:
            self.skipTest("This FFmpeg build has no Flite filter")
        session = SpeechSession(Flite())
        path = session.take("Let's try the first test, then the second.", self.root)
        self.assertTrue(valid_take(path))
        self.assertEqual(session.take("Let's try the first test, then the second.", self.root), path)
        self.assertEqual(session.hits, 1)

    def kokoro(self, **options):
        for name in Kokoro.FILES:
            path = self.root / name
            if not path.exists():
                path.write_bytes(name.encode())
        return Kokoro(self.root, engine=MockEngine(), **{"voice": "am_one", **options})

    def test_kokoro_blend_and_cache_identity(self):
        provider = self.kokoro(voice="am_one:50+am_two:50")
        session = SpeechSession(provider)
        first = session.take("Hello.", self.root)
        self.assertTrue(valid_take(first))
        self.assertEqual(provider.engine.styles, [2.0])
        for other in (self.kokoro(), self.kokoro(voice="am_one:50+am_two:50", speed=1.1)):
            self.assertNotEqual(SpeechSession(other).take("Hello.", self.root), first)
        # A different model file is a different voice, even under the same name.
        (self.root / Kokoro.FILES[1]).write_bytes(b"changed")
        changed = SpeechSession(self.kokoro(voice="am_one:50+am_two:50"))
        self.assertNotEqual(changed.take("Hello.", self.root), first)

    def test_kokoro_rejects_bad_setup(self):
        with self.assertRaisesRegex(ValueError, "missing Kokoro model"):
            Kokoro(self.root / "none", engine=MockEngine())
        with self.assertRaisesRegex(ValueError, "unknown Kokoro voice"):
            self.kokoro(voice="am_missing")
        with self.assertRaisesRegex(ValueError, "speed"):
            self.kokoro(speed=9)
        for bad in ("", "../x", "am_one:0", "am_one+am_one", "am_one:x"):
            with self.subTest(voice=bad), self.assertRaises(ValueError):
                parse_blend(bad)
