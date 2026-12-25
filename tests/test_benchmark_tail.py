"""Independent release-benchmark report controls, not compiler timings."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from release_campaigns import timing_tail
from release_evidence import verify_timing_tail
from evidence_integrity import EvidenceError

class TailControls(unittest.TestCase):
    def test_same_median_distinct_tail_is_bound_to_raw(self):
        a=timing_tail([1,1,1,1,1])
        b=timing_tail([1,1,1,1,100])
        self.assertEqual(a["max_seconds"],1)
        self.assertEqual(b["max_seconds"],100)
        self.assertAlmostEqual(b["iid_max_p99_coverage"],1-.99**5)
        verify_timing_tail(b,[1,1,1,1,100])
        with self.assertRaises(EvidenceError):
            verify_timing_tail(a,[1,1,1,1,100])
    def test_missing_and_invalid_tail(self):
        for record in ({},dict(max_seconds=100,iid_max_p99_coverage=.95,sample_count=5)):
            with self.assertRaises(EvidenceError):
                verify_timing_tail(record,[1,1,1,1,100])
        for samples in ([],[1,float("nan")],[True],[0],[-1]):
            with self.subTest(samples=samples), self.assertRaises(ValueError):
                timing_tail(samples)
