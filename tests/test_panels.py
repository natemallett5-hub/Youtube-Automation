import importlib.util
import unittest
from pathlib import Path

HAVE = all(importlib.util.find_spec(name) for name in ("cv2", "numpy"))


@unittest.skipUnless(HAVE, "needs numpy and opencv-python")
class PanelTests(unittest.TestCase):
    def setUp(self):
        import numpy as np
        spec = importlib.util.spec_from_file_location(
            "panels", Path(__file__).resolve().parents[1] / "edits" / "shared" / "panels.py")
        self.np, self.p = np, importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.p)
        ramp = np.tile(np.linspace(0, 255, 320, dtype=np.uint8), (180, 1))
        self.frame = np.dstack([ramp // 2, ramp, ramp // 3])

    def test_panel_keeps_black_white_and_dots(self):
        art = self.p.panel(self.frame).mean(axis=2)
        self.assertEqual(art.shape, (360, 640))
        self.assertLess(art[:, 5:60].mean(), 40)
        self.assertGreater(art[:, -60:-5].mean(), 225)
        self.assertGreater(art[:, 260:340].std(), 40)

    def test_page_camera_and_wipe(self):
        sheet = self.p.page([(self.frame, (160, 90), 1.0, [(20, 20), (280, 20), (280, 160), (20, 160)])], 300, 180)
        self.assertEqual(tuple(sheet[2, 2]), self.p.PAPER)
        self.assertEqual(self.p.camera(sheet, (150, 90), 1.1, size=(320, 180)).shape, (180, 320, 3))
        other = 255 - self.frame
        self.assertTrue(self.np.array_equal(self.p.ink_wipe(self.frame, other, 1.0), other))
        self.assertLess(abs(self.p.ink_wipe(self.frame, other, 0.0).astype(int) - self.frame).mean(), 3)


if __name__ == "__main__":
    unittest.main()
