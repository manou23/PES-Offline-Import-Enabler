import pathlib
import struct
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
GENERATOR = ROOT / "ps4-app" / "tools" / "make_icon.py"

class Ps4IconTests(unittest.TestCase):
    def test_generator_writes_valid_512_png(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = pathlib.Path(tmp) / "icon0.png"
            subprocess.run([sys.executable, str(GENERATOR), str(target)], check=True, capture_output=True)
            data = target.read_bytes()
            self.assertTrue(data.startswith(b"\x89PNG\r\n\x1a\n"))
            self.assertEqual(struct.unpack(">II", data[16:24]), (512, 512))
            self.assertTrue(data.endswith(b"IEND\xaeB\x60\x82"))

if __name__ == "__main__":
    unittest.main()
