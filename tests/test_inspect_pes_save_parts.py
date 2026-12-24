import tempfile
import unittest
from pathlib import Path
from tools.inspect_pes_save_parts import ENCRYPTION_HEADER_SIZE, FILE_HEADER_SIZE, inspect_parts


class SplitSavePartsTests(unittest.TestCase):
    def make_parts(self, root: Path, serial: bytes = b""):
        (root / "encryptHeader.dat").write_bytes(bytes(ENCRYPTION_HEADER_SIZE))
        header = bytearray(FILE_HEADER_SIZE)
        data, logo, desc = b"EDIT payload sample", b"PNG", b"description"
        header[64:80] = (len(data).to_bytes(4, "little") + len(logo).to_bytes(4, "little")
                         + len(desc).to_bytes(4, "little") + (len(serial) // 2).to_bytes(4, "little"))
        header[144:148] = b"EDIT"
        header[176:208] = b"eFootball PES 2021".ljust(32, b"\0")
        (root / "header.dat").write_bytes(header)
        (root / "data.dat").write_bytes(data)
        (root / "logo.png").write_bytes(logo)
        (root / "description.dat").write_bytes(desc)
        if serial:
            (root / "serial.dat").write_bytes(serial)

    def test_valid_split_parts_and_expected_size(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); self.make_parts(root)
            result = inspect_parts(root)
            self.assertTrue(result["valid"])
            self.assertEqual(result["metadata"]["file_type"], "EDIT")
            self.assertEqual(result["expected_reconstructed_container_size"],
                             320 + 208 + len(b"description") + 3 + 19)

    def test_data_size_mismatch_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); self.make_parts(root); (root / "data.dat").write_bytes(b"wrong")
            result = inspect_parts(root)
            self.assertFalse(result["valid"])
            self.assertTrue(any("data.dat size mismatch" in x for x in result["warnings"]))

    def test_serial_size_checked(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); self.make_parts(root, serial=b"ABCD")
            self.assertTrue(inspect_parts(root)["valid"])
            (root / "serial.dat").write_bytes(b"X")
            result = inspect_parts(root)
            self.assertFalse(result["valid"])
            self.assertTrue(any("serial.dat size mismatch" in x for x in result["warnings"]))

    def test_missing_parts_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertFalse(inspect_parts(Path(tmp))["valid"])

    def test_symlink_component_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); self.make_parts(root)
            target = root / "target.dat"; target.write_bytes((root / "data.dat").read_bytes())
            (root / "data.dat").unlink(); (root / "data.dat").symlink_to(target)
            result = inspect_parts(root)
            self.assertFalse(result["valid"])
            self.assertTrue(any("symbolic-link" in x for x in result["warnings"]))


if __name__ == "__main__":
    unittest.main()
