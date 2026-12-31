#!/usr/bin/env python3
"""The owner's own voice copy: used only with the private permission file, never spoken by the plain engine, and no
other voice takes its place. No engine, no network: the reader is a stand-in script.   .venv/bin/python tests/test_owner_voice.py"""
import json, os, stat, sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / "tools"))
import numpy as np, soundfile as sf
import tts, short_voice


class OwnerVoice(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory(); self.root = Path(self.td.name); (self.root / "config").mkdir()
        self._root = tts.ROOT; tts.ROOT = self.root

    def tearDown(self):
        tts.ROOT = self._root; self.td.cleanup()

    def cfg(self, **kw):
        (self.root / "config/owner_voice.local.json").write_text(json.dumps(kw))

    def test_no_private_file_means_no_owner_voice(self):
        self.assertIsNone(tts.owner_voice())

    def test_a_file_without_written_permission_does_not_count(self):
        self.cfg(voice="cb:owner_x", permission="  ")
        self.assertIsNone(tts.owner_voice())

    def test_only_an_owner_voice_id_counts(self):
        self.cfg(voice="cb:somebody_else", permission="yes")
        self.assertIsNone(tts.owner_voice())

    def test_the_plain_engine_never_speaks_the_owner_voice(self):
        with self.assertRaises(RuntimeError) as e:
            tts.sheet_parts([{"narration": "A line.", "pace": 1.0}], [(0, "A line.")], "cb:owner_x", self.root / "parts", align=False, log=lambda *a: None)
        self.assertIn("owner voice", str(e.exception))

    def test_takes_from_the_reader_are_placed_and_the_engine_is_not_needed(self):
        reader = self.root / "reader.sh"
        reader.write_text("#!/bin/bash\nexec " + sys.executable + " " + str(self.root / "reader.py") + " \"$1\" \"$2\"\n")
        (self.root / "reader.py").write_text(
            "import sys, json, hashlib, numpy as np, soundfile as sf\nfrom pathlib import Path\n"
            "L = json.load(open(sys.argv[1])); d = Path(sys.argv[2]) / 'done'; d.mkdir(exist_ok=True)\n"
            "for t in L:\n    a = (0.2 * np.sin(np.arange(24000) * 0.05)).astype('float32'); sf.write(str(d / ('s_' + hashlib.md5(t.encode()).hexdigest()[:12] + '.wav')), a, 24000)\n")
        os.chmod(reader, os.stat(reader).st_mode | stat.S_IEXEC)
        self.cfg(voice="cb:owner_x", permission="the owner's written words", reader=str(reader))
        here = self.root / "proj"; parts = here / "voice_parts"; parts.mkdir(parents=True)
        lines = [{"say": "First line here."}, {"say": "Second line here."}]
        short_voice.owner_lines(here, lines, range(2), "cb:owner_x", tts.owner_voice(), parts)
        self.assertEqual(len(list(parts.glob("raw_*.wav"))), 2)
        out = tts.sheet_parts([{"narration": "First line here.", "exaggeration": 0.4, "cfg_weight": 0.5, "pace": 1.0}], [(0, "First line here.")], "cb:owner_x", parts, align=False, log=lambda *a: None)
        self.assertEqual(len(out), 1)

    def test_a_reader_that_gives_nothing_stops_the_run(self):
        reader = self.root / "reader.sh"; reader.write_text("#!/bin/bash\nexit 0\n"); os.chmod(reader, 0o755)
        self.cfg(voice="cb:owner_x", permission="words", reader=str(reader))
        here = self.root / "proj"; (here / "voice_parts").mkdir(parents=True)
        with self.assertRaises(SystemExit) as e:
            short_voice.owner_lines(here, [{"say": "A line."}], range(1), "cb:owner_x", tts.owner_voice(), here / "voice_parts")
        self.assertIn("do not use another voice", str(e.exception))


if __name__ == "__main__":
    unittest.main(verbosity=1)
