import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "dryrun"))
import report  # noqa: E402


def run(t0, t1, **k):
    r = {"file": "out.gcode", "moves": 10, "tool_changes": 2, "motion_time_s": None, "errors": [], "scars": [],
         "tools": {"extruder": {"extruded_mm": t0}, "extruder1": {"extruded_mm": t1}}}
    r.update(k)
    return r


class AgainstTest(unittest.TestCase):
    # u1skew 0.3.0 vs the original two-head file (vigohan95/u1skew bench/twohead, replayed 6 Dec 2026)
    def test_over_extruding_head_is_reported_and_not_clean(self):
        base = run(963, 744, file="arcfit.gcode")
        r = run(8281, 744)
        r.update(against="arcfit.gcode", filament_changes=report.filament_changes(r, base))
        self.assertEqual([c["tool"] for c in r["filament_changes"]], ["extruder"])
        text = report.summary(r)
        self.assertIn("FILAMENT extruder: 8281 mm here, 963 mm in arcfit.gcode (8.6x)", text)
        self.assertNotIn("clean", text)
        self.assertIn("FILAMENT extruder", report.render(r))

    def test_same_filament_within_two_percent_stays_clean(self):
        r = run(963, 744)
        r.update(filament_changes=report.filament_changes(r, run(970, 744)))
        self.assertEqual(r["filament_changes"], [])
        self.assertIn("clean", report.summary(r))

    def test_head_missing_from_one_run_counts(self):
        base = {"tools": {"extruder": {"extruded_mm": 963}}}
        self.assertEqual(report.filament_changes(run(963, 744), base), [{"tool": "extruder1", "base_mm": 0.0, "mm": 744}])


if __name__ == "__main__":
    unittest.main()
