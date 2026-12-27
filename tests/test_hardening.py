"""Regression tests from the private release review; synthetic inputs only."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from quant_research_integrity import InvalidInput
from quant_research_integrity.paths import fingerprint
from quant_research_integrity.schema import load_json, timestamp, digest
from .fixtures import protocol

class InputHardeningTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.file = self.root / "metadata.json"
        self.file.write_text(json.dumps(protocol()))

    def test_regular_metadata(self):
        self.assertEqual(digest(load_json(self.file)), digest(protocol()))

    def test_fifo_cli_fails_without_waiting(self):
        fifo = self.root / "pipe"
        os.mkfifo(fifo)
        p = subprocess.run([sys.executable, "-m", "quant_research_integrity", "protocol", str(fifo)],
                           timeout=10, capture_output=True, text=True)
        self.assertEqual(p.returncode, 3)
        self.assertEqual(json.loads(p.stdout)["status"], "ERROR")
        self.assertNotIn(str(fifo), p.stdout)
        self.assertEqual(p.stderr, "")

    def test_metadata_symlink(self):
        alias = self.root / "alias"
        alias.symlink_to(self.file)
        with self.assertRaisesRegex(InvalidInput, "METADATA_NOT_REGULAR"):
            load_json(alias)

    def test_metadata_directory(self):
        with self.assertRaisesRegex(InvalidInput, "METADATA_NOT_REGULAR"):
            load_json(self.root)

    def test_metadata_size_limit(self):
        with patch("quant_research_integrity.schema.MAX_METADATA_BYTES", 10):
            with self.assertRaisesRegex(InvalidInput, "METADATA_TOO_LARGE"):
                load_json(self.file)

    def test_metadata_replaced_during_read(self):
        real_fstat = os.fstat
        calls = 0
        def changed(fd):
            nonlocal calls
            calls += 1
            if calls == 2:
                temp = self.root / "replacement"
                temp.write_text(json.dumps(protocol()))
                temp.replace(self.file)
            return real_fstat(fd)
        with patch("quant_research_integrity.schema.os.fstat", side_effect=changed):
            with self.assertRaisesRegex(InvalidInput, "METADATA_CHANGED_DURING_READ"):
                load_json(self.file)

    def test_metadata_invalid_utf8(self):
        self.file.write_bytes(b"\xff")
        with self.assertRaisesRegex(InvalidInput, "JSON_READ_ERROR"):
            load_json(self.file)

    def test_integer_parser_limit(self):
        self.file.write_text('{"n":' + '9'*5000 + '}')
        if sys.get_int_max_str_digits() == 0:
            self.skipTest("Python integer string limit disabled")
        with self.assertRaises(InvalidInput):
            load_json(self.file)

    def test_timezone_offset_minutes(self):
        for t in ("+00:60", "+01:99", "-12:60", "+24:00"):
            with self.subTest(offset=t), self.assertRaises(InvalidInput):
                timestamp("2020-01-01T00:00:00" + t)

    def test_valid_timezone_boundaries(self):
        self.assertEqual(timestamp("2020-01-01T00:00:00+00:30"),
                         timestamp("2019-12-31T23:30:00Z"))
        self.assertEqual(timestamp("2020-01-01T00:00:00-05:30"),
                         timestamp("2020-01-01T05:30:00Z"))

    def test_artifact_grows_before_read(self):
        import quant_research_integrity.paths as paths
        original = os.fdopen
        def grow(fd, *args, **kwargs):
            with self.file.open("ab") as stream:
                stream.write(b"extra")
            return original(fd, *args, **kwargs)
        with patch.object(paths.os, "fdopen", side_effect=grow):
            with self.assertRaisesRegex(InvalidInput, "ARTIFACT_CHANGED_DURING_READ"):
                fingerprint(self.root, "metadata.json")
