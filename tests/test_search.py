import unittest
from streamlit.testing.v1 import AppTest
from text1.domain import CapacityRange


class SearchTest(unittest.TestCase):
    def test_capacity(self):
        bounds = CapacityRange(10, 20)
        self.assertEqual([bounds.includes(n) for n in (9, 10, 20, 21)], [False, True, True, False])
        with self.assertRaises(ValueError):
            CapacityRange(5, 2)

    def test_screen(self):
        app = AppTest.from_file("../app.py", default_timeout=15).run()
        self.assertEqual(app.metric[0].value, "121 處")
        app.slider[0].set_range(10, 84)
        app.radio[0].set_value("由多到少").run()
        spots = app.dataframe[-1].value["可提供小型車停車位"]
        self.assertTrue(spots.between(10, 84).all() and spots.is_monotonic_decreasing)
        app.text_input[0].set_value("岡山國中").run()
        self.assertEqual(app.metric[1].value, "84 個")
        app.text_input[0].set_value("[找不到]").run()
        self.assertEqual(app.metric[0].value, "0 處")
        app.button[0].click().run()
        self.assertEqual(app.metric[0].value, "121 處")
        self.assertFalse(app.exception)

