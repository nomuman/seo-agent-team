from pathlib import Path
from subprocess import run
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "ctr_mix.py"
HEADER = "segment,old_clicks,old_impressions,new_clicks,new_impressions\n"


class MixTest(unittest.TestCase):
    def measure(self, rows):
        result = run([sys.executable, "-S", SCRIPT], text=True, input=HEADER + rows,
                     capture_output=True, timeout=5)
        self.assertNotIn("private", result.stdout + result.stderr)
        self.assertNotIn("Traceback", result.stdout + result.stderr)
        return result

    def test_both_segments_improve_while_the_aggregate_falls(self):
        result = self.measure("private-A,90,900,11,100\nprivate-B,1,100,18,900\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("9.1000% -> 2.9000%", result.stdout)
        self.assertIn("10.1000%", result.stdout)
        self.assertIn("+1.0000 pp", result.stdout)
        self.assertIn("-7.2000 pp", result.stdout)
        self.assertIn("Reversal", result.stdout)

    def test_reverse_and_neutral_moves(self):
        falling = self.measure("A,11,100,90,900\nB,18,900,1,100\n")
        self.assertIn("Reversal", falling.stdout)
        neutral = self.measure("A,11,100,22,200\nB,1,50,2,100")
        self.assertNotIn("Reversal", neutral.stdout)
        self.assertIn("+0.0000 pp", neutral.stdout)
        self.assertEqual(neutral.returncode, 0)

    def test_opposing_changes_do_not_imply_every_segment_moved_together(self):
        result = self.measure("A,90,900,11,100\nB,4,100,27,900")
        self.assertNotIn("Reversal", result.stdout)
        self.assertIn("Opposing", result.stdout)

    def test_rejects_ambiguous_or_incomplete_data_without_printing_labels(self):
        a = "private,0,10,1,10\n"
        for other in ["", a, "B,1,200,2", "B,-1,50,5,100", "B,0,0,1,3", "B,4,3,0,5",
                      "B,1.5,4,3,5", "B,0,4,,100", "B,1,2,1,3,4", " ,1,2,2,3"]:
            result = self.measure(a + other)
            self.assertEqual(result.returncode, 2, other)
            self.assertEqual(result.stdout, "")

    def test_installed_script_works_without_source_or_packages(self):
        with TemporaryDirectory() as folder:
            cmd = [sys.executable, ROOT / "install.py", folder]
            run(cmd, check=True, capture_output=True)
            probe = Path(folder, ".claude/skills/seo-agent-team/scripts/ctr_mix.py")
            result = run([sys.executable, "-S", probe, "--demo"], text=True,
                         capture_output=True, check=True)
            self.assertIn("Reversal", result.stdout)
            run([*cmd, "--remove"], check=True, capture_output=True)
            self.assertFalse(probe.exists())

    def test_direction_depends_on_the_reference_audience(self):
        result = self.measure("private,0,90,1,10\nB,1,10,0,90\n")
        self.assertIn("reference-sensitive", result.stdout)
        self.assertIn("+8.0000 pp", result.stdout)
        self.assertIn("-8.0000 pp", result.stdout)
        self.assertIn("50.0000%", result.stdout)
        reverse = self.measure("B,1,10,0,90\nprivate,0,90,1,10\n")
        self.assertEqual(reverse.stdout, result.stdout)

    def test_tipping_point_is_not_always_halfway_or_an_endpoint(self):
        mixed = self.measure("A,0,80,4,40\nB,2,20,0,60\n")
        self.assertIn("75.0000%", mixed.stdout)
        tie = self.measure("A,0,50,4,40\nB,5,50,0,60\n")
        self.assertIn("flat at one endpoint", tie.stdout)
        self.assertNotIn("break-even", tie.stdout)
        flat = self.measure("A,0,50,0,40\nB,5,50,6,60\n")
        self.assertIn("flat at both", flat.stdout)
        self.assertNotIn("break-even", flat.stdout)

    def test_reversal_can_be_robust_to_both_baselines(self):
        result = self.measure("A,90,900,11,100\nB,1,100,18,900\n")
        self.assertIn("Reversal", result.stdout)
        self.assertIn("same direction", result.stdout)
        self.assertNotIn("reference-sensitive", result.stdout)

    def test_tiny_opposite_changes_keep_their_signs(self):
        result = self.measure("A,0,8000000,1,4000000\nB,1,2000000,0,6000000\n")
        self.assertIn("reference-sensitive", result.stdout)
        self.assertIn("+1.0000e-5 pp", result.stdout)
        self.assertIn("-2.0000e-5 pp", result.stdout)
        flat = self.measure("A,0,50,0,40\nB,5,50,6,60\n")
        self.assertIn("+0.0000 pp", flat.stdout)
        self.assertNotIn("e-0", flat.stdout)
