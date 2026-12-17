import unittest
from pathlib import Path
from text1.data_loader import load_parking_data
from text1.parking_service import district_report, SPOTS_COLUMN


class ReportTest(unittest.TestCase):
    def test_totals(self):
        data = load_parking_data(Path("parking_lots.csv"))
        report = district_report(data)
        self.assertEqual(len(report), 22)
        self.assertEqual(report["處所數"].sum(), 121)
        self.assertEqual(report["車位總數"].sum(), 3573)
        self.assertAlmostEqual(report["車位占比 (%)"].sum(), 100, delta=0.11)
        self.assertTrue(district_report(data.iloc[:0]).empty)
        data[SPOTS_COLUMN] = 0
        self.assertTrue((district_report(data)["車位占比 (%)"] == 0).all())
