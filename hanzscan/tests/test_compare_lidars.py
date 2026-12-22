"""Small frame fixtures, not the private full captures."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from compare_lidars import decode_frame, parse, s9_checksum

ETA = bytes.fromhex("54 2c 3f 0e 07 61 41 01 ea 3e 01 e8 3b 01 e8 38 01 e8 36 01 e7 34 01 e7 32 01 ea 31 01 e7 30 01 e7 2f 01 e7 2f 01 e9 2e 01 ea f1 67 97 11 1c")
S9 = bytes.fromhex("55 aa 03 08 35 4e ec e9 00 80 00 00 80 00 00 80 00 00 80 00 00 80 00 66 01 04 00 80 00 00 80 00 7b eb 35 3d")


class TestCaptures(unittest.TestCase):
    def test_s9_fixture(self):
        self.assertEqual(s9_checksum(S9[:34]), 0x3D35)
        frame = decode_frame(S9, "s9")
        self.assertAlmostEqual(frame.start, 295.6875)
        self.assertEqual(len(frame.points), 8)
        self.assertIsNone(frame.points[0][1])
        self.assertEqual(frame.points[5][1], 358)

    def test_eta_fixture(self):
        frame = decode_frame(ETA, "eta")
        self.assertEqual(len(frame.points), 12)
        self.assertEqual(frame.points[0][1], 321)

    def test_corruption_and_recovery(self):
        for model, frame in (("eta", ETA), ("s9", S9)):
            bad = bytearray(frame)
            bad[10] ^= 0x01
            self.assertIsNone(decode_frame(bad, model))
            frames, _, rejected = parse(b"junk"+bad+frame+frame[:3], model)
            self.assertEqual(len(frames), 1)
            self.assertEqual(rejected, 1)


if __name__ == "__main__":
    unittest.main()
