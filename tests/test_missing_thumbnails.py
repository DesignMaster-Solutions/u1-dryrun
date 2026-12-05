import base64
import os
import struct
import sys
import tempfile
import unittest
import zlib

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import missing_thumbnails as mt  # noqa: E402

EXAMPLES = os.path.join(HERE, "..", "examples")
ASK = "; thumbnails = 48x48/PNG, 300x300/PNG"


def make_png(w, h, rgba, opaque_rows=None):
    """Build a valid 8-bit RGBA PNG where top `opaque_rows` use `rgba` and the rest are transparent."""
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    fill_rows = h if opaque_rows is None else opaque_rows
    raw = bytearray()
    for y in range(h):
        raw.append(0)  # filter type 0 (None)
        px = bytes(rgba) if y < fill_rows else b"\x00\x00\x00\x00"
        raw.extend(px * w)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(bytes(raw)))
        + chunk(b"IEND", b"")
    )


def block_lines(w, h, raw_bytes, kind="thumbnail"):
    b64 = base64.b64encode(raw_bytes).decode("ascii")
    out = [f"; {kind} begin {w}x{h} {len(b64)}"]
    for i in range(0, len(b64), 78):
        out.append(f"; {b64[i:i+78]}")
    out.append(f"; {kind} end")
    return out


GOOD_48 = make_png(48, 48, (140, 140, 140, 255), opaque_rows=12)
GOOD_300 = make_png(300, 300, (140, 140, 140, 255), opaque_rows=60)
BOTH = (
    ["; THUMBNAIL_BLOCK_START"]
    + block_lines(48, 48, GOOD_48)
    + block_lines(300, 300, GOOD_300)
    + ["G1 X1 Y1 E1", ASK]
)


def run_lines(lines):
    with tempfile.NamedTemporaryFile("w", suffix=".gcode", delete=False) as f:
        f.write("\n".join(lines))
        path = f.name
    try:
        return mt.main(["x", path])
    finally:
        os.unlink(path)


class MissingThumbnailsTest(unittest.TestCase):
    def test_find(self):
        self.assertEqual(mt.find(BOTH), (["300x300", "48x48"], ["300x300", "48x48"]))
        self.assertEqual(mt.find(["G1 X1", ASK]), (["300x300", "48x48"], []))
        self.assertEqual(mt.find(["; thumbnail_JPG begin 96x96 10", "; thumbnails = 96x96/JPG"]), (["96x96"], ["96x96"]))

    def test_exit_codes(self):
        only_48 = ["; THUMBNAIL_BLOCK_START"] + block_lines(48, 48, GOOD_48) + ["G1 X1 Y1 E1", ASK]
        cases = ((BOTH, 0), (["G1 X1 Y1 E1", ASK], 1), (only_48, 1), (["G1 X1 Y1 E1"], 2))
        for lines, want in cases:
            self.assertEqual(run_lines(lines), want)
        self.assertEqual(mt.main(["x", "/nonexistent.gcode"]), 2)

    def test_corrupt_or_mismatched_png_is_reported(self):
        corrupt = ["; thumbnail begin 48x48 5", "; iVBOR", "; thumbnail end", "; thumbnails = 48x48/PNG"]
        self.assertEqual(run_lines(corrupt), 1)
        wrong_size = block_lines(48, 48, make_png(16, 16, (150, 150, 150, 255))) + ["; thumbnails = 48x48/PNG"]
        self.assertEqual(run_lines(wrong_size), 1)

    def test_blank_transparent_png_is_reported(self):
        blank = block_lines(48, 48, make_png(48, 48, (0, 0, 0, 0), opaque_rows=0)) + ["; thumbnails = 48x48/PNG"]
        self.assertEqual(run_lines(blank), 1)

    def test_dark_black_part_png_is_reported_and_lifted_passes(self):
        # Forum 44554 / OrcaSlicer#1325: black filament clamped to 0.2 (#333333) fades on the dark U1 screen;
        # lifting the thumbnail floor to 0.4 (#666666) passes.
        dark = block_lines(48, 48, make_png(48, 48, (51, 51, 51, 255), opaque_rows=12)) + ["; thumbnails = 48x48/PNG"]
        self.assertEqual(run_lines(dark), 1)
        lifted = block_lines(48, 48, make_png(48, 48, (102, 102, 102, 255), opaque_rows=12)) + ["; thumbnails = 48x48/PNG"]
        self.assertEqual(run_lines(lifted), 0)

    def test_real_files(self):
        # the user's file sliced in the app has both previews; the command-line slice made on Linux has none
        self.assertEqual(mt.main(["x", os.path.join(EXAMPLES, "helado-pipewrx-orca-2.4.1.gcode.gz")]), 0)
        self.assertEqual(mt.main(["x", os.path.join(EXAMPLES, "sign-orca-2.4.1-linux.gcode.gz")]), 1)


if __name__ == "__main__":
    unittest.main()
