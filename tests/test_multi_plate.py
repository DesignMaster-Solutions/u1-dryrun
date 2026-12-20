"""A .3mf with several sliced plates: reading the first and saying "ok" hid the broken ones (OrcaSlicer#1124, 11 plates)."""
import contextlib
import gzip
import io
import os
import sys
import tempfile
import unittest
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "tools"), os.path.join(HERE, "..", "dryrun")]
import check  # noqa: E402
import dock_drops  # noqa: E402
import dropped_toolchanges  # noqa: E402
import issue_check  # noqa: E402
import prep_gcode  # noqa: E402

EX = os.path.join(HERE, "..", "examples")
GOOD, BROKEN = "sign-orca-2.4.0.gcode.gz", "dropped-toolchanges-orca-2.5.0-alpha.gcode.gz"


def example(name):
    with gzip.open(os.path.join(EX, name)) as f:
        return f.read()


def run(tool, path):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        rc = tool.main([tool.__name__, path])
    return rc, out.getvalue()


class MultiPlateTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)

    def project(self, plates):
        path = os.path.join(self.dir.name, "kit.gcode.3mf")
        with zipfile.ZipFile(path, "w") as z:
            for n, name in plates.items():
                z.writestr(f"Metadata/plate_{n}.gcode", example(name))
        return path

    def test_a_broken_plate_after_the_first_is_reported(self):
        path = self.project({10: BROKEN, 1: GOOD, 2: GOOD})
        for tool in (dropped_toolchanges, check):
            rc, out = run(tool, path)
            self.assertEqual(rc, 1, out)
            self.assertEqual(out.strip().splitlines()[-1], "=== 3 plates: reported on plate 10")

    def test_all_good_plates_are_clean(self):
        self.assertEqual(run(dropped_toolchanges, self.project({1: GOOD, 2: GOOD}))[0], 0)

    def test_a_single_check_refuses_instead_of_reading_one_plate(self):
        rc, out = run(dock_drops, self.project({1: GOOD, 2: BROKEN}))
        self.assertEqual(rc, 2, out)
        self.assertIn("2 sliced plates", out)

    def test_firmware_run_says_which_plate_and_takes_another(self):
        path = self.project({10: BROKEN, 2: GOOD})
        self.assertEqual(prep_gcode.read_gcode(path), example(GOOD).decode("utf-8", "replace"))
        self.assertEqual(prep_gcode.read_gcode(path, 10), example(BROKEN).decode("utf-8", "replace"))
        self.assertIn("plate 2 only, 2 plates in the file", prep_gcode.file_label(path))
        with self.assertRaises(ValueError):
            prep_gcode.read_gcode(path, 3)

    def test_issue_reply_says_one_plate_and_keeps_the_last_lines(self):
        label = prep_gcode.file_label(self.project({1: GOOD, 2: BROKEN}))
        text = issue_check.reply(f"{label}: 3 moves", 0, "2.2.0", "u", "x\n" * 5000 + "=== 2 plates: reported on plate 2")
        self.assertIn("one plate only", text)
        self.assertIn("reported on plate 2", text)


if __name__ == "__main__":
    unittest.main()
