"""可離線重現的市府資料、斷線與跨頁情境。"""
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import requests
from streamlit.testing.v1 import AppTest

from text1.data_loader import load_parking_data
from text1.live import TAIWAN, fetch_lots, parse_lots
from text1.nearby import alternatives, distance_m, filter_lots, map_url


def sample(key, free, lat=22.65):
    return dict(id=key, name=key + "車場", lat=lat, lng=120.31,
                smallcarVacancy=free, leftspace=free, volumnAuto=60,
                areaname="鼓山區", location="高雄市鼓山區美術館路", businesshours="24 小時")


class ParkingRules(unittest.TestCase):
    def test_bad_feed(self):
        bad = [None, {}, dict(sample("無效", 1), name={}),
               sample("異常", 2, float("nan")), dict(sample("壞容量", 2), volumnAuto="2.5")]
        with self.assertRaises(ValueError):
            parse_lots({"parkingLots": bad})
        good = sample("甲", 0)
        lots = parse_lots({"parkingLots": bad + [good, good, sample("乙", -2)]})
        self.assertEqual([x["free"] for x in lots], [0, None])
        self.assertEqual(lots[0]["full_address"], good["location"])
        self.assertTrue(map_url(lots[0]).endswith("22.65,120.31"))

    def test_nearby(self):
        rows = [sample("起點", 10), sample("未知", -1), sample("滿", 0),
                sample("遠", 5, 22.68), sample("近", 4, 22.651),
                sample("中", 8, 22.66), sample("次近", 6, 22.652), sample("第四", 2, 22.666)]
        lots = parse_lots({"parkingLots": rows})
        origin = lots[0]
        found = alternatives(origin, lots)
        self.assertEqual([x["id"] for _, x in found], ["近", "次近", "中"])
        self.assertAlmostEqual(found[0][0], 111.2, delta=0.2)
        self.assertEqual(distance_m(origin, origin), 0)
        self.assertEqual(alternatives(origin, [origin]), [])
        self.assertEqual(filter_lots(lots, "鼓山區", "美術", True, ["起點", "滿"]), [origin])

    def test_invalid_csv(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "input.csv"
            header = "行政區,臨時停車處所,地址,可提供小型車停車位\n"
            for contents in ["區,名稱\n", header, header + "鼓山區,,路,10",
                             header + "鼓山區,甲,路,-1", header + "鼓山區,甲,路,inf"]:
                path.write_text(contents, encoding="utf8")
                with self.assertRaises(ValueError):
                    load_parking_data(path)


class LiveScreen(unittest.TestCase):
    def setUp(self):
        fetch_lots.clear()
        self.addCleanup(fetch_lots.clear)
        mock = patch("text1.live.requests.post")
        self.post = mock.start()
        self.addCleanup(mock.stop)
        self.rows = [sample("甲", 5), sample("乙", 2, 22.651), sample("丙", 0)]
        self.post.return_value.json.return_value = {"parkingLots": self.rows}
        self.app = AppTest.from_file("../app.py", default_timeout=20).run()

    def test_compare_and_restore(self):
        app = self.app
        app.text_input(key="keyword").set_value("岡山國中").run()
        app.segmented_control[0].set_value("即時車位地圖").run()
        app.multiselect(key="watch").set_value(["甲", "乙"]).run()
        self.assertEqual(app.metric[0].value, "剩 5 位")
        app.checkbox(key="only_saved").check().run()
        self.assertEqual(app.metric[2].value, "2 場")
        app.selectbox(key="origin").set_value("甲").run()
        self.assertEqual(app.dataframe[0].value["停車場"].tolist(), ["乙車場"])
        app.segmented_control[0].set_value("臨時停車處所").run()
        self.assertEqual(app.metric[1].value, "84 個")
        app.segmented_control[0].set_value("即時車位地圖").run()
        self.assertEqual(app.multiselect(key="watch").value, ["甲", "乙"])
        app.text_input(key="live_query").set_value("查無此處").run()
        self.assertTrue(app.info)
        app.button[1].click().run()
        self.assertEqual(app.metric[2].value, "3 場")
        self.assertFalse(app.exception)

    def test_feed_changes(self):
        app = self.app
        app.segmented_control[0].set_value("即時車位地圖").run()
        app.multiselect(key="watch").set_value(["乙", "甲"]).run()
        app.selectbox(key="origin").set_value("乙").run()
        self.post.return_value.json.return_value = {"parkingLots": [sample("甲", -1)]}
        app.button[0].click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.multiselect(key="watch").value, ["甲"])
        self.assertIsNone(app.selectbox(key="origin").value)
        self.assertEqual(app.metric[2].value, "未提供")

    def test_no_alternative_and_filters(self):
        self.post.return_value.json.return_value = {"parkingLots": [sample("甲", 0)]}
        app = self.app
        app.multiselect(key="areas").set_value(["岡山區"]).run()
        self.assertEqual(app.metric[2].value, "1 區")
        app.segmented_control[0].set_value("即時車位地圖").run()
        app.selectbox(key="origin").set_value("甲").run()
        self.assertIn("兩公里內沒有", app.info[0].value)
        self.assertFalse(app.exception)

    def test_offline_recovery(self):
        app = self.app
        self.post.side_effect = requests.Timeout()
        app.segmented_control[0].set_value("即時車位地圖").run()
        self.assertTrue(app.warning)
        self.assertEqual(len(app.metric), 0)
        self.post.side_effect = None
        app.button[0].click().run()
        self.assertEqual(app.metric[0].value, "3 場")
        self.post.side_effect = requests.Timeout()
        app.button[0].click().run()
        self.assertIn("舊資料", app.warning[0].value)
        self.assertNotIn("origin", [x.key for x in app.selectbox])
        app.session_state["last_snapshot"] = ([], datetime.now(TAIWAN) - timedelta(minutes=6))
        app.button[0].click().run()
        self.assertEqual(len(app.metric), 0)
        app.segmented_control[0].set_value("臨時停車處所").run()
        self.assertEqual(app.metric[0].value, "121 處")
        self.assertFalse(app.exception)
