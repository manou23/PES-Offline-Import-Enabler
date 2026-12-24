import os
import tempfile
import unittest
import zipfile
from pathlib import Path

from tools.inspect_option_file import TED_MAGIC, inspect_directory, inspect_zip, validate_ted


class OptionFileInspectionTests(unittest.TestCase):
    def test_valid_pes21_ted_header(self):
        data = bytearray(0x80)
        data[:len(TED_MAGIC)] = TED_MAGIC
        data[0x30:0x50] = bytes(range(1, 33))
        result = validate_ted(bytes(data))
        self.assertTrue(result["header_valid"])
        self.assertTrue(result["key_present"])

    def test_short_or_unknown_ted_is_not_accepted(self):
        self.assertFalse(validate_ted(b"short")["header_valid"])
        self.assertFalse(validate_ted(bytes(0x80))["header_valid"])

    def test_zip_inventory_classifies_ted_ced_and_images(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "option.zip"
            ted = bytearray(0x80)
            ted[:len(TED_MAGIC)] = TED_MAGIC
            ted[0x30:0x50] = bytes(range(1, 33))
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("WEPES/club.ted", ted)
                archive.writestr("WEPES/league.ced", b"competition")
                archive.writestr("WEPES/logo.png", b"image")
            result = inspect_zip(path)
            self.assertTrue(result["valid"])
            self.assertEqual(result["counts"]["team_export"], 1)
            self.assertEqual(result["counts"]["competition_export"], 1)
            self.assertEqual(result["counts"]["image_asset"], 1)
            ted_item = next(x for x in result["entries"] if x["path"].endswith(".ted"))
            self.assertTrue(ted_item["ted_validation"]["header_valid"])

    def test_directory_inventory(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "WEPES"
            root.mkdir()
            (root / "test.ced").write_bytes(b"ced")
            result = inspect_directory(root)
            self.assertTrue(result["valid"])
            self.assertEqual(result["counts"]["competition_export"], 1)


if __name__ == "__main__":
    unittest.main()
