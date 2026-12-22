import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from analyze_s9 import complete_turns, quantile, repeatability, return_threshold, summary
from compare_lidars import Frame
from test_compare_lidars import S9


class TestFieldAnalysis(unittest.TestCase):
    def test_quantile(self):
        self.assertIsNone(quantile([], .5))
        self.assertEqual(quantile([9,1,5],.5), 5)
        self.assertEqual(quantile([0,10],.9),9)

    def test_complete_turns_ignores_partial_start_end(self):
        points = ((350,None,0),(359,2000,1),(0,8001,0),(200,None,0),
                  (359,8100,0),(0,8040,0),(200,3000,2),(359,8300,0),
                  (0,1000,1))
        frames = [Frame(0,0,312,points)]
        turns=complete_turns(frames)
        self.assertEqual([len(x) for x in turns],[3,3])
        self.assertEqual(turns[0][0][0],0)
        self.assertEqual(turns[-1][-1][0],359)

    def test_threshold_preserves_quality_zero_without_overselling(self):
        first=[(1,8100,0),(3,8200,0),(4,5000,2)]
        second=[(1.2,8110,0),(3.1,900,2)]
        result=return_threshold(first+second,[first,second],8000)
        self.assertEqual(result["samples"],3)
        self.assertEqual(result["turns_with_return"],2)
        self.assertEqual(result["max_turns_same_2deg_bin"],2)
        self.assertEqual(result["raw_quality_nonzero"],0)
        self.assertEqual(result["turns_with_three_or_more"],0)
        r=repeatability([first,second])
        self.assertEqual(r["bins_with_return_in_at_least_80_pct_of_turns"],2)
        self.assertEqual(r["bands"][-1]["median_mad_mm"],5)

    def test_frame_summary_keeps_no_return_and_omits_coordinates(self):
        r=summary("fixture",S9*2,1.0)
        self.assertEqual(r["stats"]["frames"],2)
        self.assertEqual(r["stats"]["points"],16)
        self.assertEqual(r["no_return_raw_codes"],{"0x8000":14})
        self.assertEqual(r["stats"]["valid"],2)
        self.assertEqual(r["complete_rotations"],0)
        self.assertIsNone(r["max_distance_per_complete_turn_mm"]["median"])


if __name__=="__main__":
    unittest.main()
