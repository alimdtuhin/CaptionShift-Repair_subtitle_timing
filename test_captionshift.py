import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from captionshift import retime

ROOT = Path(__file__).resolve().parent
DEMO = ROOT / "examples" / "crossing.srt"
EXPECTED = """1
00:00:00,000 --> 00:00:00,600
Wait here.

2
00:00:01,250 --> 00:00:03,050
The light changed.
Let's cross.
"""


class TimingTests(unittest.TestCase):
    def test_demo(self):
        self.assertEqual(retime(DEMO.read_text(), -1000), (EXPECTED, 2, 1))

    def test_end_at_zero(self):
        self.assertEqual(retime("1\n00:00:00,000 --> 00:00:01,000\nHi", -1000),
                         ("", 0, 1))

    def test_positive_offset_rolls_into_next_hour(self):
        source = "7\r\n00:59:59,950 --> 01:00:00,050\r\nCafé\r\n"
        self.assertEqual(retime(source, 100)[0],
                         "1\r\n01:00:00,050 --> 01:00:00,150\r\nCafé\r\n")

    def test_invalid_duration(self):
        for end in ("00:00:01,000", "00:00:00,999"):
            with self.subTest(end=end), self.assertRaisesRegex(ValueError, "end after"):
                retime(f"1\n00:00:01,000 --> {end}\nHello", 0)


class FileTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.source = Path(directory.name, "in.srt")
        self.output = Path(directory.name, "out.srt")

    def run_tool(self):
        return subprocess.run([sys.executable, ROOT / "captionshift.py", self.source,
                               self.output, "--offset", "-1000"], capture_output=True)

    def test_crlf_blank_separators_and_bom(self):
        text = DEMO.read_text().replace("\n\n", "\n \t\n").replace("\n", "\r\n")
        self.source.write_bytes(text.encode("utf-8-sig"))
        self.assertEqual(self.run_tool().returncode, 0)
        expected = EXPECTED.replace("\n\n", "\n \t\n").replace("\n", "\r\n")
        self.assertEqual(self.output.read_bytes(), expected.encode("utf-8-sig"))

    def test_invalid_last_block_creates_no_file(self):
        self.source.write_text(DEMO.read_text() + "\n13\nbad timing\nHi")
        result = self.run_tool()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b"block 4", result.stderr)
        self.assertFalse(self.output.exists())

    def test_existing_output_is_protected(self):
        self.source.write_bytes(DEMO.read_bytes())
        self.output.write_bytes(b"original")
        self.assertNotEqual(self.run_tool().returncode, 0)
        self.assertEqual(self.output.read_bytes(), b"original")
