import os
import tempfile
import unittest
import zipfile

from tools.inspect_backup import inspect


class InspectBackupTests(unittest.TestCase):
    def test_finds_edit_data_and_ted_without_extracting(self):
        with tempfile.TemporaryDirectory() as directory:
            archive_path = os.path.join(directory, "apollo.zip")
            with zipfile.ZipFile(archive_path, "w") as archive:
                archive.writestr("CUSA18740/EDIT00000000", b"synthetic-edit-data")
                archive.writestr("CUSA18740/teams/team01.ted", b"synthetic-team")
                archive.writestr("notes.txt", b"not a save")
            report = inspect(archive_path)
            self.assertTrue(report["valid_zip"])
            names = {item["path"] for item in report["interesting_files"]}
            self.assertIn("CUSA18740/EDIT00000000", names)
            self.assertIn("CUSA18740/teams/team01.ted", names)
            self.assertTrue(all("sha256" in item for item in report["entries"] if not item["is_directory"]))

    def test_flags_unsafe_archive_paths_without_extracting(self):
        with tempfile.TemporaryDirectory() as directory:
            archive_path = os.path.join(directory, "unsafe.zip")
            with zipfile.ZipFile(archive_path, "w") as archive:
                archive.writestr("../outside.txt", b"unsafe")
            report = inspect(archive_path)
            self.assertTrue(report["valid_zip"])
            self.assertTrue(any("Unsafe archive path" in warning for warning in report["warnings"]))


if __name__ == "__main__":
    unittest.main()
