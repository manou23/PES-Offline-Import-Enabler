import unittest

from tools.inspect_edit_data import HEADER_MIN_SIZE, inspect_edit_data


class EditDataHeaderTests(unittest.TestCase):
    def test_short_input_rejected(self):
        result = inspect_edit_data(b"EDIT00000000")
        self.assertFalse(result["valid_header"])
        self.assertEqual(result["counts"], {})

    def test_documented_header_counts_are_little_endian(self):
        data = bytearray(HEADER_MIN_SIZE)
        values = {
            0x60: 4830,
            0x64: 210,
            0x66: 231,
            0x68: 55,
            0x6A: 46,
            0x70: 210,
            0x74: 210,
        }
        for offset, value in values.items():
            data[offset:offset + 2] = value.to_bytes(2, "little")
        result = inspect_edit_data(bytes(data))
        self.assertTrue(result["valid_header"])
        self.assertEqual(result["counts"]["players"], 4830)
        self.assertEqual(result["counts"]["teams"], 210)

    def test_implausible_count_flagged(self):
        data = bytearray(HEADER_MIN_SIZE)
        data[0x64:0x66] = (65000).to_bytes(2, "little")
        result = inspect_edit_data(bytes(data))
        self.assertFalse(result["valid_header"])
        self.assertTrue(any("teams=" in warning for warning in result["warnings"]))


if __name__ == "__main__":
    unittest.main()
