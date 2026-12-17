import unittest
from unittest.mock import patch
import requests
from streamlit.testing.v1 import AppTest
from text1.live import parse_lots, parking_map, fetch_lots


def example(free):
    return dict(lat="22.65", lng="120.31", name="測試場", areaname="三民區",
                volumnAuto="20", leftspace=free, smallcarVacancy=free)


class LiveTest(unittest.TestCase):
    def test_status(self):
        rows = [example(n) for n in ["0", "-2", "3", None, "25"]]
        rows.append(dict(example("4"), lat="invalid"))
        lots = parse_lots({"parkingLots": rows})
        self.assertEqual([x["free"] for x in lots], [3, 0, None, None, None])
        self.assertIn("dark", parking_map(lots[:1], True).map_style)
        self.assertIn("positron", parking_map(lots, False).map_style)
        with self.assertRaises(ValueError):
            parse_lots({})

    @patch("text1.live.requests.post")
    def test_live_filter_and_outage(self, post):
        fetch_lots.clear()
        self.addCleanup(fetch_lots.clear)
        post.return_value.json.return_value = {"parkingLots": [example("5"), example("0")]}
        app = AppTest.from_file("../app.py", default_timeout=15).run()
        app.segmented_control[0].set_value("即時車位地圖").run()
        self.assertEqual(app.metric[0].value, "2 場")
        app.checkbox[0].check().run()
        self.assertEqual(app.metric[0].value, "1 場")
        post.side_effect = requests.Timeout()
        app.button[0].click().run()
        self.assertTrue(app.warning)
        self.assertFalse(app.exception)
