#!/usr/bin/env python3
"""Tests for shottracker. Stdlib only: python3 -m unittest -v"""

import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout

import shottracker as st


def run_cli(argv):
    """Run the CLI and capture stdout; returns (stdout, SystemExit or None)."""
    buf = io.StringIO()
    err = None
    with redirect_stdout(buf):
        try:
            st.main(argv)
        except SystemExit as e:
            err = e
    return buf.getvalue(), err


class ShotTrackerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.data = os.path.join(self.tmp.name, "sessions.json")

    def tearDown(self):
        self.tmp.cleanup()

    def log(self, *cli_args):
        out, err = run_cli(["--data", self.data, "log", *cli_args])
        self.assertIsNone(err, msg=out)
        return out

    def read_data(self):
        with open(self.data, "r", encoding="utf-8") as f:
            return json.load(f)

    def test_log_creates_session_and_counts(self):
        self.log("--spot", "free_throw", "--makes", "7", "--attempts", "10",
                 "--date", "2026-11-20")
        data = self.read_data()
        self.assertEqual(len(data["sessions"]), 1)
        shots = data["sessions"][0]["shots"]
        self.assertEqual(shots["free_throw"], {"makes": 7, "attempts": 10})

    def test_log_same_spot_accumulates(self):
        self.log("--spot", "layup", "--makes", "4", "--attempts", "5",
                 "--date", "2026-11-20")
        self.log("--spot", "layup", "--makes", "3", "--attempts", "5",
                 "--date", "2026-11-20")
        shots = self.read_data()["sessions"][0]["shots"]
        self.assertEqual(shots["layup"], {"makes": 7, "attempts": 10})

    def test_log_rejects_makes_over_attempts(self):
        _, err = run_cli(["--data", self.data, "log", "--spot", "layup",
                          "--makes", "11", "--attempts", "10"])
        self.assertIsNotNone(err)

    def test_log_rejects_unknown_spot(self):
        _, err = run_cli(["--data", self.data, "log", "--spot", "halfcourt",
                          "--makes", "1", "--attempts", "2"])
        self.assertIsNotNone(err)

    def test_log_rejects_bad_date(self):
        _, err = run_cli(["--data", self.data, "log", "--spot", "layup",
                          "--makes", "1", "--attempts", "2",
                          "--date", "Nov 20"])
        self.assertIsNotNone(err)

    def test_stats_spot_math(self):
        self.log("--spot", "left_wing_3", "--makes", "3", "--attempts", "10",
                 "--date", "2026-11-20")
        self.log("--spot", "left_wing_3", "--makes", "5", "--attempts", "10",
                 "--date", "2026-11-21")
        out, err = run_cli(["--data", self.data, "stats"])
        self.assertIsNone(err)
        # 8/20 = 40.0%
        self.assertIn("left_wing_3", out)
        self.assertIn("40.0%", out)

    def test_stats_zone_rollup_math(self):
        self.log("--spot", "left_corner_3", "--makes", "2", "--attempts", "10",
                 "--date", "2026-11-20")
        self.log("--spot", "right_wing_3", "--makes", "4", "--attempts", "10",
                 "--date", "2026-11-20")
        self.log("--spot", "left_elbow", "--makes", "6", "--attempts", "10",
                 "--date", "2026-11-20")
        out, _ = run_cli(["--data", self.data, "stats"])
        # three point zone: 6/20 = 30.0%; midrange: 6/10 = 60.0%
        self.assertIn("three point", out)
        self.assertIn("30.0%", out)
        self.assertIn("midrange", out)
        self.assertIn("60.0%", out)

    def test_stats_empty_is_honest(self):
        out, _ = run_cli(["--data", self.data, "stats"])
        self.assertIn("no sessions logged yet", out)

    def test_trend_orders_by_date(self):
        self.log("--spot", "top_3", "--makes", "2", "--attempts", "10",
                 "--date", "2026-11-21")
        self.log("--spot", "top_3", "--makes", "5", "--attempts", "10",
                 "--date", "2026-11-19")
        out, _ = run_cli(["--data", self.data, "trend", "--spot", "top_3"])
        self.assertLess(out.index("2026-11-19"), out.index("2026-11-21"))

    def test_trend_missing_spot_says_so(self):
        self.log("--spot", "layup", "--makes", "1", "--attempts", "1",
                 "--date", "2026-11-20")
        out, _ = run_cli(["--data", self.data, "trend", "--spot", "top_3"])
        self.assertIn("no shots logged from top_3", out)

    def test_list_empty_is_honest(self):
        out, _ = run_cli(["--data", self.data, "list"])
        self.assertIn("no sessions logged yet", out)

    def test_sample_is_labeled_fictional(self):
        sample_path = os.path.join(self.tmp.name, "sample.json")
        out, err = run_cli(["--data", sample_path, "sample"])
        self.assertIsNone(err)
        with open(sample_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        self.assertIn("FICTIONAL", data["notice"])
        self.assertIn("FICTIONAL", out)
        # sample must be usable by the other commands
        out, _ = run_cli(["--data", sample_path, "stats"])
        self.assertIn("left_wing_3", out)

    def test_sample_refuses_to_overwrite(self):
        self.log("--spot", "layup", "--makes", "1", "--attempts", "1")
        _, err = run_cli(["--data", self.data, "sample"])
        self.assertIsNotNone(err)

    def test_spots_lists_all(self):
        out, _ = run_cli(["--data", self.data, "spots"])
        self.assertEqual(out.count("\n"), len(st.SPOTS) + 1)


if __name__ == "__main__":
    unittest.main()
