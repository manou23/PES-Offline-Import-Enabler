import tempfile
import unittest
from pathlib import Path

from tools.inspect_pes_save_parts import (
    ENCRYPTION_HEADER_SIZE,
    FILE_HEADER_SIZE,
    inspect_parts,
)


class SplitSavePartsTests(unittest.TestCase):
    def make_parts(self, root: Path):
        (root / "encryptHeader.dat").write_bytes(bytes(ENCRYPTION_HEADER_SIZE))
        header = bytearray(FILE_HEADER_SIZE)
        data = b"EDIT payload sample"
        logo = b"PNG"
        desc = b"description"
        header[64:80] = (
            len(data).to_bytes(4, "little")
            + len(logo).to_bytes(4, "little")
            + len(desc).to_bytes(4, "little")
            + (0).to_bytes(4, "little")
        )
        header[144:148] = b"EDIT"
        header[176:208] = b"eFootball PES 2021".ljust(32, b"\0")
        (root / "header.dat").write_bytes(header)
        (root / "data.dat").write_bytes(data)
        (root / "logo.png").write_bytes(logo)
        (root / "description.dat").write_bytes(desc)

    def test_valid_split_parts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_parts(root)
            result = inspect_parts(root)
            self.assertTrue(result["valid"])
            self.assertEqual(result["metadata"]["file_type"], "EDIT")
            self.assertEqual(result["metadata"]["data_size"], 19)

    def test_size_mismatch_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_parts(root)
            (root / "data.dat").write_bytes(b"wrong")
            result = inspect_parts(root)
            self.assertFalse(result["valid"])
            self.assertTrue(any("data.dat size mismatch" in x for x in result["warnings"]))

    def test_missing_parts_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = inspect_parts(Path(tmp))
            self.assertFalse(result["valid"])


if __name__ == "__main__":
    unittest.main()
