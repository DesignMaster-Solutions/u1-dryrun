import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import missing_thumbnails as mt  # noqa: E402

EXAMPLES = os.path.join(HERE, "..", "examples")
ASK = "; thumbnails = 48x48/PNG, 300x300/PNG"
BOTH = ["; THUMBNAIL_BLOCK_START", "; thumbnail begin 48x48 1316", "; iVBOR", "; thumbnail end",
        "; thumbnail begin 300x300 11832", "; iVBOR", "; thumbnail end", "G1 X1 Y1 E1", ASK]


class MissingThumbnailsTest(unittest.TestCase):
    def test_find(self):
        self.assertEqual(mt.find(BOTH), (["300x300", "48x48"], ["300x300", "48x48"]))
        self.assertEqual(mt.find(["G1 X1", ASK]), (["300x300", "48x48"], []))
        self.assertEqual(mt.find(["; thumbnail_JPG begin 96x96 10", "; thumbnails = 96x96/JPG"]), (["96x96"], ["96x96"]))

    def test_exit_codes(self):
        cases = ((BOTH, 0), (["G1 X1 Y1 E1", ASK], 1), (BOTH[:4] + BOTH[7:], 1), (["G1 X1 Y1 E1"], 2))
        for lines, want in cases:
            with tempfile.NamedTemporaryFile("w", suffix=".gcode", delete=False) as f:
                f.write("\n".join(lines))
            try:
                self.assertEqual(mt.main(["x", f.name]), want, lines)
            finally:
                os.unlink(f.name)
        self.assertEqual(mt.main(["x", "/nonexistent.gcode"]), 2)

    def test_real_files(self):
        # the user's file sliced in the app has both previews; the command-line slice made on Linux has none
        self.assertEqual(mt.main(["x", os.path.join(EXAMPLES, "helado-pipewrx-orca-2.4.1.gcode.gz")]), 0)
        self.assertEqual(mt.main(["x", os.path.join(EXAMPLES, "sign-orca-2.4.1-linux.gcode.gz")]), 1)


if __name__ == "__main__":
    unittest.main()
